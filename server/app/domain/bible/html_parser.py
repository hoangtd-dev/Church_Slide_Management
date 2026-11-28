"""Trích nội dung câu từ HTML vietchristian.com (spec mục 6.5).

HTML gốc đánh số câu bằng `<a class="VersePrintClass">N</a>`; sau khi trình duyệt
chạy script có thể là `<sup>N</sup>`. Parser nhận cả hai dạng.
"""

import re

from lxml import html

from app.domain.text import collapse_spaces, nfc, search_key

_END_MARK = "KinhThanh.app"
_INLINE_TAGS = {"a", "b", "i", "em", "strong", "span", "font", "u"}
_MARKER_XPATHS = (
    "//a[contains(concat(' ', normalize-space(@class), ' '), ' VersePrintClass ')]",
    "//sup",
)


class BibleParseError(ValueError):
    pass


def _find_markers(document: html.HtmlElement) -> list[html.HtmlElement]:
    for xpath in _MARKER_XPATHS:
        markers = [e for e in document.xpath(xpath) if (e.text_content() or "").strip().isdigit()]
        if markers:
            return markers
    return []


def parse_chapter(page: str, book_name: str, chapter: int) -> dict[int, str]:
    """Trả về {số câu: nguyên văn}. Ném lỗi nếu trang không đúng sách/chương."""
    document = html.document_fromstring(page)

    heading = collapse_spaces(" ".join(h.text_content() for h in document.xpath("//h1")[:1]))
    expected = search_key(f"{book_name} {chapter}")
    actual = search_key(heading.split(":")[0])
    if actual != expected:
        raise BibleParseError(
            f"Trang trả về “{heading or 'không có tiêu đề'}”, không khớp {book_name} {chapter}."
        )

    markers = _find_markers(document)
    if not markers:
        raise BibleParseError("Không tìm thấy câu nào trong trang.")

    marker_set = set(markers)
    parent = markers[0].getparent()
    verses: dict[int, list[str]] = {}
    current: int | None = None

    def append(text: str | None) -> None:
        if current is not None and text:
            verses[current].append(text)

    for child in parent:
        if child in marker_set:
            current = int(child.text_content().strip())
            verses.setdefault(current, [])
        elif not isinstance(child.tag, str):
            pass  # comment
        elif _END_MARK in child.text_content():
            break
        elif child.tag in _INLINE_TAGS:
            append(child.text_content())
        elif child.tag == "br":
            append(" ")
        append(child.tail)

    result = {
        number: nfc(collapse_spaces("".join(parts).split(f"@ {_END_MARK}")[0]))
        for number, parts in verses.items()
    }
    result = {number: text for number, text in result.items() if text}
    if not result:
        raise BibleParseError("Nội dung các câu rỗng.")
    return result


def looks_blocked(page: str) -> bool:
    lowered = page.lower()
    return any(mark in lowered for mark in ("captcha", "cf-challenge", "just a moment..."))


_NUMBERED_LINE = re.compile(r"^\s*(\d{1,3})\s*[.):]?\s+(.*\S)\s*$")


def split_numbered_line(line: str) -> tuple[int | None, str]:
    """Tách số câu ở đầu dòng nếu có."""
    if match := _NUMBERED_LINE.match(line):
        return int(match.group(1)), collapse_spaces(match.group(2))
    return None, collapse_spaces(line)
