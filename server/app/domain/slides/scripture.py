"""Phần 2 (Kinh Thánh đối đáp) và Phần 3 (Bài giảng): mỗi câu một slide (spec mục 7, 8).

Câu được canh giữa slide; câu cao quá thì dịch vừa đủ để nằm trong vùng cho phép.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from app.domain.layout import EMU_PER_PT, LayoutSettings
from app.domain.models import Rect, SlideRole, SlideSpec
from app.domain.slides.context import ComposeContext, ResolvedPassage, VerseLine


@dataclass(frozen=True)
class _Area:
    """Vùng dọc dành cho câu Kinh Thánh và các cỡ chữ được thử lần lượt."""

    top: int
    bottom: int
    sizes: Sequence[int]

    def y_for(self, height: int, settings: LayoutSettings) -> int:
        """Giữa slide nếu được; không thì ép vào trong vùng (ưu tiên không vượt mép trên)."""
        return max(self.top, min(settings.centred_y(height), self.bottom - height))


@dataclass(frozen=True)
class _Fit:
    size: int
    lines: int
    height: int
    fits: bool


def _fit(ctx: ComposeContext, text: str, area: _Area, forced: int | None) -> _Fit:
    """Chọn cỡ chữ lớn nhất mà câu nằm trọn trong vùng."""
    result: _Fit | None = None
    for size in (forced,) if forced is not None else area.sizes:
        lines = ctx.measurer.line_count(text, size, ctx.settings.slide_width)
        height = ctx.settings.box_height(lines, size)
        result = _Fit(size, lines, height, height <= area.bottom - area.top)
        if result.fits:
            return result
    assert result is not None
    return result


def _verse_slide(
    ctx: ComposeContext,
    role: SlideRole,
    part: int,
    key: str,
    text: str,
    area: _Area,
    group: str = "",
) -> SlideSpec:
    override = ctx.override(key)
    if override and override.texts is not None:
        text = " ".join(override.texts)
    fit = _fit(ctx, text, area, override.size if override else None)

    slide = ctx.new_slide(role, key, part, group)
    slide.paragraphs = ctx.paragraphs(role, [text], fit.size)
    slide.textbox = Rect(
        x=0,
        y=area.y_for(fit.height, ctx.settings),
        cx=ctx.settings.slide_width,
        cy=fit.height,
    )
    slide.line_count = fit.lines
    slide.shrunk = fit.size < area.sizes[0]
    slide.edited = bool(override and (override.texts is not None or override.size is not None))
    if not fit.fits:
        slide.warnings.append(f"Câu quá dài, vẫn tràn ở {fit.size}pt. Cần kiểm tra thủ công.")
    return slide


# --------------------------------------------------------------------------- Phần 2


def compose_reading(ctx: ComposeContext, verses: list[VerseLine]) -> list[SlideSpec]:
    settings = ctx.settings
    area = _Area(settings.reading_top, settings.reading_bottom, settings.reading_sizes)
    title = ctx.static_slide(SlideRole.DD_TITLE, "p2.title", 2)
    # Slide đối đáp không ghi số câu: các đoạn ghép lại thành một bài đọc liền.
    slides = [
        _verse_slide(ctx, SlideRole.DD_VERSE, 2, verse.key, verse.text, area) for verse in verses
    ]
    for position, slide in enumerate(slides):
        # Đọc đối đáp: câu đầu chữ thẳng, câu sau chữ nghiêng, rồi cứ thế xen kẽ.
        italic = position % 2 == 1
        slide.paragraphs = [p.model_copy(update={"italic": italic}) for p in slide.paragraphs]
        if slide.warnings:
            ctx.warn("verse_overflow", slide.warnings[0], 2, slide.key)
    return [title, *slides]


# --------------------------------------------------------------------------- Phần 3


def _reference_boxes(ctx: ComposeContext, label: str) -> tuple[Rect, Rect]:
    """Ô tham chiếu theo mẫu; nới rộng (giữ căn giữa) khi địa chỉ dài."""
    style = ctx.analysis.roles[SlideRole.SERMON_VERSE]
    assert style.ref_rect and style.ref_textbox and style.ref_style
    rect = style.ref_rect
    text_width = ctx.measurer.width(label, style.ref_style.size)
    needed = round((text_width + ctx.settings.ref_padding_pt) * EMU_PER_PT)
    if needed > rect.cx:
        width = min(needed, ctx.settings.slide_width)
        rect = rect.model_copy(update={"x": (ctx.settings.slide_width - width) // 2, "cx": width})

    textbox = style.ref_textbox
    if rect.cx > textbox.cx:
        textbox = textbox.model_copy(update={"x": rect.x, "cx": rect.cx})
    return rect, textbox


def compose_sermon(ctx: ComposeContext, passages: list[ResolvedPassage]) -> list[SlideSpec]:
    settings = ctx.settings
    area = _Area(settings.sermon_top, settings.sermon_bottom, settings.sermon_sizes)
    slides = [ctx.static_slide(SlideRole.SERMON_TITLE, "p3.title", 3)]
    for passage in passages:
        style = ctx.analysis.roles[SlideRole.SERMON_VERSE]
        rect, textbox = _reference_boxes(ctx, passage.label)
        for verse in passage.verses:
            slide = _verse_slide(
                ctx,
                SlideRole.SERMON_VERSE,
                3,
                verse.key,
                verse.numbered,
                area,
                passage.label,
            )
            slide.ref_label = passage.label
            slide.ref_rect = rect
            slide.ref_textbox = textbox
            slide.ref_style = style.ref_style
            if slide.warnings:
                ctx.warn("verse_overflow", f"{passage.label}: {slide.warnings[0]}", 3, slide.key)
            slides.append(slide)
    return slides
