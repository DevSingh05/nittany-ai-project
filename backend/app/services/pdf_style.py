"""Shared look for every PDF CoverageKeeper makes (proof packet, bundle, appeal, clinician letter).

Design rules adopted, with the sources they come from. Researched Dec 2026.

1. Put the answer first. The first page opens with a summary box that says the result in plain
   words and gives the one date that matters. Caseworkers and the SNAP model notice both lead
   with what is needed and by when, and say what happens if it is late.
   https://fns-prod.azureedge.us/sites/default/files/resource-files/Requested-Verification-Model-Notice-Annotated.pdf
   https://digital.gov/guides/plain-language/design/
2. Use real headings, short lists and tables, not walls of text. Headings get a clear hierarchy,
   lists let people scan, tables are for lists of things with attributes (documents, rules).
   Emphasis is bold only. No underlining (it reads as a link) and no all caps.
   https://digital.gov/guides/plain-language/design/
3. Plain, active sentences that talk to "you". Short sections, short words, present tense.
   https://digital.gov/guides/plain-language/writing/
4. A checklist uses real checkbox squares in one vertical list, with a positive label for each
   item, grouped under a heading that says what the list is for.
   https://designsystem.digital.gov/components/checkbox/
5. Say how to send it and send only copies. The model notice lists the ways (online, mail, fax,
   in person) as a short bulleted block and asks for copies because originals cannot be
   returned. PA DHS lists the same ways for COMPASS (upload on myCOMPASS PA or COMPASS, mail,
   drop off or fax to the County Assistance Office). Every page carries the person's name and
   case number so loose pages can be matched to the case (the MassLegalServices sample
   verification cover sheet asks for name and agency ID for the same reason).
   https://www.pa.gov/agencies/dhs/contact/compass.html
   https://www.pa.gov/services/dhs/apply-for-medicaid-benefits.html
   https://masslegalservices.org/node/55218
6. Keep a heading with the content under it, and avoid a nearly empty last page. Headings are
   never left alone at the bottom of a page, table rows are never split, and a table repeats
   its header row on the next page. (Layout practice drawn from the "simple design with use of
   whitespace" note in the FNS model notice, linked above.)
7. Text that people can read and tools can read. Body text is 11 pt in an embedded sans serif
   with full Spanish accents, and nothing is smaller than 8.5 pt (page footer only). Contrast
   of every text color against white is at least 4.5:1 (WCAG 2.2 success criterion 1.4.3).
   Color is never the only signal: each result is also written as a word ("Met", "Not met").
   https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
   https://assets.section508.gov/assets/files/PDF%20Accessibility%20Checklist%20(Alternate%20Description).pdf
8. Set the file properties: a descriptive document title (shown in the window title bar), the
   language (en-US or es-US), the author and the subject. Text is drawn in reading order, so
   copying or extracting it gives the page in the order it is read.
   https://assets.section508.gov/assets/files/PDF%20Accessibility%20Checklist%20(Alternate%20Description).pdf
9. Authentic means clear, orderly and credible, not a copy of a government form. No seal, logo,
   agency letterhead or form number. Every page says "Prepared by the person for the caseworker.
   Not an official DHS form." in the footer. Palette is dark teal and ink with one muted ochre
   accent. No violet, purple or indigo.
10. Letters look like letters: sender block with blanks, date, the office the letter goes to, a
    bold subject line, body, closing, signature line. The clinician letter stays on one page.

Not done: a tagged PDF structure tree (fpdf2 has no API for headings, lists and tables). The
text is in reading order and the title and language are set, but a screen reader gets untagged
text. Body text is 11 pt, not 12 pt, because the embedded font (DejaVu Sans) is wide and has
a large x-height: 11 pt looks like 12 pt in Helvetica or Arial.

Font: DejaVu Sans (regular, bold, oblique), in app/fonts with its license (LICENSE_DEJAVU).
The license allows copying, embedding and redistributing the fonts. fpdf2 embeds only the glyphs
a file uses, so each PDF stays small.
"""

from datetime import date
from pathlib import Path
from typing import Any

from fpdf import FPDF
from fpdf.enums import MethodReturnValue, XPos, YPos
from fpdf.prefs import ViewerPreferences

from app.schemas import Lang

FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
FAMILY = "DejaVu"

# ---------- palette (RGB). No violet, purple or indigo. ----------

