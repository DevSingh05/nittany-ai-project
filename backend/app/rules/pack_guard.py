"""Never give a confident verdict that rests on a policy-pack field nobody has verified.

If the active pack has unverified fields for a program, that program's status is held at
needs_info and the fields are listed in the response. With the Pennsylvania pack, where
every field is verified, this changes nothing.
"""

from .. import policy_pack
from ..schemas import ProgramResult, Status

NOTE = (
    " Some rule numbers for this state are not verified yet ({fields}), "
    "so this is not a final answer."
)


def hold_unverified(results: list[ProgramResult]) -> list[str]:
    """Downgrade results that rely on unverified fields. Returns the unverified field paths."""
    pack = policy_pack.active_pack()
    listed: list[str] = []
    for res in results:
        fields = pack.unverified_fields(res.program.value)
        if not fields:
            continue
        res.status = Status.needs_info
        listed += [f for f in fields if f not in listed]
    return listed


def note(unverified: list[str]) -> str:
    return NOTE.format(fields=", ".join(unverified)) if unverified else ""
