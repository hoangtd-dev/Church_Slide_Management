"""Nhận dạng địa chỉ Kinh Thánh gõ tắt / không dấu / sai chính tả (spec mục 6.4)."""

import re
from difflib import SequenceMatcher

from pydantic import BaseModel, Field

from app.domain.bible.books import BOOKS, Book
from app.domain.text import collapse_spaces, nfc, search_key, strip_diacritics

CONFIDENCE_THRESHOLD = 0.85
_NUMERALS = {"1": 1, "2": 2, "3": 3, "i": 1, "ii": 2, "iii": 3}
_PREFIX = re.compile(r"^(?P<num>iii|ii|i|[123])(?P<sep>[\s.\-]*)(?P<rest>.+)$")
_REFERENCE = re.compile(
    r"^(?P<book>.*?[a-z].*?)[\s.,]*"
    r"(?:(?<![a-z])(?:doan|chuong|ch\.?)\s*)?"
    r"(?P<chapter>\d+)"
    r"(?:\s*[:.]\s*(?P<verses>\d+(?:\s*[-–]\s*\d+)?(?:\s*,\s*\d+(?:\s*[-–]\s*\d+)?)*))?"
    r"[\s.]*$"
)
_CONTINUATION = re.compile(r"^(?P<chapter>\d+)(?:\s*:\s*(?P<verses>[\d\s,\-–]+))?$")
# Dấu phẩy mở địa chỉ mới: theo sau là "C:V" hoặc tên sách.
_NEW_REFERENCE_COMMA = re.compile(r",\s*(?=\d+\s*:|[123]?\s*[^\d\s,\-–])")


class BookSuggestion(BaseModel):
    book_idx: int
    name: str
    score: float


class ParsedReference(BaseModel):
    input: str
    book_idx: int | None = None
    book_name: str | None = None
    chapter: int | None = None
    verses: list[int] = Field(default_factory=list, description="Rỗng = cả chương")
    v_from: int | None = None
    v_to: int | None = None
    confidence: float = 0.0
    needs_confirmation: bool = True
    suggestions: list[BookSuggestion] = Field(default_factory=list)
    error: str | None = None


def _key(value: str) -> str:
    return search_key(value).replace("y", "i")


def _book_number(book: Book) -> int:
    return int(book.name[0]) if book.name[0].isdigit() else 0


def _base_keys(book: Book) -> set[str]:
    """Khóa bí danh không gồm số thứ tự sách."""
    return {_key(re.sub(r"^[123]\s*", "", alias)) for alias in book.aliases}


_INDEX: dict[tuple[int, str], Book] = {}
for _book in BOOKS:
    for _alias_key in _base_keys(_book):
        _INDEX.setdefault((_book_number(_book), _alias_key), _book)


def _split_number(text: str) -> tuple[int, str]:
    """Tách tiền tố số `I/II/III/1/2/3` (kể cả viết liền) khỏi tên sách."""
    match = _PREFIX.match(text)
    if not match:
        return 0, _key(text)
    number = _NUMERALS[match["num"]]
    rest = _key(match["rest"])
    glued_roman = match["num"].startswith("i") and not match["sep"]
    if glued_roman and (number, rest) not in _INDEX:
        return 0, _key(text)
    return number, rest


def match_book(raw: str) -> tuple[Book | None, float, list[BookSuggestion]]:
    """Trả về (sách khớp nhất, độ tin cậy 0..1, gợi ý)."""
    text = collapse_spaces(strip_diacritics(nfc(raw)).lower()).strip(" .,")
    number, key = _split_number(text)
    if exact := _INDEX.get((number, key)):
        return exact, 1.0, []

    scored: dict[int, float] = {}
    for (book_number, alias_key), book in _INDEX.items():
        score = SequenceMatcher(None, key, alias_key).ratio()
        if book_number != number:
            # Quên gõ số ("Phiero") vẫn nên được gợi ý cao hơn là gõ sai số.
            score *= 0.8 if number == 0 else 0.6
        scored[book.idx] = max(score, scored.get(book.idx, 0))

    ranked = sorted(scored.items(), key=lambda item: (-item[1], item[0]))[:3]
    suggestions = [
        BookSuggestion(book_idx=idx, name=BOOKS[idx].name, score=round(score, 2))
        for idx, score in ranked
    ]
    best_idx, best_score = ranked[0]
    if best_score < 0.4:
        return None, best_score, suggestions
    return BOOKS[best_idx], min(best_score, 0.99), suggestions


