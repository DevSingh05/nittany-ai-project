"""Generate the synthetic demo documents (PNG) for the demo personas.

    cd backend && uv run python scripts/make_demo_docs.py

Writes to frontend/public/demo-docs/. Every image is watermarked "SAMPLE — NOT A REAL DOCUMENT".
All people, addresses, employers, schools, clinics and case numbers are fictional. No real logos.
Numbers come from app/demo/personas.py so the images match the canned extractions.

It also rewrites app/demo/sample_hashes.py. In DEMO_MODE the API returns a canned result only for
an upload whose SHA-256 is in that table, so commit both together. tests/test_uploads.py fails if
they drift apart.
"""

import hashlib
import sys
import zlib
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.demo.personas import (
    JAMES_DOCTOR,
    JAMES_NOTICE,
    JORDAN_AID,
    JORDAN_SNAP_NOTICE,
    MARIA_STUB_1,
    MARIA_STUB_2,
    PRIYA_ENROLLMENT,
    PRIYA_NOTICE,
    PRIYA_STUB,
)
from app.schemas import ExtractedDocument

OUT = BACKEND.parent / "frontend" / "public" / "demo-docs"
HASHES = BACKEND / "app" / "demo" / "sample_hashes.py"
W, H = 1275, 1650  # US Letter at 150 dpi
MARGIN = 90
INK = (25, 25, 30)
MUTED = (90, 95, 105)
RULE = (180, 185, 195)
WATERMARK = "SAMPLE — NOT A REAL DOCUMENT"

_REGULAR = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
]
_BOLD = [
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]
_SERIF_ITALIC = [
    "/System/Library/Fonts/Supplemental/Times New Roman Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
    "C:/Windows/Fonts/timesi.ttf",
]


def font(size: int, kind: str = "regular") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = {"regular": _REGULAR, "bold": _BOLD, "sign": _SERIF_ITALIC}[kind]
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size=size)


def money(x: float) -> str:
    return f"${x:,.2f}"


def us_date(iso: str | date) -> str:
    d = date.fromisoformat(iso) if isinstance(iso, str) else iso
    return f"{d:%B} {d.day}, {d.year}"


def short_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.month:02d}/{d.day:02d}/{d.year}"


class Page:
    def __init__(self, tint: tuple[int, int, int] = (255, 255, 255)):
        self.img = Image.new("RGB", (W, H), tint)
        self.d = ImageDraw.Draw(self.img)
        self.y = MARGIN

    def text(self, s: str, size: int = 22, kind: str = "regular", x: int = MARGIN,
             fill: tuple[int, int, int] = INK, advance: bool = True) -> None:  # fmt: skip
        f = font(size, kind)
        self.d.text((x, self.y), s, font=f, fill=fill)
        if advance:
            self.y += int(size * 1.45)

    def right(self, s: str, size: int = 20, kind: str = "regular", y: int | None = None,
              fill: tuple[int, int, int] = INK) -> None:  # fmt: skip
        f = font(size, kind)
        w = self.d.textlength(s, font=f)
        self.d.text((W - MARGIN - w, self.y if y is None else y), s, font=f, fill=fill)

    def para(self, s: str, size: int = 22, kind: str = "regular", x: int = MARGIN,
             width: int | None = None, gap: int = 10) -> None:  # fmt: skip
        f = font(size, kind)
        width = width or (W - MARGIN - x)
        line = ""
        for word in s.split():
            trial = f"{line} {word}".strip()
            if self.d.textlength(trial, font=f) > width and line:
                self.d.text((x, self.y), line, font=f, fill=INK)
                self.y += int(size * 1.4)
                line = word
            else:
                line = trial
        if line:
            self.d.text((x, self.y), line, font=f, fill=INK)
            self.y += int(size * 1.4)
        self.y += gap

    def rule(self, color: tuple[int, int, int] = RULE, width: int = 2, gap: int = 18) -> None:
        self.d.line([(MARGIN, self.y), (W - MARGIN, self.y)], fill=color, width=width)
        self.y += gap

    def gap(self, n: int) -> None:
        self.y += n

    def table(self, headers: Sequence[str], rows: Sequence[Sequence[str]], cols: Sequence[int],
              size: int = 20, bold_last: bool = False) -> None:  # fmt: skip
        """cols: x offsets from MARGIN. Columns after the first are right-aligned to the next."""
        edges = [MARGIN + c for c in cols] + [W - MARGIN]
        hf, rf, bf = font(size, "bold"), font(size), font(size, "bold")
        self.d.rectangle([MARGIN, self.y - 6, W - MARGIN, self.y + size + 10], fill=(232, 236, 242))

        def row(cells: Sequence[str], f: ImageFont.FreeTypeFont | ImageFont.ImageFont) -> None:
            for i, cell in enumerate(cells):
                if i == 0:
                    self.d.text((edges[0] + 8, self.y), cell, font=f, fill=INK)
                else:
                    w = self.d.textlength(cell, font=f)
                    self.d.text((edges[i + 1] - 8 - w, self.y), cell, font=f, fill=INK)
            self.y += int(size * 1.7)

        row(headers, hf)
        for i, r in enumerate(rows):
            row(r, bf if bold_last and i == len(rows) - 1 else rf)
        self.d.line([(MARGIN, self.y), (W - MARGIN, self.y)], fill=RULE, width=2)
        self.y += 16

    def box(self, top: int, bottom: int, outline: tuple[int, int, int] = (30, 58, 138)) -> None:
        self.d.rectangle([MARGIN - 14, top, W - MARGIN + 14, bottom], outline=outline, width=3)

    def finish(self, path: Path) -> None:
        stamp(self.img)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.img.save(path, optimize=True)
        print(f"wrote {path.relative_to(BACKEND.parent)}")


