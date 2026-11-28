"""Phân tích template: liệt kê slide, đoán vai trò, đọc hình học và kiểu chữ."""

import posixpath
import re

from lxml import etree

from app.domain.models import Rect, RoleStyle, SlideRole, SlideSummary, TemplateAnalysis
from app.domain.text import search_key
from app.pptx import shapes
from app.pptx.package import NS, PRESENTATION, REL_IMAGE, OoxmlPackage, PackageError

_MAIN_SHAPE = "TextBox 5"
_SONG_TITLE = re.compile(r"^song\d+$")
_TEXT_ROLES = (
    SlideRole.SONG_TITLE,
    SlideRole.SONG_LYRICS,
    SlideRole.DD_TITLE,
    SlideRole.DD_VERSE,
    SlideRole.SERMON_TITLE,
    SlideRole.SERMON_VERSE,
)


class _Slide:
    def __init__(self, package: OoxmlPackage, index: int, part: str, width: int, height: int):
        self.index = index
        self.part = part
        self.root = package.xml(part)
        self.bg_image = next(
            (posixpath.basename(t) for _, kind, t in package.targets(part) if kind == REL_IMAGE),
            None,
        )
        self.overlay_alpha = self._overlay_alpha(width, height)
        self.rectangle = self._reference_rectangle(height)

    def _overlay_alpha(self, width: int, height: int) -> int:
        for shape in shapes.text_shapes(self.root):
            rect = shapes.geometry(shape)
            alpha = shape.find("p:spPr/a:solidFill/*/a:alpha", NS)
            if rect and alpha is not None and rect.cx >= width and rect.cy >= height:
                return int(alpha.get("val"))
        return 0

    def _reference_rectangle(self, height: int):
        """Hình chữ nhật viền, không phải textbox, nằm ở nửa dưới slide."""
        for shape in shapes.text_shapes(self.root):
            rect = shapes.geometry(shape)
            if (
                rect
                and rect.y > height // 2
                and rect.cy < height // 3
                and shape.find("p:spPr/a:ln", NS) is not None
                and shape.find("p:nvSpPr/p:cNvSpPr[@txBox='1']", NS) is None
                and not shapes.paragraph_texts(shape)
            ):
                return shape
        return None

    @property
    def texts(self) -> list[str]:
        return [t for s in shapes.text_shapes(self.root) for t in shapes.paragraph_texts(s)]

    def reference_text_shape(self):
        if self.rectangle is None:
            return None
        box = shapes.geometry(self.rectangle)
        for shape in shapes.text_shapes(self.root):
            rect = shapes.geometry(shape)
            if rect and shapes.paragraph_texts(shape) and abs(rect.y - box.y) < box.cy // 2:
                return shape
        return None

    def main_text_shape(self):
        reference = self.reference_text_shape()
        candidates = [
            s
            for s in shapes.text_shapes(self.root)
            if s is not reference and shapes.paragraph_texts(s)
        ]
        named = [s for s in candidates if shapes.shape_name(s) == _MAIN_SHAPE]
        if named:
            return named[0]
        return max(candidates, key=lambda s: len("".join(shapes.paragraph_texts(s))), default=None)

    def decoration_lines(self) -> list[Rect]:
        result = []
        for connector in self.root.findall(".//p:cxnSp", NS):
            if rect := shapes.geometry(connector):
                result.append(rect)
        return result


def _theme_colors(package: OoxmlPackage) -> dict[str, str]:
    themes = sorted(n for n in package.parts if re.fullmatch(r"ppt/theme/theme\d+\.xml", n))
    if not themes:
        return {}
    scheme = package.xml(themes[0]).find(".//a:clrScheme", NS)
    if scheme is None:
        return {}
    colors = {}
    for entry in scheme:
        value = entry[0] if len(entry) else None
        if value is not None:
            name = etree.QName(entry).localname
            colors[name] = "#" + (value.get("lastClr") or value.get("val"))
    # Ánh xạ mặc định của slide master: nền sáng / chữ tối.
    colors.setdefault("bg1", colors.get("lt1", "#FFFFFF"))
    colors.setdefault("tx1", colors.get("dk1", "#000000"))
    colors.setdefault("bg2", colors.get("lt2", "#EEEEEE"))
    return colors


