"""Writes frontend/lib/interview-copy.ts from the scripted interviewer's wording and order.

The offline interview (frontend/lib/mock-interview.ts) must say the same things as the demo
backend, so its copy is generated from here and a test fails if the file drifts.

    python -m app.ai.interview_export     (run from backend/)
"""

import json
from pathlib import Path

from app.ai import interview as iv
from app.schemas import Lang

TARGET = Path(__file__).resolve().parents[3] / "frontend" / "lib" / "interview-copy.ts"

HEADER = """// Generated from backend/app/ai/interview.py by backend/app/ai/interview_export.py.
// Do not edit by hand. Run `python -m app.ai.interview_export` from backend/ to refresh it.
// backend/tests/test_interview_flow.py fails when this file is out of date.
"""


def _both(table: dict[Lang, object]) -> dict[str, object]:
    return {lang.value: table[lang] for lang in Lang}


def render() -> str:
    pools = {f: _both({lang: iv.pool(f, lang) for lang in Lang}) for f in iv.QUESTIONS}
    kinds = dict(iv.QUESTION_ORDER)
    body = {
        "QUESTION_KIND": kinds,
        "QUESTION_POOL": pools,
        "DEMO_ORDER": iv.DEMO_ORDER,
        "COPY": {
            "intro": _both(iv.INTRO),
            "done": _both(iv.DONE),
            "doneUnknown": _both(iv.DONE_UNKNOWN),
            "acks": _both(iv.ACKS),
            "notedHours": _both(iv.NOTED_HOURS),
            "notedMoney": _both(iv.NOTED_MONEY),
            "yes": _both(iv.CHOICE_YES),
            "no": _both(iv.CHOICE_NO),
            "unknown": _both(iv.CHOICE_UNKNOWN),
            "levels": _both(iv.CHOICE_LEVELS),
        },
    }
    lines = [HEADER, f"export const MAX_QUESTIONS = {iv.MAX_QUESTIONS};\n"]
    for name, value in body.items():
        text = json.dumps(value, ensure_ascii=False, indent=2)
        lines.append(f"export const {name} = {text} as const;\n")
    return "\n".join(lines)


if __name__ == "__main__":
    TARGET.write_text(render(), encoding="utf-8", newline="\n")
    print(f"wrote {TARGET}")
