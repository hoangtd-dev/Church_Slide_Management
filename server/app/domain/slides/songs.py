"""Phần 1 - Bài hát: slide tiêu đề và slide lời (spec mục 4, 5)."""

from collections import Counter, deque
from dataclasses import dataclass, replace

from app.domain.lyrics.splitter import split_section
from app.domain.models import Rect, Section, SectionType, SlideRole, SlideSpec
from app.domain.slides.context import ComposeContext, ResolvedSong

CHORUS_PREFIX = "DK: "
_PART = 1


@dataclass
class _Group:
    """Các câu sẽ nằm chung một slide."""

    section: int
    start: int
    lines: list[str]
    size: int
    edited: bool = False

    def key(self, song_key: str) -> str:
        return f"{song_key}.s{self.section}.l{self.start}"


def expand_sections(sections: list[Section], apply_repeat: bool) -> list[Section]:
    """Nhân bản section có (xN) và gắn "DK: " vào câu đầu mỗi lần điệp khúc."""
    expanded: list[Section] = []
    for section in sections:
        for _ in range(section.repeat if apply_repeat else 1):
            lines = list(section.lines)
            if section.type == SectionType.CHORUS and lines:
                lines[0] = CHORUS_PREFIX + lines[0]
            expanded.append(Section(type=section.type, lines=lines))
    return expanded


def compose_songs(ctx: ComposeContext, songs: list[ResolvedSong]) -> list[SlideSpec]:
    slides: list[SlideSpec] = []
    seen: Counter[str] = Counter()
    for position, song in enumerate(songs, start=1):
        song_key = f"p1.{song.choice.song_id}#{seen[song.choice.song_id]}"
        seen[song.choice.song_id] += 1
        slides.append(_title_slide(ctx, song, position, song_key))
        slides.extend(compose_lyrics(ctx, song, song_key))
    return slides


def compose_lyrics(ctx: ComposeContext, song: ResolvedSong, song_key: str) -> list[SlideSpec]:
    if not song.parsed.has_lyrics:
        message = f"Bài “{song.title}” chưa có lời. Cần dán lời bài hát."
        report = ctx.warn if song.choice.skip_lyrics else ctx.error
        report("missing_lyrics", message, _PART, song.choice.song_id)
        return []

    if any(section.repeat > 1 for section in song.parsed.sections):
        state = "đã nhân đôi" if song.choice.repeat_x2 else "KHÔNG nhân đôi (đã tắt)"
        ctx.assumptions.append(
            f"Bài “{song.title}”: đoạn có ghi (xN) {state}; "
            "nếu (xN) ở điệp khúc thì lặp cả điệp khúc."
        )

    groups: list[_Group] = []
    for index, section in enumerate(expand_sections(song.parsed.sections, song.choice.repeat_x2)):
        split = split_section(section.lines, ctx.measurer, ctx.settings)
        if split.forced:
            ctx.warn(
                "lyrics_overflow",
                f"Bài “{song.title}” có câu quá dài, vượt {ctx.settings.lyrics_max_lines} dòng "
                f"ngay cả ở {split.size}pt. Hãy ngắt dòng trong lời.",
                _PART,
                song.choice.song_id,
            )
        groups.extend(
            _Group(index, start, section.lines[start:end], split.size)
            for start, end in split.groups
        )

    return [
        _lyric_slide(ctx, group, song, song_key)
        for group in _apply_layout_edits(ctx, groups, song_key)
    ]


def _apply_layout_edits(ctx: ComposeContext, groups: list[_Group], song_key: str) -> list[_Group]:
    """Tách / gộp slide theo chỉnh tay. Chỉ gộp trong cùng một section."""
    result: list[_Group] = []
    pending = deque(groups)
    while pending:
        group = pending.popleft()
        override = ctx.override(group.key(song_key))

        if override and override.split_at is not None and 0 < override.split_at < len(group.lines):
            cut = override.split_at
            pending.appendleft(replace(group, start=group.start + cut, lines=group.lines[cut:]))
            result.append(replace(group, lines=group.lines[:cut], edited=True))
            continue

        for _ in range(override.merge_next if override else 0):
            if not pending or pending[0].section != group.section:
                break
            following = pending.popleft()
            group = replace(
                group,
                lines=group.lines + following.lines,
                size=min(group.size, following.size),
                edited=True,
            )
        result.append(group)
    return result


def _lyric_slide(
    ctx: ComposeContext, group: _Group, song: ResolvedSong, song_key: str
) -> SlideSpec:
    settings = ctx.settings
    key = group.key(song_key)
    override = ctx.override(key)
    texts = group.lines
    size = group.size
    edited = group.edited
    if override and override.texts is not None:
        texts, edited = override.texts, True
    if override and override.size is not None:
        size, edited = override.size, True

    counts = [ctx.measurer.line_count(t, size, settings.lyrics_cx) for t in texts]
    total = sum(counts)
    height = settings.box_height(total, size)

    slide = ctx.new_slide(SlideRole.SONG_LYRICS, key, _PART, song.title)
    slide.paragraphs = ctx.paragraphs(SlideRole.SONG_LYRICS, texts, size)
    slide.textbox = Rect(
        x=settings.lyrics_x,
        y=max(settings.lyrics_top, settings.centred_y(height)),
        cx=settings.lyrics_cx,
        cy=height,
    )
    slide.line_count = total
    slide.shrunk = size < settings.lyrics_sizes[0]
    slide.edited = edited

    if slide.textbox.bottom > settings.lyrics_bottom:
        slide.warnings.append("Chữ vượt vùng an toàn: hãy tách slide hoặc giảm cỡ chữ.")
    if size < settings.lyrics_sizes[-1]:
        slide.warnings.append(
            f"Cỡ chữ {size}pt thấp hơn mức tối thiểu {settings.lyrics_sizes[-1]}pt."
        )
    wrapped = any(c > 1 for c in counts)
    if wrapped and len(texts) > settings.lyrics_max_sentences_when_wrapped:
        slide.warnings.append("Slide có câu bị xuống dòng nên tối đa 2 câu.")
    return slide


def _title_slide(
    ctx: ComposeContext, song: ResolvedSong, position: int, song_key: str
) -> SlideSpec:
    key = f"{song_key}.title"
    style = ctx.analysis.roles[SlideRole.SONG_TITLE]
    override = ctx.override(key)
    use_name = song.choice.title_mode == "name"
    texts = [song.title if use_name else f"Song {position}"]
    size = style.style.size
    if override:
        texts = override.texts if override.texts is not None else texts
        size = override.size or size

    slide = ctx.new_slide(SlideRole.SONG_TITLE, key, _PART, song.title)
    slide.paragraphs = ctx.paragraphs(SlideRole.SONG_TITLE, texts, size)
    slide.edited = bool(override)

    box = style.textbox
    assert box is not None
    total = sum(ctx.measurer.line_count(t, size, box.cx) for t in texts)
    slide.line_count = total
    # Tên bài dài nhiều dòng thì tính lại chiều cao; luôn canh giữa slide.
    height = ctx.settings.box_height(total, size) if total > 1 else box.cy
    slide.textbox = Rect(
        x=box.x,
        y=max(ctx.settings.lyrics_top, ctx.settings.centred_y(height)),
        cx=box.cx,
        cy=height,
    )
    return slide