INK = (28, 36, 43)
TEAL = (14, 82, 94)  # headings, rules, bars
TEAL_TINT = (230, 240, 242)  # summary box and table header fill
PANEL = (244, 246, 247)  # quiet panels
RULE = (176, 188, 194)  # hairlines
MUTED = (78, 88, 96)  # secondary text
ACCENT = (126, 80, 12)  # one muted ochre accent: deadlines and "still needed"
GOOD = (20, 92, 58)
BAD = (150, 30, 30)
WHITE = (255, 255, 255)

TEXT_COLORS = {
    "ink": INK,
    "teal": TEAL,
    "muted": MUTED,
    "accent": ACCENT,
    "good": GOOD,
    "bad": BAD,
}

# ---------- type scale (points) ----------

SIZE_TITLE = 20
SIZE_H2 = 13.5
SIZE_H3 = 11.5
SIZE_BODY = 11
SIZE_SMALL = 10
SIZE_FOOT = 8.5

NOT_OFFICIAL = {
    Lang.en: "Prepared by the person for the caseworker. Not an official DHS form.",
    Lang.es: "Preparado por la persona para el trabajador del caso. No es un formulario "
    "oficial del DHS.",
}
PROTOTYPE_LINE = {
    Lang.en: "Student prototype. Not legal advice.",
    Lang.es: "Prototipo de estudiantes. No es asesoría legal.",
}
PAGE_WORD = {Lang.en: "Page {p} of {n}", Lang.es: "Página {p} de {n}"}
LANG_TAG = {Lang.en: "en-US", Lang.es: "es-US"}

APP_NAME = "CoverageKeeper"


def lh(size: float) -> float:
    """Line height in mm for a font size in points (about 145 percent of the size)."""
    return round(size * 0.3528 * 1.45, 2)


def _lin(c: int) -> float:
    v = c / 255
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = (_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: tuple[int, int, int], b: tuple[int, int, int] = WHITE) -> float:
    """WCAG contrast ratio between two RGB colors (1 to 21)."""
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def fmt_date(d: date | None, lang: Lang) -> str:
    if d is None:
        return "-"
    if lang == Lang.es:
        meses = [
            "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
            "septiembre", "octubre", "noviembre", "diciembre",
        ]  # fmt: skip
        return f"{d.day} de {meses[d.month - 1]} de {d.year}"
    return f"{d:%B} {d.day}, {d.year}"