def stamp(img: Image.Image) -> None:
    """Diagonal watermarks plus a red banner at the bottom."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    f = font(64, "bold")
    tmp = ImageDraw.Draw(layer)
    tw = int(tmp.textlength(WATERMARK, font=f))
    tile = Image.new("RGBA", (tw + 40, 110), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((20, 15), WATERMARK, font=f, fill=(200, 30, 30, 70))
    tile = tile.rotate(32, expand=True, resample=Image.Resampling.BICUBIC)
    for cy in (320, 800, 1280):
        layer.alpha_composite(tile, ((W - tile.width) // 2, cy - tile.height // 2))
    base = img.convert("RGBA")
    base.alpha_composite(layer)
    d = ImageDraw.Draw(base)
    d.rectangle([0, H - 64, W, H], fill=(185, 28, 28))
    bf = font(22, "bold")
    msg = f"{WATERMARK}  ·  Fictional, made for the CoverageKeeper demo"
    d.text(((W - d.textlength(msg, font=bf)) // 2, H - 48), msg, font=bf, fill=(255, 255, 255))
    d.rectangle([0, 0, W, 10], fill=(185, 28, 28))
    img.paste(base.convert("RGB"))


# ---------- document templates ----------


def dhs_notice(doc: ExtractedDocument, address: list[str], both_programs: bool) -> Page:
    f = doc.fields
    p = Page()
    p.text("Pennsylvania Department of Human Services (sample)", 34, "bold")
    p.text(f"{f['county']} County Assistance Office (sample)  ·  Office of Income Maintenance", 20,
           fill=MUTED)  # fmt: skip
    p.text("100 Example Plaza, Suite 0, Sampletown, PA 00000  ·  Phone (555) 010-0142", 20,
           fill=MUTED)  # fmt: skip
    p.gap(6)
    p.rule((30, 58, 138), 4)
    top = p.y
    p.text(f"Notice date: {us_date(str(f['notice_date']))}", 22, advance=False)
    p.right(f"Case number: {f['case_number']}", 22, "bold")
    p.y += 32
    p.right("Notice code: WR-101 (sample)", 18, y=p.y, fill=MUTED)
    p.gap(18)
    for line in address:
        p.text(line, 22)
    p.gap(26)
    prog = "Medical Assistance (Medicaid) and SNAP" if both_programs else "Medical Assistance"
    p.text("IMPORTANT: New work and community engagement rules", 30, "bold")
    p.text(f"for your {prog} benefits", 26, "bold")
    p.gap(8)
    first = address[0].split()[0]
    p.para(
        f"Dear {first}: Starting January 1, 2027, many adults ages 19 to 64 who get {prog} must "
        "show that they work, go to school, volunteer or take part in job training for at least "
        "80 hours a month, OR that they qualify for an exemption."
    )
    p.para(
        "You may be exempt if, for example, you care for a child age 13 or younger or for a "
        "person with a disability, you are pregnant or recently gave birth, you are medically "
        "frail, or you are in drug or alcohol treatment."
    )
    if both_programs:
        p.para(
            "SNAP has its own work rules for adults without dependents. Students enrolled at "
            "least half-time may have different rules."
        )
    p.gap(6)
    top = p.y
    p.gap(16)
    p.text(f"What you need to do by {us_date(str(f['response_due']))}:", 26, "bold", x=MARGIN + 10)
    for item in [
        "1. Send proof of your work hours or income for last month (for example, pay stubs), OR",
        "2. Send proof that you go to school (enrollment letter), OR",
        "3. Tell us why you may be exempt and send proof (for example, a doctor's statement).",
    ]:
        p.para(item, 22, x=MARGIN + 20, gap=2)
    p.gap(8)
    p.box(top, p.y)
    p.gap(28)
    p.para(
        "If we do not get this information, your benefits could stop. Your next renewal is due "
        f"{us_date(str(f['renewal_date']))}. You can send documents online, by mail, or in "
        "person at your County Assistance Office."
    )
    p.para(
        "Si necesita esta carta en español, llame a su oficina de asistencia del condado "
        "(número de ejemplo arriba).",
        20,
    )
    p.gap(10)
    p.text("This notice is a sample created for a student project. It was not sent by any "
           "government agency.", 18, fill=MUTED)  # fmt: skip
    return p


def paystub(doc: ExtractedDocument, employee_addr: str, lines: list[tuple[str, float, str, float]],
            ytd: float, pay_date: str, student_fica_exempt: bool = False) -> Page:  # fmt: skip
    f = doc.fields
    p = Page((252, 252, 248))
    employer = str(f["employer"])
    p.text(employer, 32, "bold")
    p.text("77 Sample Street, Testville, PA 00000  ·  EIN 00-0000000 (sample)", 19, fill=MUTED)
    p.gap(4)
    p.rule((40, 40, 40), 3)
    p.text("EARNINGS STATEMENT", 28, "bold", advance=False)
    p.right(
        f"Check / advice no. S-{zlib.crc32(str(doc.filename).encode()) % 90000 + 10000}",
        20,
        fill=MUTED,
    )
    p.y += 52
    left = p.y
    p.text("Employee", 18, "bold", fill=MUTED)
    p.text(str(f["employee"]), 24, "bold")
    p.text(employee_addr, 20)
    p.text("Employee ID: SAMPLE-" + str(zlib.crc32(str(f["employee"]).encode()) % 9000 + 1000), 20)
    p.y = left
    x2 = 720
    p.text("Pay period", 18, "bold", x=x2, fill=MUTED)
    p.text(f"{short_date(str(f['period_start']))} - {short_date(str(f['period_end']))}", 22, x=x2)
    p.text(f"Pay date: {short_date(pay_date)}", 22, x=x2)
    freq = {"biweekly": "Every two weeks (biweekly)", "weekly": "Weekly"}[str(f["pay_frequency"])]
    p.text(f"Pay frequency: {freq}", 20, x=x2)
    p.gap(30)

    gross = sum(amount for *_, amount in lines)
    hours = sum(h for _, h, _, _ in lines)
    rows = [[desc, f"{h:.2f}", rate, money(a)] for desc, h, rate, a in lines]
    rows.append(["Total gross pay", f"{hours:.2f}", "", money(gross)])
    p.table(["Earnings", "Hours", "Rate", "This period"], rows, [0, 520, 700, 880],
            bold_last=True)  # fmt: skip
    p.gap(14)

    if student_fica_exempt:
        deds = [("Social Security", 0.0), ("Medicare", 0.0)]
        note = "Student FICA exemption applies (enrolled at least half-time)."
    else:
        deds = [("Social Security (6.2%)", round(gross * 0.062, 2)),
                ("Medicare (1.45%)", round(gross * 0.0145, 2))]  # fmt: skip
        note = "No federal or state income tax withheld this period (sample)."
    total_ded = sum(a for _, a in deds)
    p.table(["Deductions", "This period"], [[n, money(a)] for n, a in deds]
            + [["Total deductions", money(total_ded)]], [0, 880], bold_last=True)  # fmt: skip
    p.text(note, 18, fill=MUTED)
    p.gap(24)

    top = p.y
    p.gap(14)
    p.text("NET PAY", 30, "bold", x=MARGIN + 10, advance=False)
    p.right(money(gross - total_ded), 34, "bold", y=p.y - 2)
    p.y += 52
    p.text(f"Year-to-date gross: {money(ytd)}", 20, x=MARGIN + 10, fill=MUTED)
    p.gap(4)
    p.box(top, p.y, (40, 40, 40))
    p.gap(40)
    p.para("Direct deposit to account ending in 0000 (sample). This statement is not a check.",
           18)  # fmt: skip
    return p


def doctor_note(doc: ExtractedDocument) -> Page:
    f = doc.fields
    p = Page()
    p.text("Riverbend Family Medicine (sample)", 34, "bold", fill=(20, 83, 45))
    p.text("12 Hypothetical Road, Lock Haven, PA 00000  ·  Tel (555) 010-0177  ·  Fax (555) 010-0178",
           19, fill=MUTED)  # fmt: skip
    p.rule((20, 83, 45), 4, 40)
    p.text(us_date(str(f["note_date"])), 22)
    p.gap(16)
    p.text("To: County Assistance Office", 22)
    p.text("Re: Caregiver statement for James Carter", 22, "bold")
    p.gap(24)
    p.para("To whom it may concern,")
    p.para(
        "I am the primary care physician for Eleanor Carter (date of birth 03/14/1948), whom I "
        "have treated since 2019. Mrs. Carter has moderate dementia (Alzheimer's type). Because "
        "of this condition she cannot safely live without supervision."
    )
    p.para(
        "She needs daily help with taking her medicines, preparing meals, bathing, and getting to "
        "medical appointments. She should not be left alone for long periods."
    )
    p.para(
        "Her son, James Carter, lives with her and is her main caregiver. He provides this care "
        "every day. I expect her need for this level of care to be permanent."
    )
    p.para("Please contact my office if you need more information.")
    p.gap(30)
    p.text("Sincerely,", 22)
    p.gap(10)
    p.text("Susan Whitfield", 46, "sign", fill=(20, 40, 110))
    p.gap(4)
    p.d.line([(MARGIN, p.y), (MARGIN + 420, p.y)], fill=INK, width=2)
    p.gap(10)
    p.text("Susan Whitfield, MD (fictional)", 22, "bold")
    p.text("Family Medicine  ·  NPI 0000000000 (sample)", 20, fill=MUTED)
    return p


def enrollment_letter(doc: ExtractedDocument) -> Page:
    f = doc.fields
    p = Page()
    p.text("Mountain Laurel University (sample)", 34, "bold", fill=(91, 33, 182))
    p.text("Office of the Registrar  ·  Altoona Campus (fictional)", 22, fill=MUTED)
    p.text("1 Imaginary Hall, Altoona, PA 00000  ·  registrar@example.edu", 19, fill=MUTED)
    p.rule((91, 33, 182), 4, 40)
    p.text(us_date(str(f["letter_date"])), 22)
    p.gap(16)
    p.text("ENROLLMENT VERIFICATION", 30, "bold")
    p.gap(10)
    p.para(
        "This letter certifies that the student named below is enrolled at Mountain Laurel "
        "University for the term shown. This information comes from official registrar records "
        "as of the date above."
    )
    p.gap(6)
    p.table(
        ["Item", "Details"],
        [
            ["Student", str(f["student"])],
            ["Student ID", "SAMPLE-90210"],
            ["Term", str(f["term"])],
            [
                "Term dates",
                f"{short_date(str(f['term_start']))} - {short_date(str(f['term_end']))}",
            ],
            ["Credits enrolled", str(f["credits"])],
            ["Enrollment status", "Half-time (6-11 credits)"],
            ["Program", "B.S. Biology (undergraduate)"],
        ],
        [0, 500],
        size=22,
    )
    p.gap(10)
    p.para("Full-time is 12 or more credits. Half-time is 6 to 11 credits per semester.", 20)
    p.gap(30)
    p.text("Dana Okafor", 44, "sign", fill=(60, 30, 120))
    p.d.line([(MARGIN, p.y + 4), (MARGIN + 420, p.y + 4)], fill=INK, width=2)
    p.gap(16)
    p.text("Dana Okafor, Associate Registrar (fictional)", 22, "bold")
    p.gap(30)
    p.para("Not valid without the registrar's seal. (This is a sample. There is no seal.)", 18)
    return p


def aid_offer(doc: ExtractedDocument) -> Page:
    f = doc.fields
    p = Page()
    p.text("Mountain Laurel University (sample)", 34, "bold", fill=(91, 33, 182))
    p.text("Office of Student Aid  ·  Altoona Campus (fictional)", 22, fill=MUTED)
    p.text("1 Imaginary Hall, Altoona, PA 00000  ·  studentaid@example.edu", 19, fill=MUTED)
    p.rule((91, 33, 182), 4, 40)
    p.text(us_date(str(f["offer_date"])), 22)
    p.gap(16)
    p.text(f"{f['award_year']} FINANCIAL AID OFFER", 30, "bold")
    p.gap(6)
    p.table(
        ["Student information", ""],
        [
            ["Student", str(f["student"])],
            ["Student ID", "SAMPLE-55120"],
            ["Term", str(f["term"])],
            ["Enrollment status", f"Half-time ({f['credits']} credits)"],
            ["Class standing", "Sophomore"],
        ],
        [0, 500],
        size=22,
    )
    p.gap(10)
    ws, pell = float(f["work_study_award"]), float(f["federal_pell_grant"])
    p.table(
        ["Award", "Fall", "Spring", "Year"],
        [
            ["Federal Pell Grant", money(pell / 2), money(pell / 2), money(pell)],
            ["Federal Work-Study", money(ws / 2), money(ws / 2), money(ws)],
            ["Total offered", money((pell + ws) / 2), money((pell + ws) / 2), money(pell + ws)],
        ],
        [0, 560, 760, 900],
        size=22,
        bold_last=True,
    )
    p.gap(14)
    p.para(
        "Federal Work-Study is paid as you work in an approved campus job, up to the amount above. "
        "It is not taken off your bill. Your department supervisor sets your schedule."
    )
    p.para(
        "Awards assume half-time enrollment. If your credits change, your aid may change. "
        "Accept or decline each award in the student portal (sample)."
    )
    p.gap(20)
    p.text("Office of Student Aid (fictional)", 22, "bold")
    p.gap(20)
    p.text("This offer is a sample created for a student project. It was not sent by any school.",
           18, fill=MUTED)  # fmt: skip
    return p


def snap_denial(doc: ExtractedDocument, address: list[str]) -> Page:
    f = doc.fields
    p = Page()
    p.text("Pennsylvania Department of Human Services (sample)", 34, "bold")
    p.text(f"{f['county']} County Assistance Office (sample)  ·  Office of Income Maintenance", 20,
           fill=MUTED)  # fmt: skip
    p.text("100 Example Plaza, Suite 0, Sampletown, PA 00000  ·  Phone (555) 010-0142", 20,
           fill=MUTED)  # fmt: skip
    p.gap(6)
    p.rule((30, 58, 138), 4)
    p.text(f"Notice date: {us_date(str(f['notice_date']))}", 22, advance=False)
    p.right(f"Case number: {f['case_number']}", 22, "bold")
    p.y += 32
    p.right("Notice code: SN-DN (sample)", 18, y=p.y, fill=MUTED)
    p.gap(18)
    for line in address:
        p.text(line, 22)
    p.gap(26)
    p.text("NOTICE OF DECISION: SNAP", 30, "bold")
    p.gap(8)
    top = p.y
    p.gap(16)
    p.text("Your application for SNAP is DENIED", 28, "bold", x=MARGIN + 10)
    p.para(
        f"We looked at your application dated {us_date(str(f['application_date']))}.", 22,
        x=MARGIN + 10, gap=4,
    )  # fmt: skip
    p.text("Reason:", 22, "bold", x=MARGIN + 10)
    p.para(str(f["reason_text"]), 24, "bold", x=MARGIN + 30, gap=4)
    p.text("Rule used: 7 CFR 273.5 (sample)", 20, x=MARGIN + 10, fill=MUTED)
    p.gap(8)
    p.box(top, p.y)
    p.gap(28)
    p.text("Your right to appeal", 26, "bold")
    p.para(
        "If you think this decision is wrong, you can ask for a fair hearing. You can also "
        "apply again at any time. Use the appeal form that came with this notice, or call or "
        "write your County Assistance Office."
    )
    p.para("For SNAP, you may ask for a hearing within 90 days of the date of this notice.")
    p.para(
        "Si necesita esta carta en español, llame a su oficina de asistencia del condado "
        "(número de ejemplo arriba).",
        20,
    )
    p.gap(10)
    p.text("This notice is a sample created for a student project. It was not sent by any "
           "government agency.", 18, fill=MUTED)  # fmt: skip
    return p


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    paystub(
        MARIA_STUB_1,
        "88 Placeholder Ave, Apt 2, Altoona, PA 00000",
        [
            ("Cleaning jobs", 20.0, "$17.00", 340.00),
            ("Delivery jobs (per-trip pay)", 8.5, "varies", 188.00),
        ],
        ytd=528.00,
        pay_date="2026-11-21",
    ).finish(OUT / "maria-paystub-1.png")
    paystub(
        MARIA_STUB_2,
        "88 Placeholder Ave, Apt 2, Altoona, PA 00000",
        [
            ("Cleaning jobs", 20.25, "$17.00", 344.25),
            ("Delivery jobs (per-trip pay)", 8.5, "varies", 189.25),
        ],
        ytd=1061.50,
        pay_date="2026-12-05",
    ).finish(OUT / "maria-paystub-2.png")

    dhs_notice(
        JAMES_NOTICE,
        ["James Carter", "415 Fictional Lane", "Lock Haven, PA 00000"],
        both_programs=False,
    ).finish(OUT / "james-dhs-notice.png")
    doctor_note(JAMES_DOCTOR).finish(OUT / "james-doctor-note.png")

    dhs_notice(
        PRIYA_NOTICE,
        ["Priya Raman", "230 Madeup Street, Unit 4B", "Altoona, PA 00000"],
        both_programs=True,
    ).finish(OUT / "priya-dhs-notice.png")
    enrollment_letter(PRIYA_ENROLLMENT).finish(OUT / "priya-enrollment-letter.png")
    paystub(
        PRIYA_STUB,
        "230 Madeup Street, Unit 4B, Altoona, PA 00000",
        [("Student worker - dining hall", 4.6, "$12.00", 55.20)],
        ytd=55.20,
        pay_date="2026-12-04",
        student_fica_exempt=True,
    ).finish(OUT / "priya-paystub.png")

    aid_offer(JORDAN_AID).finish(OUT / "jordan-aid-offer.png")
    snap_denial(
        JORDAN_SNAP_NOTICE,
        ["Jordan Ellis", "19 Notreal Avenue, Apt 3", "Altoona, PA 00000"],
    ).finish(OUT / "jordan-snap-denial.png")

    write_sample_hashes()


def write_sample_hashes() -> None:
    """Record the SHA-256 of every file in OUT, for content matching in DEMO_MODE."""
    lines = [
        '"""SHA-256 of each bundled sample document in frontend/public/demo-docs/.',
        "",
        "Generated by scripts/make_demo_docs.py. Do not edit by hand: regenerate the samples and",
        "commit both. In DEMO_MODE an upload gets a canned result only if its bytes hash to one of",
        'these. tests/test_uploads.py checks the table against the files."""',
        "",
        "SAMPLE_SHA256: dict[str, str] = {",
    ]
    for path in sorted(OUT.iterdir()):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f'    "{path.name}": "{digest}",')
    lines.append("}")
    HASHES.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1:] == ["--hashes-only"]:
        write_sample_hashes()  # the images were changed some other way; just refresh the table
    else:
        main()
