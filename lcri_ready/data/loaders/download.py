"""Run by the user to pre-fetch a real dataset into the local cache. Never commit the cache.

    python -m lcri_ready.data.loaders.download norfolk-va-lcri-inventory
"""
from __future__ import annotations

import sys

from .. import datasets, http


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: python -m lcri_ready.data.loaders.download <dataset-id>")
        print("known ids: " + ", ".join(d["id"] for d in datasets._registry()))
        return 2
    try:
        ds = datasets.get_dataset(argv[0])
        rows, count, _, from_cache = datasets.download_rows(ds)
    except KeyError:
        print(f"Unknown dataset {argv[0]!r}.")
        return 2
    except http.SourceUnreachable as e:
        print(f"Source unreachable, nothing was cached: {e}")
        return 1
    print(f"{len(rows)} of {count} rows ready in the cache ({'already cached' if from_cache else 'downloaded'}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