class StyledPDF(FPDF):
    """Letter-size page with a header, a footer with page numbers and the shared helpers."""

    def __init__(
        self,
        lang: Lang,
        title: str,
        today: date,
        subject: str = "",
        who: str = "",
        tight: int = 0,
    ) -> None:
        super().__init__(format="Letter")
        self.loc = lang
        self.doc_title = title
        self.today = today
        self.who = who
        self.letter_size = (9.5 if tight >= 2 else 10) if tight else SIZE_BODY
        # 1 = a little less space, to pull a short last page back. 2 = also smaller body text.
        self.tight = int(tight)
        self.set_auto_page_break(auto=True, margin=18.5 if tight else 21)
        self.set_margins(18, 18 if tight else 20, 18)
        self.add_font(FAMILY, "", str(FONT_DIR / "DejaVuSans.ttf"))
        self.add_font(FAMILY, "B", str(FONT_DIR / "DejaVuSans-Bold.ttf"))
        self.add_font(FAMILY, "I", str(FONT_DIR / "DejaVuSans-Oblique.ttf"))
        self.add_font(FAMILY, "BI", str(FONT_DIR / "DejaVuSans-Bold.ttf"))
        self.set_title(title)
        self.set_author(APP_NAME)
        self.set_creator(APP_NAME)
        self.set_subject(subject or title)
        self.set_lang(LANG_TAG[lang])
        self.viewer_preferences = ViewerPreferences(display_doc_title=True)
        self.alias_nb_pages()
        self.set_text_color(*INK)

    # ----- page furniture -----

    def header(self) -> None:
        self.set_font(FAMILY, "B", 9)
        self.set_text_color(*TEAL)
        self.set_xy(self.l_margin, 9)
        self.cell(60, 5, APP_NAME)
        self.set_font(FAMILY, "", 9)
        self.set_text_color(*MUTED)
        self.set_xy(self.l_margin + 60, 9)
        label = f"{self.doc_title}  |  {self.who}" if self.who else self.doc_title
        self.cell(self.epw - 60, 5, label, align="R")
        self.set_draw_color(*TEAL)
        self.set_line_width(0.4)
        self.line(self.l_margin, 14.5, self.w - self.r_margin, 14.5)
        self.set_text_color(*INK)
        self.set_xy(self.l_margin, self.t_margin)

    def footer(self) -> None:
        y = self.h - 17
        self.set_draw_color(*RULE)
        self.set_line_width(0.2)
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.set_text_color(*MUTED)
        self.set_font(FAMILY, "", SIZE_FOOT)
        self.set_xy(self.l_margin, y + 1.5)
        self.cell(self.epw, 4, NOT_OFFICIAL[self.loc])
        self.set_xy(self.l_margin, y + 6)
        self.cell(self.epw * 0.6, 4, PROTOTYPE_LINE[self.loc])
        self.set_font(FAMILY, "B", SIZE_FOOT)
        page = PAGE_WORD[self.loc].format(p=self.page_no(), n="{nb}")
        self.set_xy(self.l_margin + self.epw * 0.6, y + 6)
        self.cell(self.epw * 0.4, 4, f"{fmt_date(self.today, self.loc)}   |   {page}", align="R")
        self.set_text_color(*INK)

    # ----- measuring and keeping together -----

    @property
    def room(self) -> float:
        """Millimetres left on this page above the footer."""
        return self.page_break_trigger - self.get_y()

    def ensure(self, h: float) -> None:
        """Start a new page unless h millimetres fit here."""
        if h > self.room:
            self.add_page()

    def text_h(self, text: str, w: float, size: float, style: str = "", line: float = 0) -> float:
        self.set_font(FAMILY, style, size)
        line = line or lh(size)
        lines = self.multi_cell(
            w, line, text, dry_run=True, output=MethodReturnValue.LINES, align="L"
        )
        return max(1, len(lines)) * line

    def set_ink(self, color: str | tuple[int, int, int]) -> None:
        self.set_text_color(*(TEXT_COLORS[color] if isinstance(color, str) else color))

    # ----- text -----

    def h1(self, text: str) -> None:
        self.set_font(FAMILY, "B", SIZE_TITLE)
        self.set_ink(TEAL)
        self.multi_cell(0, lh(SIZE_TITLE), text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="L")
        self.set_ink(INK)
        self.ln(1)

    def h2(self, text: str, follow: float = 26) -> None:
        """Section heading. Moves to a new page unless `follow` mm of content fit below it."""
        h = lh(SIZE_H2) + 4
        self.ensure(h + follow + 5)
        if self.get_y() > self.t_margin + 1:
            self.ln(2 if self.tight else 3.5)
        self.set_font(FAMILY, "B", SIZE_H2)
        self.set_ink(TEAL)
        self.multi_cell(0, lh(SIZE_H2), text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="L")
        self.set_draw_color(*TEAL)
        self.set_line_width(0.5)
        y = self.get_y() + 0.6
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.set_ink(INK)
        self.set_y(y + 2.4)

    def h3(self, text: str, follow: float = 14) -> None:
        h = lh(SIZE_H3)
        self.ensure(h + follow)
        self.ln(1.5)
        self.set_font(FAMILY, "B", SIZE_H3)
        self.set_ink(INK)
        self.multi_cell(0, h, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="L")
        self.ln(0.8)

    def para(
        self,
        text: str,
        size: float = SIZE_BODY,
        style: str = "",
        color: str | tuple[int, int, int] = "ink",
        after: float = 1.8,
        x: float | None = None,
        w: float | None = None,
    ) -> None:
        x = self.l_margin if x is None else x
        w = (self.w - self.r_margin - x) if w is None else w
        size = min(size, 9.5) if self.tight >= 2 else size
        line = lh(size)
        total = self.text_h(text, w, size, style)
        # Never strand one line of a longer paragraph at the bottom of a page.
        self.ensure(min(total, 2 * line))
        self.set_font(FAMILY, style, size)
        self.set_ink(color)
        self.set_x(x)
        self.multi_cell(w, line, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="L")
        self.set_ink(INK)
        self.ln(after * 0.6 if self.tight else after)

    def bullet(
        self, text: str, mark: str = "•", size: float = SIZE_BODY, indent: float = 4
    ) -> None:
        w = self.epw - indent - 5
        total = self.text_h(text, w, size)
        self.ensure(min(total, 2 * lh(size)))
        y = self.get_y()
        self.set_font(FAMILY, "", size)
        self.set_ink(TEAL)
        self.set_xy(self.l_margin + indent, y)
        self.cell(5, lh(size), mark)
        self.set_ink(INK)
        self.set_xy(self.l_margin + indent + 5, y)
        self.multi_cell(w, lh(size), text, new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="L")
        self.ln(0.8)

    # ----- panels -----

    def panel(
        self,
        items: list[tuple[str, float, str, str | tuple[int, int, int], float]],
        fill: tuple[int, int, int] = PANEL,
        bar: tuple[int, int, int] | None = TEAL,
        pad: float = 3.4,
    ) -> None:
        """A shaded box. items = (text, size, style, color, space after in mm). Kept whole."""
        if self.tight:
            pad = pad * 0.75
            items = [(t, sz, st, c, g * 0.6) for t, sz, st, c, g in items]
        inner_w = self.epw - 2 * pad - (1.6 if bar else 0)
        h = 2 * pad
        for text, size, style, _c, gap in items:
            h += self.text_h(text, inner_w, size, style) + gap
        h -= items[-1][4] if items else 0
        self.ensure(h + 2)
        x, y = self.l_margin, self.get_y()
        self.set_fill_color(*fill)
        self.rect(x, y, self.epw, h, style="F")
        if bar:
            self.set_fill_color(*bar)
            self.rect(x, y, 1.6, h, style="F")
        cy = y + pad
        cx = x + pad + (1.6 if bar else 0)
        for text, size, style, color, gap in items:
            self.set_font(FAMILY, style, size)
            self.set_ink(color)
            self.set_xy(cx, cy)
            self.multi_cell(inner_w, lh(size), text, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L")
            cy = self.get_y() + gap
        self.set_ink(INK)
        self.set_xy(self.l_margin, y + h + 3)

    # ----- tables -----

    def _cell_box(
        self,
        x: float,
        y: float,
        w: float,
        text: str,
        size: float,
        style: str,
        color: str | tuple[int, int, int],
        align: str,
        pad: float,
    ) -> None:
        self.set_font(FAMILY, style, size)
        self.set_ink(color)
        self.set_xy(x + pad, y + pad)
        self.multi_cell(w - 2 * pad, lh(size), text, new_x=XPos.LEFT, new_y=YPos.NEXT, align=align)

    def table(
        self,
        rows: list[list[Any]],
        widths: list[float],
        header: list[str] | None = None,
        size: float = SIZE_SMALL,
        pad: float = 1.8,
        aligns: list[str] | None = None,
        zebra: bool = False,
        first_col_bold: bool = False,
        border: bool = True,
    ) -> None:
        """Rows are never split across pages and the header row repeats on the next page.

        A cell is a string or (text, style, color). widths are fractions that are scaled to fit.
        """
        pad = pad * 0.7 if self.tight else pad
        total = sum(widths)
        ws = [self.epw * w / total for w in widths]
        aligns = aligns or ["L"] * len(ws)

        def norm(cell: Any, col: int) -> tuple[str, str, str | tuple[int, int, int]]:
            if isinstance(cell, tuple):
                t, s, c = cell
                return str(t), s, c
            return str(cell), ("B" if first_col_bold and col == 0 else ""), "ink"

        def draw_row(
            cells: list[tuple[str, str, Any]],
            fill: tuple[int, int, int] | None,
            is_head: bool = False,
        ) -> float:
            h = (
                max(self.text_h(t, w - 2 * pad, size, s) for (t, s, _c), w in zip(cells, ws))
                + 2 * pad
            )
            x0, y0 = self.l_margin, self.get_y()
            if fill:
                self.set_fill_color(*fill)
                self.rect(x0, y0, self.epw, h, style="F")
            x = x0
            for i, ((t, s, c), w) in enumerate(zip(cells, ws)):
                self._cell_box(x, y0, w, t, size, "B" if is_head else s, c, aligns[i], pad)
                x += w
            if border:
                self.set_draw_color(*RULE)
                self.set_line_width(0.2)
                self.line(x0, y0 + h, x0 + self.epw, y0 + h)
            self.set_xy(x0, y0 + h)
            return h

        head_cells = [(t, "B", TEAL) for t in header] if header else None
        body = [[norm(c, i) for i, c in enumerate(r)] for r in rows]
        sizes = []
        for cells in body:
            sizes.append(
                max(self.text_h(t, w - 2 * pad, size, s) for (t, s, _c), w in zip(cells, ws))
                + 2 * pad
            )
        head_h = 0.0
        if head_cells:
            head_h = (
                max(
                    self.text_h(t, w - 2 * pad, size, "B") for (t, _s, _c), w in zip(head_cells, ws)
                )
                + 2 * pad
            )
            # Header and the first row travel together.
            self.ensure(head_h + (sizes[0] if sizes else 0))
            draw_row(head_cells, TEAL_TINT, is_head=True)
        for i, cells in enumerate(body):
            if sizes[i] > self.room:
                self.add_page()
                if head_cells:
                    draw_row(head_cells, TEAL_TINT, is_head=True)
            draw_row(cells, PANEL if zebra and i % 2 else None)
        self.ln(2.5)

    def checklist(self, items: list[tuple[str, bool, str]], size: float = SIZE_BODY) -> None:
        """Real checkbox squares in a vertical list. items = (text, done, status word)."""
        sq = 4.2
        status_w = 30.0 if any(st for _t, _d, st in items) else 0.0
        text_w = self.epw - sq - 4 - status_w - 2
        for text, done, status in items:
            h = self.text_h(text, text_w, size)
            if status_w:
                h = max(h, self.text_h(status, status_w, SIZE_SMALL, "B"))
            self.ensure(h + 2)
            x, y = self.l_margin + 1, self.get_y()
            self.set_draw_color(*TEAL)
            self.set_line_width(0.45)
            self.rect(x, y + 0.7, sq, sq)
            if done:
                self.set_draw_color(*GOOD)
                self.set_line_width(0.7)
                self.line(x + 0.8, y + 0.7 + sq * 0.55, x + sq * 0.42, y + 0.7 + sq - 0.9)
                self.line(x + sq * 0.42, y + 0.7 + sq - 0.9, x + sq - 0.7, y + 1.4)
            self.set_font(FAMILY, "", size)
            self.set_ink("ink")
            self.set_xy(x + sq + 3, y)
            self.multi_cell(text_w, lh(size), text, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L")
            if status_w:
                self.set_font(FAMILY, "B", SIZE_SMALL)
                self.set_ink("good" if done else "accent")
                self.set_xy(self.w - self.r_margin - status_w, y + 0.3)
                self.multi_cell(
                    status_w, lh(SIZE_SMALL), status, new_x=XPos.LEFT, new_y=YPos.NEXT, align="R"
                )
            self.set_ink("ink")
            self.set_xy(self.l_margin, y + h + 1.8)
            self.set_draw_color(*RULE)
            self.set_line_width(0.15)
            self.line(self.l_margin, self.get_y() - 0.9, self.w - self.r_margin, self.get_y() - 0.9)
        self.ln(1.5)

    def check_grid(self, items: list[str], cols: int = 2, size: float = SIZE_SMALL) -> None:
        """Empty checkbox squares in a grid that reads left to right, row by row."""
        size = min(size, 9.5) if self.tight >= 2 else size
        sq = 3.8
        col_w = self.epw / cols
        text_w = col_w - sq - 5
        for start in range(0, len(items), cols):
            row = items[start : start + cols]
            h = max(self.text_h(t, text_w, size) for t in row)
            self.ensure(h + 2)
            y = self.get_y()
            for c, text in enumerate(row):
                x = self.l_margin + c * col_w + 1
                self.set_draw_color(*TEAL)
                self.set_line_width(0.45)
                self.rect(x, y + 0.6, sq, sq)
                self.set_font(FAMILY, "", size)
                self.set_ink("ink")
                self.set_xy(x + sq + 2.5, y)
                self.multi_cell(text_w, lh(size), text, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L")
            self.set_xy(self.l_margin, y + h + 1.4)
        self.ln(0.5)

    def _card_metrics(
        self,
        subtitle: str,
        description: str,
        fields_caption: str,
        rows: list[tuple[str, str]],
    ) -> tuple[float, float, float, float, float, float, float, list[float], float]:
        key_w = 52.0
        val_w = self.epw - key_w - 6
        pad = 3.0
        inner = self.epw - 2 * pad
        head_h = lh(SIZE_BODY) + (lh(SIZE_SMALL) if subtitle else 0)
        desc_h = self.text_h(description, inner, SIZE_SMALL) + 1 if description else 0
        cap_h = (lh(SIZE_SMALL) + 0.5) if rows and fields_caption else 0
        row_hs = [
            max(
                self.text_h(k, key_w - 3, SIZE_SMALL),
                self.text_h(v, val_w, SIZE_SMALL, "B"),
            )
            + 1.4
            for k, v in rows
        ]
        total = 2 * pad + head_h + desc_h + cap_h + sum(row_hs)
        return key_w, val_w, pad, inner, head_h, desc_h, cap_h, row_hs, total

    def card_need(
        self,
        subtitle: str,
        description: str,
        fields_caption: str,
        rows: list[tuple[str, str]],
    ) -> float:
        """Height a card wants kept together (its whole height, or its top if it is very tall)."""
        *_, head_h, desc_h, cap_h, _rows, total = self._card_metrics(
            subtitle, description, fields_caption, rows
        )
        body_h = self.page_break_trigger - self.t_margin
        return total + 3 if total < body_h else head_h + desc_h + cap_h + 14

    def table_need(
        self,
        rows: list[list[Any]],
        widths: list[float],
        header: list[str] | None = None,
        size: float = SIZE_SMALL,
        pad: float = 1.8,
    ) -> float:
        """Height of the header row plus the first row of a table."""
        pad = pad * 0.7 if self.tight else pad
        total = sum(widths)
        ws = [self.epw * w / total for w in widths]

        def row_h(cells: list[Any], style: str | None = None) -> float:
            hs = []
            for c, w in zip(cells, ws):
                t, st = (str(c[0]), c[1]) if isinstance(c, tuple) else (str(c), "")
                hs.append(self.text_h(t, w - 2 * pad, size, style or st))
            return max(hs) + 2 * pad

        need = row_h(header, "B") if header else 0.0
        return need + (row_h(rows[0]) if rows else 0.0)

    def card(
        self,
        title: str,
        subtitle: str,
        description: str,
        fields_caption: str,
        rows: list[tuple[str, str]],
    ) -> None:
        """A small labeled card for one document: title, file name, one line, two-column fields."""
        key_w, val_w, pad, inner, head_h, desc_h, cap_h, row_hs, total = self._card_metrics(
            subtitle, description, fields_caption, rows
        )
        # Keep the whole card together when it fits on a page, else keep its top together.
        body_h = self.page_break_trigger - self.t_margin
        self.ensure(total + 3 if total < body_h else head_h + desc_h + cap_h + 14)
        x, y = self.l_margin, self.get_y()
        fit = min(total, self.room)
        self.set_fill_color(*PANEL)
        self.set_draw_color(*RULE)
        self.set_line_width(0.25)
        self.rect(x, y, self.epw, fit, style="DF")
        self.set_fill_color(*TEAL)
        self.rect(x, y, self.epw, 1.2, style="F")
        cy = y + pad + 0.6
        self.set_font(FAMILY, "B", SIZE_BODY)
        self.set_ink("teal")
        self.set_xy(x + pad, cy)
        self.multi_cell(inner, lh(SIZE_BODY), title, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L")
        cy = self.get_y()
        if subtitle:
            self.set_font(FAMILY, "", SIZE_SMALL)
            self.set_ink("muted")
            self.set_xy(x + pad, cy)
            self.multi_cell(
                inner, lh(SIZE_SMALL), subtitle, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L"
            )
            cy = self.get_y()
        if description:
            self.set_font(FAMILY, "", SIZE_SMALL)
            self.set_ink("ink")
            self.set_xy(x + pad, cy + 0.5)
            self.multi_cell(
                inner, lh(SIZE_SMALL), description, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L"
            )
            cy = self.get_y() + 0.5
        if rows and fields_caption:
            self.set_font(FAMILY, "B", SIZE_SMALL)
            self.set_ink("muted")
            self.set_xy(x + pad, cy)
            self.cell(inner, lh(SIZE_SMALL), fields_caption)
            cy += lh(SIZE_SMALL) + 0.5
        for (k, v), rh in zip(rows, row_hs):
            if cy + rh > self.page_break_trigger:
                self.add_page()
                cy = self.t_margin
            self.set_draw_color(*RULE)
            self.set_line_width(0.15)
            self.line(x + pad, cy, x + self.epw - pad, cy)
            self.set_font(FAMILY, "", SIZE_SMALL)
            self.set_ink("muted")
            self.set_xy(x + pad, cy + 0.7)
            self.multi_cell(
                key_w - 3, lh(SIZE_SMALL), k, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L"
            )
            self.set_font(FAMILY, "B", SIZE_SMALL)
            self.set_ink("ink")
            self.set_xy(x + pad + key_w, cy + 0.7)
            self.multi_cell(val_w, lh(SIZE_SMALL), v, new_x=XPos.LEFT, new_y=YPos.NEXT, align="L")
            cy += rh
        self.set_ink("ink")
        self.set_xy(self.l_margin, max(cy + pad, y + fit) + 2.5)

    def rule(self, space: float = 2.5) -> None:
        self.ln(space / 2)
        self.set_draw_color(*RULE)
        self.set_line_width(0.3)
        y = self.get_y()
        self.line(self.l_margin, y, self.w - self.r_margin, y)
        self.ln(space)

    # ----- fill-in fields -----

    def fill_grid(
        self,
        fields: list[tuple[str, str, int, float]],
        cols: int = 2,
    ) -> None:
        """Labeled lines to complete by hand, in a two-column grid.

        fields = (label, value, span, height in mm). A value is printed on its line when known,
        otherwise the line stays blank. A span of 2 uses the full width. Each line is at least
        60 mm long (a column is about 87 mm).
        """
        gap = 6.0
        col_w = (self.epw - gap * (cols - 1)) / cols
        scale = 0.8 if self.tight >= 2 else (0.85 if self.tight else 1.0)
        row: list[tuple[str, str, int, float]] = []
        used = 0

        def flush() -> None:
            nonlocal row, used
            if not row:
                return
            h = max(max(f[3] * scale, 11.5 if f[1] else 0) for f in row)
            self.ensure(h + 1)
            y = self.get_y()
            x = self.l_margin
            for label, value, span, _h in row:
                w = col_w * span + gap * (span - 1)
                self.set_font(FAMILY, "", SIZE_SMALL)
                self.set_ink("muted")
                self.set_xy(x, y)
                self.cell(w, 3.8, label)
                if value:
                    self.set_font(FAMILY, "B", SIZE_BODY)
                    self.set_ink("ink")
                    self.set_xy(x, y + h - 7.2)
                    self.cell(w, 5.2, value)
                self.set_draw_color(*INK)
                self.set_line_width(0.25)
                self.line(x, y + h - 1.6, x + w, y + h - 1.6)
                x += w + gap
            self.set_xy(self.l_margin, y + h + 1.2)
            row, used = [], 0

        for f in fields:
            span = min(f[2], cols)
            if used + span > cols:
                flush()
            row.append((f[0], f[1], span, f[3]))
            used += span
            if used >= cols:
                flush()
        flush()
        self.set_ink("ink")

    def write_lines(self, label: str, n: int = 2, step: float = 8.0) -> None:
        """A label and `n` full-width ruled lines for writing in your own words."""
        step = step * (0.85 if self.tight else 1.0)
        self.ensure(5 + n * step)
        self.set_font(FAMILY, "", SIZE_SMALL)
        self.set_ink("muted")
        self.cell(self.epw, 4, label, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        y = self.get_y()
        self.set_draw_color(*INK)
        self.set_line_width(0.25)
        for i in range(n):
            yy = y + step * (i + 1) - 1.6
            self.line(self.l_margin, yy, self.w - self.r_margin, yy)
        self.set_xy(self.l_margin, y + step * n + 1)
        self.set_ink("ink")

    # ----- letters -----

    def letter_line(self, kind: str, text: str) -> None:
        """One piece of a letter: from (sender block), date, to, re (subject), body, close, sign."""
        size = self.letter_size
        if kind == "from":
            self.para(text, size=size, after=0.9)
        elif kind == "date":
            self.ln(2)
            self.para(text, size=size, after=1)
        elif kind == "to":
            self.para(text, size=size, after=1)
        elif kind == "re":
            self.ln(1.5)
            self.para(text, size=size, style="B", after=3)
        elif kind == "body":
            self.para(text, size=size, after=2.6)
        elif kind == "close":
            self.ensure(30)
            self.ln(1)
            self.para(text, size=size, after=6)
        else:  # sign
            self.para(text, size=size, after=3)
