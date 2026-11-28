"""Làm sạch lời bài hát và chia section (spec mục 4.2, 4.3).

Chỉ loại bỏ hợp âm / nhãn / ghi chú và chuẩn hóa khoảng trắng.
Không sửa chính tả, không thêm bớt lời.
"""

import re
from dataclasses import dataclass, field

from app.domain.lyrics.spelling import find_suspects
from app.domain.models import ParsedSong, Section, SectionType
from app.domain.text import collapse_spaces, nfc

_PUNCTUATION = ",.;:!?"
_CHORD = re.compile(r"\[[^\[\]\n]*\]")
_HYPHEN_BREAK = re.compile(r"(?<=\S)-\s+(?=([^\W\d_]))")
_REPEAT = re.compile(r"[(\[]\s*[xX]\s*(\d)\s*[)\]]|(?<![\w])[xX](\d)\s*$")
_CHORD_NOTE = re.compile(r"\([^()]*hợp\s*âm[^()]*\)", re.IGNORECASE)
_ENDING = re.compile(r"\(\s*rall\.?\s*\)\s*(ending)?", re.IGNORECASE)
_HOLD = re.compile(r"\bhold\s+for\b.*$", re.IGNORECASE)
_VERSE_NUMBER = re.compile(r"^\d+\.\s*")

_LABEL_WORDS: dict[str, SectionType | None] = {
    "verse": SectionType.VERSE,
    "câu": SectionType.VERSE,
    "chorus": SectionType.CHORUS,
    "điệp khúc": SectionType.CHORUS,
    "đk": SectionType.CHORUS,
    "dk": SectionType.CHORUS,
    "pre-chorus": SectionType.BRIDGE,
    "bridge": SectionType.BRIDGE,
    "bài": None,  # số thứ tự bài: bỏ, không đổi loại đoạn
}
_NEEDS_NUMBER = {"câu", "bài"}
_LABEL = re.compile(
    r"^[\[(]?\s*(?P<word>pre-?chorus|verse|chorus|bridge|điệp\s+khúc|đk|dk|câu|bài)"
    r"(?:\s*(?P<number>\d+))?"
    r"\s*(?:[\])]\s*[:.]?|[:.)]|-(?=\s)|(?=$))\s*",
    re.IGNORECASE,
)


@dataclass
class _Line:
    text: str
    label: SectionType | None = None
    has_label: bool = False
    repeat: int = 1


@dataclass
class _Block:
    """Một khối lời liền nhau; có thể bắt đầu bằng nhãn."""

    label: SectionType | None = None
    lines: list[str] = field(default_factory=list)
    repeat: int = 1
    numbered: bool = False


def remove_chords(line: str) -> str:
    """`Hallelu[G]jah` -> `Hallelujah`; hợp âm giữa hai từ -> một dấu cách."""

    def replacement(match: re.Match[str]) -> str:
        before = line[match.start() - 1] if match.start() > 0 else ""
        after = line[match.end()] if match.end() < len(line) else ""
        return " " if before and before in _PUNCTUATION and after.isalpha() else ""

    return collapse_spaces(_CHORD.sub(replacement, line))


def join_split_syllables(line: str) -> str:
    """`Ha- lê-lu- gia` -> `Ha-lê-lu-gia` (chỉ khi sau dấu cách là chữ thường)."""
    return _HYPHEN_BREAK.sub(lambda m: "-" if m.group(1).islower() else m.group(0), line)


def _extract_label(line: str) -> tuple[str, SectionType | None, bool]:
    match = _LABEL.match(line)
    if not match:
        return line, None, False
    word = collapse_spaces(match.group("word").lower()).replace("prechorus", "pre-chorus")
    if word in _NEEDS_NUMBER and not match.group("number"):
        return line, None, False
    return line[match.end() :].strip(), _LABEL_WORDS[word], True


def _clean_line(raw: str) -> _Line:
    line = collapse_spaces(raw)
    repeat = 1
    if marker := _REPEAT.search(line):
        repeat = int(marker.group(1) or marker.group(2))
        line = collapse_spaces(line[: marker.start()] + " " + line[marker.end() :])

    # Nhãn dạng [Chorus] phải nhận trước khi bỏ hợp âm.
    line, label, has_label = _extract_label(line)
    line = join_split_syllables(remove_chords(line))
    if not has_label:
        line, label, has_label = _extract_label(line)

    line = _CHORD_NOTE.sub(" ", line)
    line = _ENDING.sub(" ", line)
    line = _HOLD.sub("", line)
    return _Line(collapse_spaces(line), label, has_label, max(repeat, 1))


def _to_blocks(raw: str) -> list[_Block]:
    blocks: list[_Block] = []
    current: _Block | None = None

    for raw_line in raw.splitlines():
        if not raw_line.strip():
            current = None
            continue
        line = _clean_line(raw_line)
        if not (line.text or line.has_label or line.repeat > 1):
            continue  # dòng chỉ có hợp âm / ghi chú: không ngắt khối

        if current is None or (line.has_label and line.label is not None and current.lines):
            current = _Block()
            blocks.append(current)
        if line.label is not None:
            current.label = line.label

        text = line.text
        if not current.lines and _VERSE_NUMBER.match(text):
            current.numbered = True
            text = _VERSE_NUMBER.sub("", text)
        if text:
            current.lines.append(text)
        current.repeat = max(current.repeat, line.repeat)

    return blocks


def _to_sections(blocks: list[_Block]) -> tuple[list[Section], list[str]]:
    """Gộp các khối liền nhau thuộc cùng một khổ / điệp khúc thành một section."""
    sections: list[Section] = []
    warnings: list[str] = []
    current: Section | None = None

    for block in blocks:
        new_type = block.label or (SectionType.VERSE if block.numbered else None)
        if new_type is not None:
            current = Section(type=new_type)
            sections.append(current)

        repeats = block.repeat > 1
        if repeats and block.lines:
            # Điệp khúc: lặp cả điệp khúc. Đoạn khác: chỉ lặp khối mang (x2).
            if current is None or (current.type != SectionType.CHORUS and current.lines):
                current = Section(type=current.type if current else SectionType.VERSE)
                sections.append(current)
        elif block.lines and current is None:
            current = Section()
            sections.append(current)

        if current is not None:
            current.lines.extend(block.lines)
            if repeats and current.lines:
                current.repeat = block.repeat
                current = None

    for section in sections:
        if not section.lines and section.type == SectionType.CHORUS:
            warnings.append(
                "Có nhãn Điệp khúc nhưng không kèm lời; app không tự chép lại điệp khúc."
            )
    return [s for s in sections if s.lines], warnings


def parse_song(raw: str) -> ParsedSong:
    sections, warnings = _to_sections(
        _to_blocks(nfc(raw.replace("\r\n", "\n").replace("\r", "\n")))
    )
    all_lines = [line for section in sections for line in section.lines]
    return ParsedSong(sections=sections, warnings=warnings + find_suspects(all_lines))
