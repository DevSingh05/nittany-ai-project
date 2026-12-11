"""Read PDFs the way a person or a screen reader would: text in reading order, per page."""

import io
import re
from dataclasses import dataclass, field

import pypdf

HEADING_PT = 13  # section headings are 13.5 pt and the title is 20 pt, body text is 11 pt or less
FOOTER_MM = 20
HEADER_MM = 17
MM = 72 / 25.4


def reader(data: bytes) -> pypdf.PdfReader:
    assert data.startswith(b"%PDF")
    return pypdf.PdfReader(io.BytesIO(data))


def pdf_text(data: bytes) -> str:
    """All text in reading order, whitespace collapsed."""
    return re.sub(r"\s+", " ", " ".join(p.extract_text() for p in reader(data).pages))


def page_count(data: bytes) -> int:
    return len(reader(data).pages)


@dataclass
class PageInfo:
    height: float
    body_bottom: float = 0.0  # lowest body text, as a fraction of the page height from the top
    last_size: float = 0.0  # font size of the lowest body text
    sizes: list[float] = field(default_factory=list)


def page_infos(data: bytes) -> list[PageInfo]:
    """Where the body text of each page ends, ignoring the header and footer."""
    infos: list[PageInfo] = []
    for page in reader(data).pages:
        h = float(page.mediabox.height)
        info = PageInfo(height=h)
        lowest = [None, 0.0]  # (y from top, size)

        def visit(text, cm, tm, font_dict, font_size, info=info, h=h, lowest=lowest):
            if not text.strip():
                return
            y = cm[3] * tm[5] + cm[5]
            top = h - y
            if top < HEADER_MM * MM or top > h - FOOTER_MM * MM:
                return
            size = font_size * (abs(tm[3]) or 1) * abs(cm[3] or 1)
            info.sizes.append(round(size, 1))
            if lowest[0] is None or top > lowest[0] + 0.5:
                lowest[0], lowest[1] = top, size

        page.extract_text(visitor_text=visit)
        if lowest[0] is not None:
            info.body_bottom = lowest[0] / h
            info.last_size = lowest[1]
        infos.append(info)
    return infos
