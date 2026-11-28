"""Chuyển cấu hình Phần 2 / Phần 3 và nội dung chương thành danh sách câu."""

from collections.abc import Mapping

from app.domain.bible.books import get_book
from app.domain.bible.html_parser import split_numbered_line
from app.domain.bible.references import format_reference
from app.domain.models import PassageConfig, ReadingConfig
from app.domain.slides.context import ResolvedPassage, VerseLine
from app.domain.text import nfc


def parse_pasted_reading(config: ReadingConfig) -> list[VerseLine]:
    """Mỗi dòng một câu. Số câu gõ ở đầu dòng được tách riêng (slide đối đáp không ghi)."""
    verses: list[VerseLine] = []
    lines = [line for line in nfc(config.pasted).splitlines() if line.strip()]
    for index, line in enumerate(lines):
        if index in config.excluded:
            continue
        number, text = split_numbered_line(line)
        verses.append(VerseLine(key=f"p2.l{index}", number=number, text=text))
    return verses


def requested_verses(passage: PassageConfig, chapter: Mapping[int, str]) -> list[int]:
    """Câu được tick; nếu không có thì theo khoảng từ-đến; nếu trống thì cả chương."""
    if passage.selected_verses:
        return sorted(set(passage.selected_verses))
    if passage.v_from is None and passage.v_to is None:
        return sorted(chapter)
    first = passage.v_from or 1
    last = passage.v_to or (passage.v_from or max(chapter, default=first))
    return list(range(first, last + 1))


def resolve_passage(
    passage: PassageConfig, chapter: Mapping[int, str], part: int = 3
) -> ResolvedPassage:
    numbers = [n for n in requested_verses(passage, chapter) if n in chapter]
    custom = (passage.label or "").strip()
    label = custom or format_reference(
        get_book(passage.book_idx).name,
        passage.chapter,
        numbers,
        whole_chapter=bool(chapter) and set(numbers) == set(chapter),
    )
    return ResolvedPassage(
        config=passage,
        label=label,
        verses=[
            VerseLine(key=f"p{part}.{passage.id}.v{n}", number=n, text=chapter[n]) for n in numbers
        ],
    )
