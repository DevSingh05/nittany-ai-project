"""Optional map coordinates: schema, CSV, real Norfolk mapping and the synthetic schematic grid."""
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from lcri_ready.api import csv_io
from lcri_ready.data import datasets
from lcri_ready.data.loaders.socrata import map_rows
from lcri_ready.model import make_synthetic_inventory
from lcri_ready.schemas import Inventory, ServiceLine

FIX = Path(__file__).parent / "fixtures"


def test_old_json_without_coordinates_still_validates():
    old = {"line_id": "A", "address": "1 Main St", "utility_side": "unknown", "customer_side": "unknown",
           "year_built": 1950, "install_year": None, "verified": False, "is_school_or_childcare": False,
           "source": None}
    ln = ServiceLine.model_validate(old)
    assert ln.lat is None and ln.lon is None and ln.x is None and ln.y is None


def test_lat_lon_ranges_and_pairing():
    assert ServiceLine(line_id="a", address="x", lat=36.9, lon=-76.2).lat == 36.9
    for bad in ({"lat": 91, "lon": 0}, {"lat": 0, "lon": 181}, {"lat": 10}, {"lon": 10}):
        with pytest.raises(ValidationError):
            ServiceLine(line_id="a", address="x", **bad)


def test_csv_template_and_roundtrip_with_coordinates():
    assert csv_io.template_csv().splitlines()[0].endswith(",lat,lon")
    text = "line_id,address,lat,lon\nA,1 Main St,36.9,-76.2\nB,2 Main St,,\n"
    lines, problems = csv_io.parse_csv(text)
    assert not problems and (lines[0].lat, lines[0].lon) == (36.9, -76.2) and lines[1].lat is None
    inv = Inventory.model_validate({"system": {"pws_id": "X", "name": "n", "population_served": 1},
                                    "lines": [ln.model_dump() for ln in lines]})
    again, p2 = csv_io.parse_csv(csv_io.inventory_to_csv(inv))
    assert not p2 and again[0].lon == -76.2


def test_csv_bad_coordinates_reported_not_raised():
    text = "line_id,address,lat,lon\nA,a,95,10\nB,b,abc,10\nC,c,10,\nD,d,10,20\n"
    lines, problems = csv_io.parse_csv(text)
    assert [ln.line_id for ln in lines] == ["D"] and len(problems) == 3


def test_old_csv_without_coordinate_columns_still_parses():
    lines, problems = csv_io.parse_csv("line_id,address\nA,1 Main St\n")
    assert len(lines) == 1 and not problems


def test_norfolk_real_rows_map_to_lat_lon():
    rows = json.loads((FIX / "norfolk_rows_geo_40.json").read_text(encoding="utf-8"))
    lines, unmapped, _ = map_rows(rows, datasets.get_dataset("norfolk-va-lcri-inventory"))
    assert not unmapped and len(lines) == 40
    assert all(ln.lat is not None and ln.lon is not None for ln in lines)
    # Norfolk, VA sits near 36.9 N and 76.2 W. The source x column is longitude and y is latitude.
    assert all(36.7 < ln.lat < 37.0 and -76.5 < ln.lon < -75.9 for ln in lines)
    assert lines[0].lon == pytest.approx(-76.20698319087712)
    assert lines[0].lat == pytest.approx(36.92933004332275)


def test_norfolk_row_with_missing_or_bad_position_keeps_none():
    ds = datasets.get_dataset("norfolk-va-lcri-inventory")
    base = {"inventoryid": "S1", "address": "1 A St", "utilmaterial": "Unknown", "custmaterial": "Unknown"}
    rows = [{**base}, {**base, "inventoryid": "S2", "x": "-76.2"}, {**base, "inventoryid": "S3", "x": "500", "y": "36"}]
    lines, unmapped, _ = map_rows(rows, ds)
    assert not unmapped and all(ln.lat is None and ln.lon is None for ln in lines)


def test_synthetic_gets_schematic_xy_and_never_lat_lon():
    inv, _ = make_synthetic_inventory(300, 3)
    assert all(ln.x is not None and ln.y is not None for ln in inv.lines)
    assert all(ln.lat is None and ln.lon is None for ln in inv.lines)
    again, _ = make_synthetic_inventory(300, 3)
    assert [(ln.x, ln.y) for ln in inv.lines] == [(ln.x, ln.y) for ln in again.lines]
    by_street: dict[str, set[int]] = {}
    for ln in inv.lines:
        by_street.setdefault(ln.address.split(" ", 1)[1], set()).add(round(ln.x / 100))
    assert all(len(v) == 1 for v in by_street.values())  # one grid column per street
