"""Score live model extraction (Claude or Gemini) on the 7 sample documents in frontend/public/demo-docs/.

Ground truth is each persona document's `facts_update` in app/demo/personas.py; the PNGs were
rendered from those same records by scripts/make_demo_docs.py. Needs ANTHROPIC_API_KEY or
GEMINI_API_KEY, and DEMO_MODE=false (in DEMO_MODE extraction is canned, so the score would be meaningless).

    uv run python -m evals.run_extraction
"""

import sys
import time
from datetime import date
from pathlib import Path

from app.ai import llm
from app.ai.extract import extract_bytes
from app.config import get_settings
from app.demo.personas import PERSONAS

DOCS = Path(__file__).resolve().parents[2] / "frontend" / "public" / "demo-docs"
MONEY_TOLERANCE = 0.02  # 2%: paystub math rounds per period
PAUSE_SECONDS = 6  # stay under free-tier rate limits


def same(expected: object, got: object) -> bool:
    if isinstance(expected, int | float) and not isinstance(expected, bool):
        if not isinstance(got, int | float) or isinstance(got, bool):
            return False
        return abs(got - expected) <= max(1.0, abs(expected) * MONEY_TOLERANCE)
    if isinstance(expected, date):
        return got == expected
    if isinstance(expected, list):
        return sorted(map(str, expected)) == sorted(map(str, got or []))
    return expected == got


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    settings = get_settings()
    key = settings.anthropic_api_key if llm.provider() == "anthropic" else settings.gemini_api_key
    if settings.demo_mode or not key:
        print("SKIPPED: needs ANTHROPIC_API_KEY or GEMINI_API_KEY, and DEMO_MODE=false.")
        return
    model = settings.claude_model if llm.provider() == "anthropic" else settings.gemini_model

    rows, right, total, type_right, docs = [], 0, 0, 0, 0
    retries = api_failed = 0
    for persona in PERSONAS:
        for truth in persona.documents:
            path = DOCS / (truth.filename or "")
            got = extract_bytes(path.read_bytes(), path.name, "image/png")
            # A failed API call (rate limit, timeout, 5xx) is not a reading error. Retry it,
            # and count how many retries were needed so the report can say so.
            for wait in (15, 30, 60):
                if got.fields.get("error") != "model call failed":
                    break
                retries += 1
                time.sleep(wait)
                got = extract_bytes(path.read_bytes(), path.name, "image/png")
            api_failed += got.fields.get("error") == "model call failed"
            time.sleep(PAUSE_SECONDS)
            docs += 1
            type_right += got.doc_type == truth.doc_type
            exp = truth.facts_update.model_dump(exclude_none=True, exclude_defaults=True)
            out = got.facts_update.model_dump()
            for name, value in exp.items():
                ok = same(value, out.get(name))
                right += ok
                total += 1
                rows.append(
                    f"| {'✅' if ok else '❌'} | {path.name} | `{name}` | {value} | "
                    f"{out.get(name)} |"
                )

    print(f"## Extraction: {right}/{total} fields correct, {type_right}/{docs} document types\n")
    print(f"Provider `{llm.provider()}`, model `{model}`, numbers within {MONEY_TOLERANCE:.0%} or $1.\n")
    print(
        f"API calls retried after a rate limit, timeout or server error: {retries}. "
        f"Documents that still failed after 3 retries: {api_failed}.\n"
    )
    print("| | Document | Field | Expected | Extracted |\n|---|---|---|---|---|")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
