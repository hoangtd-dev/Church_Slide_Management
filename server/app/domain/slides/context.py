"""Ngữ cảnh dùng chung khi sinh SlideSpec và dữ liệu đầu vào đã phân giải."""

from dataclasses import dataclass, field

from app.domain.layout import LayoutSettings
from app.domain.measure import TextMeasurer
from app.domain.models import (
    Issue,
    Paragraph,
    ParsedSong,
    PassageConfig,
    Severity,
    SlideOverride,
    SlideRole,
    SlideSpec,
    SongChoice,
    TemplateAnalysis,
)

# --------------------------------------------------------------------------- Đầu vào


@dataclass(frozen=True)
class ResolvedSong:
    choice: SongChoice
    title: str
    parsed: ParsedSong


@dataclass(frozen=True)
class VerseLine:
    """Một câu sẽ lên một slide."""

    key: str
    number: int | None
    text: str

    @property
    def numbered(self) -> str:
        """Câu kèm số câu (nếu có)."""
        return f"{self.number} {self.text}" if self.number is not None else self.text


@dataclass(frozen=True)
class ResolvedPassage:
    config: PassageConfig
    label: str
    verses: list[VerseLine]


# --------------------------------------------------------------------------- Ngữ cảnh


@dataclass
class ComposeContext:
    analysis: TemplateAnalysis
    settings: LayoutSettings
    measurer: TextMeasurer
    overrides: dict[str, SlideOverride] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)

    def error(self, code: str, message: str, part: int | None = None, ref: str | None = None):
        self.issues.append(
            Issue(code=code, message=message, severity=Severity.ERROR, part=part, ref=ref)
        )

    def warn(self, code: str, message: str, part: int | None = None, ref: str | None = None):
        self.issues.append(Issue(code=code, message=message, part=part, ref=ref))

    def override(self, key: str) -> SlideOverride | None:
        return self.overrides.get(key)

    def new_slide(self, role: SlideRole, key: str, part: int, group: str = "") -> SlideSpec:
        """Khung slide thừa hưởng giao diện từ slide mẫu của `role`."""
        style = self.analysis.roles[role]
        return SlideSpec(
            key=key,
            part=part,
            kind=role,
            group=group,
            template_slide=style.slide,
            bg_image=style.bg_image,
            overlay_alpha=style.overlay_alpha,
            lines=style.lines,
        )

    def paragraphs(self, role: SlideRole, texts: list[str], size: int) -> list[Paragraph]:
        style = self.analysis.roles[role].style
        return [Paragraph(text=t, size=size, italic=style.italic, color=style.color) for t in texts]

    def static_slide(self, role: SlideRole, key: str, part: int) -> SlideSpec:
        """Slide giữ chữ của mẫu (trừ khi người dùng sửa), khối chữ được đưa vào giữa slide."""
        style = self.analysis.roles[role]
        slide = self.new_slide(role, key, part)
        slide.textbox = style.textbox
        slide.paragraphs = self.paragraphs(role, style.text, style.style.size)
        slide.replace_text = False

        override = self.override(key)
        if override and (override.texts is not None or override.size is not None):
            size = override.size or style.style.size
            texts = override.texts if override.texts is not None else style.text
            slide.paragraphs = self.paragraphs(role, texts, size)
            slide.replace_text = slide.edited = True
        self._centre_vertically(slide)
        return slide

    def _centre_vertically(self, slide: SlideSpec) -> None:
        """Dời textbox cùng các đường trang trí để cả khối nằm giữa slide."""
        if slide.textbox is None:
            return
        blocks = [slide.textbox, *slide.lines]
        top = min(block.y for block in blocks)
        offset = self.settings.centred_y(max(block.bottom for block in blocks) - top) - top
        slide.textbox = slide.textbox.model_copy(update={"y": slide.textbox.y + offset})
        slide.lines = [line.model_copy(update={"y": line.y + offset}) for line in slide.lines]
