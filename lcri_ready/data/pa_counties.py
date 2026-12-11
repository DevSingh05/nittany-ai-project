"""Pennsylvania county outlines as GeoJSON from the US Census Bureau TIGERweb service.

Source: TIGERweb State_County MapServer, layer 55 "Counties" in the Census 2020 group (2020 Census, January 1 2020
vintage). It is an official US Census Bureau service. Geometry is simplified by the service with
maxAllowableOffset (0.003 degrees, about 300 metres) so the payload stays small. Outlines are drawn for orientation
and do not follow the shoreline of Lake Erie or the Delaware River exactly.
"""
from __future__ import annotations

import json
import urllib.parse
from typing import Any

from . import http, systems

LAYER_URL = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/55"
PA_STATE_FIPS = "42"
EXPECTED_COUNTIES = 67
SOURCE = "US Census Bureau TIGERweb, State and County boundaries (2020 Census vintage), simplified"
SOURCE_URL = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/55"


def query_url() -> str:
    q = {"where": f"STATE='{PA_STATE_FIPS}'", "outFields": "NAME,BASENAME,GEOID,STATE", "outSR": "4326",
         "maxAllowableOffset": "0.003", "geometryPrecision": "4", "f": "geojson"}
    return LAYER_URL + "/query?" + urllib.parse.urlencode(q)


def load() -> dict[str, Any]:
    body, fetched, _ = http.fetch_text(query_url())
    try:
        fc = json.loads(body)
        feats = fc["features"]
    except (json.JSONDecodeError, KeyError, TypeError):
        raise http.SourceUnreachable("The county boundary service did not return GeoJSON.") from None
    if (len(feats) != EXPECTED_COUNTIES
            or any(f["properties"].get("STATE") != PA_STATE_FIPS
                   or f["geometry"]["type"] not in ("Polygon", "MultiPolygon") for f in feats)):
        raise http.SourceUnreachable(
            f"The county boundary service returned {len(feats)} shapes, expected {EXPECTED_COUNTIES} Pennsylvania counties.")
    out = [{"type": "Feature", "geometry": f["geometry"],
            "properties": {"county": f["properties"]["BASENAME"], "name": f["properties"]["NAME"],
                           "geoid": f["properties"]["GEOID"]}} for f in feats]
    return {"type": "FeatureCollection", "features": out, "source": SOURCE, "source_url": SOURCE_URL,
            "fetched_at": systems.iso(fetched),
            "note": "Join to /api/lcri/pa/violations on properties.county. Outlines are simplified for display."}