def _expand_verses(spec: str | None) -> list[int]:
    if not spec:
        return []
    verses: set[int] = set()
    for part in spec.split(","):
        bounds = [int(n) for n in re.findall(r"\d+", part)]
        if not bounds:
            continue
        low, high = bounds[0], bounds[-1]
        verses.update(range(min(low, high), min(max(low, high), min(low, high) + 200) + 1))
    return sorted(verses)


def _build(
    source: str,
    book: Book,
    confidence: float,
    suggestions: list[BookSuggestion],
    chapter: int,
    verses: list[int],
) -> ParsedReference:
    if book.chapters == 1 and chapter > 1 and not verses:
        verses, chapter = [chapter], 1  # "Giu-đe 3" nghĩa là câu 3
    error = None
    if not 1 <= chapter <= book.chapters:
        error = f"{book.name} chỉ có {book.chapters} chương."
    return ParsedReference(
        input=source,
        book_idx=book.idx,
        book_name=book.name,
        chapter=chapter,
        verses=verses,
        v_from=verses[0] if verses else None,
        v_to=verses[-1] if verses else None,
        confidence=round(confidence, 2),
        needs_confirmation=confidence < CONFIDENCE_THRESHOLD or error is not None,
        suggestions=suggestions,
        error=error,
    )


def parse_references(text: str) -> list[ParsedReference]:
    """Nhận nhiều địa chỉ, ngăn cách bằng `;`, xuống dòng hoặc dấu phẩy."""
    results: list[ParsedReference] = []
    previous: tuple[Book, float, list[BookSuggestion]] | None = None

    for chunk in re.split(r"[;\n]", nfc(text)):
        for segment in _NEW_REFERENCE_COMMA.split(chunk):
            source = collapse_spaces(segment).strip(" ,.")
            if not source:
                continue
            normalized = strip_diacritics(source).lower()

            if continuation := _CONTINUATION.match(normalized):
                if previous:
                    book, confidence, suggestions = previous
                    results.append(
                        _build(
                            source,
                            book,
                            confidence,
                            suggestions,
                            int(continuation["chapter"]),
                            _expand_verses(continuation["verses"]),
                        )
                    )
                else:
                    results.append(ParsedReference(input=source, error="Thiếu tên sách."))
                continue

            match = _REFERENCE.match(normalized)
            if not match:
                results.append(
                    ParsedReference(
                        input=source, error="Không đọc được địa chỉ (thiếu số chương?)."
                    )
                )
                continue
            book, confidence, suggestions = match_book(match["book"])
            if book is None:
                results.append(
                    ParsedReference(
                        input=source, suggestions=suggestions, error="Không nhận ra tên sách."
                    )
                )
                continue
            previous = (book, confidence, suggestions)
            results.append(
                _build(
                    source,
                    book,
                    confidence,
                    suggestions,
                    int(match["chapter"]),
                    _expand_verses(match["verses"]),
                )
            )
    return results


def format_reference(
    book_name: str, chapter: int, verses: list[int], *, whole_chapter: bool = False
) -> str:
    """`Lu-ca 15:11-31`, `Giăng 3:1,3,5-6`, `2 Sử-ký 20`."""
    if whole_chapter or not verses:
        return f"{book_name} {chapter}"
    ranges: list[list[int]] = []
    for verse in sorted(set(verses)):
        if ranges and verse == ranges[-1][1] + 1:
            ranges[-1][1] = verse
        else:
            ranges.append([verse, verse])
    spans = ",".join(str(a) if a == b else f"{a}-{b}" for a, b in ranges)
    return f"{book_name} {chapter}:{spans}"
