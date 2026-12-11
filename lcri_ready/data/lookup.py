"""Address lookup in a real public inventory (a Socrata dataset from data/datasets.json).

The typed text becomes a server-side SoQL `$where` built only from sanitized tokens. Anything outside a small
character set is dropped, single quotes are doubled and the LIKE wildcards % and _ are removed, so the text can
never close the string literal or add a clause. The result is capped by `$limit`. The request is not cached on
disk (use_cache=False) so the typed address never reaches the cache folder, and nothing here logs.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from typing import Any

from . import datasets, http
from .loaders.socrata import map_rows

MAX_RESULTS = 10
MIN_QUERY_CHARS = 3
MAX_QUERY_CHARS = 100
MAX_TOKENS = 6
MAX_TOKEN_LEN = 30
_ALLOWED = re.compile(r"[^A-Za-z0-9 '#/-]")


class BadQuery(ValueError):
    """The typed text has nothing searchable in it."""


def tokens(q: str) -> list[str]:
    """Upper-case search tokens. Disallowed characters (including % _ " ; , . ( ) and control characters) become spaces."""
    cleaned = _ALLOWED.sub(" ", q[:MAX_QUERY_CHARS]).upper()
    out = [t[:MAX_TOKEN_LEN] for t in cleaned.split() if re.search(r"[A-Z0-9]", t)]
    out = out[:MAX_TOKENS]
    if sum(len(t) for t in out) < MIN_QUERY_CHARS:
        raise BadQuery(f"Type at least {MIN_QUERY_CHARS} letters or digits of a street address.")
    return out


def _literal(text: str) -> str:
    """A SoQL string literal. The character filter already removed the dangerous characters. Quotes are doubled anyway."""
    return "'" + text.replace("'", "''") + "'"


def build_where(addr_col: str, toks: list[str]) -> str:
    """A leading house number must start the address. Every other token must appear somewhere in it."""
    parts = []
    for i, t in enumerate(toks):
        pattern = f"{t} %" if i == 0 and t.isdigit() else f"%{t}%"
        parts.append(f"upper({addr_col}) like {_literal(pattern)}")
    return " AND ".join(parts)


def build_url(ds: dict[str, Any], toks: list[str]) -> str:
    addr_col = ds["mapping"]["address"]
    if not re.fullmatch(r"[a-z_]+", addr_col):  # the column name comes from the registry, check it anyway
        raise ValueError("bad address column in registry")
    q = urllib.parse.urlencode({"$select": ",".join(ds["select"]), "$where": build_where(addr_col, toks),
                                "$order": f"{addr_col},{ds['mapping']['line_id']}", "$limit": str(MAX_RESULTS)})
    return ds["api_url"] + "?" + q


_LINE_ID = re.compile(r"[A-Za-z0-9_-]{1,40}")


def build_id_url(ds: dict[str, Any], line_id: str) -> str:
    id_col = ds["mapping"]["line_id"]
    if not re.fullmatch(r"[a-z_]+", id_col) or not _LINE_ID.fullmatch(line_id):
        raise BadQuery("A record number has only letters, digits, dashes and underscores.")
    q = urllib.parse.urlencode({"$select": ",".join(ds["select"]), "$where": f"{id_col} = {_literal(line_id)}",
                                "$limit": "1"})
    return ds["api_url"] + "?" + q


def search_id(dataset_key: str, line_id: str) -> dict[str, Any]:
    """Like search, for one record number (used by shared links). Not cached on disk."""
    ds = datasets.get_dataset(dataset_key)
    body, fetched, _ = http.fetch_text(build_id_url(ds, line_id), use_cache=False)
    try:
        rows = json.loads(body)
    except json.JSONDecodeError:
        raise http.SourceUnreachable("The dataset response was not valid JSON.") from None
    if not isinstance(rows, list):
        raise http.SourceUnreachable(f"The dataset service returned an error: {str(rows)[:200]}")
    found = []
    for r in rows[:1]:
        lines, _, _ = map_rows([r], ds)
        if lines:
            found.append({"row": r, "line": lines[0]})
    return {"dataset": ds, "found": found, "fetched_at": fetched}


def search(dataset_key: str, q: str) -> dict[str, Any]:
    """Return {dataset, rows, fetched_at}. rows are raw source rows (at most MAX_RESULTS), each with its mapped line.

    Raises KeyError for an unknown dataset, BadQuery for unusable text, SourceUnreachable on upstream failure.
    """
    ds = datasets.get_dataset(dataset_key)
    toks = tokens(q)
    body, fetched, _ = http.fetch_text(build_url(ds, toks), use_cache=False)
    try:
        rows = json.loads(body)
    except json.JSONDecodeError:
        raise http.SourceUnreachable("The dataset response was not valid JSON.") from None
    if not isinstance(rows, list):
        raise http.SourceUnreachable(f"The dataset service returned an error: {str(rows)[:200]}")
    found = []
    for r in rows[:MAX_RESULTS]:
        lines, _, _ = map_rows([r], ds)
        if lines:
            found.append({"row": r, "line": lines[0]})
    return {"dataset": ds, "found": found, "fetched_at": fetched}
