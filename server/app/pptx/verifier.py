"""Soát nội dung và hình học của file đã dựng so với SlideSpec (spec mục 10)."""

import re

from app.domain.layout import LayoutSettings
from app.domain.models import SlideRole, SlideSpec, TemplateAnalysis
from app.pptx import shapes
from app.pptx.package import OoxmlPackage

_PLACEHOLDERS = re.compile(r"lorem|ipsum|\bTODO\b|\[insert", re.IGNORECASE)
_LEFTOVERS = re.compile(
    r"\[[^\]]*\]|\(\s*rall|hold for|^\s*(?:verse|chorus|bridge|câu)\s*\d*\s*:", re.IGNORECASE
)


def verify_deck(
    data: bytes, slides: list[SlideSpec], analysis: TemplateAnalysis, settings: LayoutSettings
) -> list[str]:
    package = OoxmlPackage.open(data)
    parts = package.slide_parts()
    if len(parts) != len(slides):
        return [f"Số slide trong file ({len(parts)}) khác dự kiến ({len(slides)})."]

    problems: list[str] = []
    sample = analysis.roles.get(SlideRole.SERMON_VERSE)
    sample_reference = _sample_reference(analysis) if sample else None

    for part, spec in zip(parts, slides, strict=True):
        root = package.xml(part)
        texts = [t for s in shapes.text_shapes(root) for t in shapes.paragraph_texts(s)]
        expected = [p.text for p in spec.paragraphs]
        if spec.ref_label is not None:
            expected.append(spec.ref_label)

        if sorted(texts) != sorted(expected):
            problems.append(f"Slide {spec.number}: chữ trong file khác dữ liệu nguồn.")
        for text in texts:
            if _PLACEHOLDERS.search(text) or (text == sample_reference and text not in expected):
                problems.append(f"Slide {spec.number}: còn chữ mẫu “{text}”.")
            if spec.part == 1 and _LEFTOVERS.search(text):
                problems.append(f"Slide {spec.number}: còn hợp âm / nhãn trong “{text}”.")
        problems += _check_geometry(spec, settings)
    return problems


def _sample_reference(analysis: TemplateAnalysis) -> str | None:
    number = analysis.roles[SlideRole.SERMON_VERSE].slide
    texts = analysis.slides[number - 1].texts
    return texts[-1] if texts else None


def _check_geometry(spec: SlideSpec, s: LayoutSettings) -> list[str]:
    box = spec.textbox
    if box is None or not spec.replace_text:
        return []
    outside = False
    if spec.kind == SlideRole.SONG_LYRICS:
        outside = (
            box.x < s.lyrics_x
            or box.x + box.cx > s.lyrics_x + s.lyrics_cx
            or box.y < s.lyrics_top
            or box.bottom > s.lyrics_bottom
        )
    elif spec.kind == SlideRole.DD_VERSE:
        outside = box.y < s.reading_top or box.bottom > s.reading_bottom
    elif spec.kind == SlideRole.SERMON_VERSE:
        outside = box.y < s.sermon_top or box.bottom > s.sermon_bottom
    return [f"Slide {spec.number}: textbox vượt vùng an toàn."] if outside else []