def _guess_roles(slides: list[_Slide]) -> dict[SlideRole, int]:
    keys = {s.index: search_key(" ".join(s.texts)) for s in slides}
    roles: dict[SlideRole, int] = {SlideRole.COVER: 1} if slides else {}

    def first(predicate, after: int = 0) -> _Slide | None:
        return next((s for s in slides if s.index > after and predicate(s)), None)

    def assign(role: SlideRole, slide: _Slide | None) -> None:
        if slide:
            roles[role] = slide.index

    assign(SlideRole.SONG_TITLE, first(lambda s: bool(_SONG_TITLE.match(keys[s.index]))))
    assign(SlideRole.DD_TITLE, first(lambda s: "kinhthanhdoidap" in keys[s.index]))
    assign(SlideRole.SERMON_TITLE, first(lambda s: keys[s.index] == "baigiang"))
    assign(
        SlideRole.SONG_LYRICS,
        first(lambda s: bool(s.texts), after=roles.get(SlideRole.SONG_TITLE, len(slides))),
    )
    assign(
        SlideRole.DD_VERSE,
        first(lambda s: bool(s.texts), after=roles.get(SlideRole.DD_TITLE, len(slides))),
    )
    assign(
        SlideRole.SERMON_VERSE,
        first(lambda s: s.reference_text_shape() is not None),
    )
    return roles


def _role_style(role: SlideRole, slide: _Slide) -> RoleStyle | None:
    style = RoleStyle(
        slide=slide.index,
        bg_image=slide.bg_image,
        overlay_alpha=slide.overlay_alpha,
        lines=slide.decoration_lines(),
    )
    if role not in _TEXT_ROLES:
        return style

    main = slide.main_text_shape()
    if main is None or shapes.geometry(main) is None:
        return None
    style.text_shape = shapes.shape_name(main)
    style.textbox = shapes.geometry(main)
    style.text = shapes.paragraph_texts(main)
    style.style = shapes.text_style(main)

    if role == SlideRole.SERMON_VERSE:
        reference = slide.reference_text_shape()
        if reference is None:
            return None
        style.ref_rect_shape = shapes.shape_name(slide.rectangle)
        style.ref_rect = shapes.geometry(slide.rectangle)
        style.ref_text_shape = shapes.shape_name(reference)
        style.ref_textbox = shapes.geometry(reference)
        style.ref_style = shapes.text_style(reference)
        # Mẫu thể hiện "in nghiêng" ở câu hoặc ở ô địa chỉ -> áp dụng cho cả hai (spec mục 2).
        italic = style.style.italic or style.ref_style.italic
        style.style.italic = style.ref_style.italic = italic
    return style


def analyze_template(data: bytes, role_map: dict[SlideRole, int] | None = None) -> TemplateAnalysis:
    """`role_map` do người dùng chọn sẽ ghi đè phần đoán tự động."""
    package = OoxmlPackage.open(data)
    size = package.xml(PRESENTATION).find("p:sldSz", NS)
    if size is None:
        raise PackageError("Template không khai báo khổ slide.")
    width, height = int(size.get("cx")), int(size.get("cy"))
    slides = [
        _Slide(package, index, part, width, height)
        for index, part in enumerate(package.slide_parts(), start=1)
    ]

    mapping = {**_guess_roles(slides), **(role_map or {})}
    roles: dict[SlideRole, RoleStyle] = {}
    for role, number in mapping.items():
        if 1 <= number <= len(slides) and (style := _role_style(role, slides[number - 1])):
            roles[role] = style

    return TemplateAnalysis(
        slide_width=width,
        slide_height=height,
        slides=[
            SlideSummary(
                index=s.index, texts=s.texts, bg_image=s.bg_image, overlay_alpha=s.overlay_alpha
            )
            for s in slides
        ],
        role_map={role: mapping[role] for role in roles},
        roles=roles,
        theme_colors=_theme_colors(package),
    )


def background_images(data: bytes, analysis: TemplateAnalysis) -> dict[str, bytes]:
    """Ảnh nền được các vai trò sử dụng, để frontend vẽ xem trước."""
    package = OoxmlPackage.open(data)
    names = {r.bg_image for r in analysis.roles.values() if r.bg_image}
    return {n: package.parts[f"ppt/media/{n}"] for n in names if f"ppt/media/{n}" in package.parts}
