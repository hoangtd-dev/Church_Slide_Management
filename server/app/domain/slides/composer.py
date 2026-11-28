"""Ghép bìa → Phần 1 → Phần 2 → Phần 3 thành danh sách SlideSpec."""

from dataclasses import dataclass, field

from app.domain.layout import LayoutSettings
from app.domain.measure import TextMeasurer
from app.domain.models import Rect, ServiceConfig, SlideRole, SlideSpec, TemplateAnalysis
from app.domain.slides.context import ComposeContext, ResolvedPassage, ResolvedSong, VerseLine
from app.domain.slides.scripture import compose_reading, compose_sermon
from app.domain.slides.songs import compose_songs

_COVER_TITLE_SIZE = 44
_COVER_DATE_SIZE = 36


@dataclass(frozen=True)
class ResolvedService:
    """Cấu hình đã phân giải đủ nội dung (lời bài hát, câu Kinh Thánh)."""

    config: ServiceConfig
    songs: list[ResolvedSong] = field(default_factory=list)
    reading: list[VerseLine] = field(default_factory=list)
    passages: list[ResolvedPassage] = field(default_factory=list)
    # Các đoạn tạo nên Phần 2 (rỗng khi dán văn bản).
    reading_passages: list[ResolvedPassage] = field(default_factory=list)


@dataclass(frozen=True)
class Composition:
    slides: list[SlideSpec]
    context: ComposeContext


def display_date(config: ServiceConfig) -> str:
    d = config.service_date
    return f"{d.day}.{d.month}.{d.year}"


def default_file_name(config: ServiceConfig) -> str:
    return f"Thờ Phượng_{display_date(config)}.pptx"


def _cover(ctx: ComposeContext, config: ServiceConfig) -> SlideSpec:
    cover = ctx.new_slide(SlideRole.COVER, "cover", 0)
    cover.replace_text = False
    if not config.options.cover_text:
        return cover

    texts = [t for t in (config.options.cover_title.strip(), display_date(config)) if t]
    sizes = [_COVER_TITLE_SIZE] * (len(texts) - 1) + [_COVER_DATE_SIZE]
    base = ctx.analysis.roles[SlideRole.SONG_LYRICS].style
    cover.paragraphs = [
        ctx.paragraphs(SlideRole.SONG_LYRICS, [text], size)[0].model_copy(
            update={"color": "bg1", "italic": base.italic}
        )
        for text, size in zip(texts, sizes, strict=True)
    ]
    settings = ctx.settings
    lines = sum(
        ctx.measurer.line_count(p.text, p.size, settings.lyrics_cx) for p in cover.paragraphs
    )
    height = settings.box_height(lines, _COVER_TITLE_SIZE)
    cover.textbox = Rect(
        x=settings.lyrics_x,
        y=max(settings.lyrics_top, settings.lyrics_bottom - height),
        cx=settings.lyrics_cx,
        cy=height,
    )
    cover.line_count = lines
    cover.replace_text = True
    return cover


def compose(
    service: ResolvedService,
    analysis: TemplateAnalysis,
    settings: LayoutSettings,
    measurer: TextMeasurer,
) -> Composition:
    ctx = ComposeContext(analysis, settings, measurer, dict(service.config.overrides))
    if missing := analysis.missing_roles:
        ctx.error(
            "template_roles",
            "Mẫu thiếu slide cho vai trò: " + ", ".join(missing) + ". Hãy chọn ở trang Template.",
        )
        return Composition([], ctx)

    slides = [_cover(ctx, service.config), *compose_songs(ctx, service.songs)]
    if service.reading:
        slides += compose_reading(ctx, service.reading)
    if service.passages:
        slides += compose_sermon(ctx, service.passages)

    for number, slide in enumerate(slides, start=1):
        slide.number = number
    return Composition(slides, ctx)
