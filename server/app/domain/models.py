"""Mô hình dữ liệu dùng chung giữa domain, API và frontend."""

from datetime import date
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Rect(BaseModel):
    x: int
    y: int
    cx: int
    cy: int

    @property
    def bottom(self) -> int:
        return self.y + self.cy


# --------------------------------------------------------------------------- Bài hát


class SectionType(StrEnum):
    VERSE = "V"
    CHORUS = "DK"
    BRIDGE = "BR"


class Section(BaseModel):
    type: SectionType = SectionType.VERSE
    lines: list[str] = Field(default_factory=list)
    repeat: int = 1


class ParsedSong(BaseModel):
    sections: list[Section] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    @property
    def has_lyrics(self) -> bool:
        return any(section.lines for section in self.sections)


# --------------------------------------------------------------------------- Cấu hình buổi


class SongChoice(BaseModel):
    song_id: str
    title_mode: Literal["song_n", "name"] = "song_n"
    repeat_x2: bool = True
    skip_lyrics: bool = False


class PassageConfig(BaseModel):
    """Một đoạn Kinh Thánh (dùng cho cả Phần 2 và Phần 3)."""

    id: str
    book_idx: int
    chapter: int
    v_from: int | None = None
    v_to: int | None = None
    selected_verses: list[int] = Field(default_factory=list)
    label: str | None = Field(default=None, description="Nhãn sửa tay (Phần 3); None = tự sinh")
    confirmed_long: bool = Field(default=False, description="Chỉ Phần 3 cần xác nhận đoạn dài")
    source_input: str | None = Field(default=None, description="Địa chỉ người dùng đã gõ")


class ReadingConfig(BaseModel):
    """Phần 2: một hoặc nhiều đoạn Kinh Thánh, hoặc văn bản dán."""

    mode: Literal["bible", "paste"] = "bible"
    passages: list[PassageConfig] = Field(default_factory=list)
    pasted: str = ""
    excluded: list[int] = Field(default_factory=list, description="Chỉ số dòng dán bị bỏ")


class ServiceOptions(BaseModel):
    cover_text: bool = False
    cover_title: str = ""


class SlideOverride(BaseModel):
    texts: list[str] | None = None
    size: int | None = Field(default=None, ge=20, le=80)
    merge_next: int = Field(default=0, ge=0, le=50, description="Số slide kế tiếp gộp vào")
    split_at: int | None = None


class ServiceConfig(BaseModel):
    service_date: date
    file_name: str = ""
    options: ServiceOptions = Field(default_factory=ServiceOptions)
    songs: list[SongChoice] = Field(default_factory=list)
    part2: ReadingConfig | None = None
    part3: list[PassageConfig] = Field(default_factory=list)
    overrides: dict[str, SlideOverride] = Field(default_factory=dict)


# --------------------------------------------------------------------------- Template


class SlideRole(StrEnum):
    COVER = "cover"
    SONG_TITLE = "song_title"
    SONG_LYRICS = "song_lyrics"
    DD_TITLE = "dd_title"
    DD_VERSE = "dd_verse"
    SERMON_TITLE = "sermon_title"
    SERMON_VERSE = "sermon_verse"


class TextStyle(BaseModel):
    size: int = 44
    italic: bool = False
    color: str = "bg1"
    font: str = "CMG Sans Medium"


class RoleStyle(BaseModel):
    slide: int
    bg_image: str | None = None
    overlay_alpha: int = 0
    text_shape: str | None = None
    textbox: Rect | None = None
    text: list[str] = Field(default_factory=list)
    style: TextStyle = Field(default_factory=TextStyle)
    ref_rect_shape: str | None = None
    ref_rect: Rect | None = None
    ref_text_shape: str | None = None
    ref_textbox: Rect | None = None
    ref_style: TextStyle | None = None
    lines: list[Rect] = Field(default_factory=list)


class SlideSummary(BaseModel):
    index: int
    texts: list[str]
    bg_image: str | None = None
    overlay_alpha: int = 0


class TemplateAnalysis(BaseModel):
    slide_width: int
    slide_height: int
    slides: list[SlideSummary]
    role_map: dict[SlideRole, int]
    roles: dict[SlideRole, RoleStyle]
    theme_colors: dict[str, str] = Field(default_factory=dict)

    @property
    def missing_roles(self) -> list[SlideRole]:
        return [role for role in SlideRole if role not in self.roles]


# --------------------------------------------------------------------------- SlideSpec


class Paragraph(BaseModel):
    text: str
    size: int
    italic: bool = False
    color: str = "bg1"


class SlideSpec(BaseModel):
    key: str
    number: int = 0
    part: int
    kind: SlideRole
    group: str = ""
    template_slide: int
    bg_image: str | None = None
    overlay_alpha: int = 0
    paragraphs: list[Paragraph] = Field(default_factory=list)
    textbox: Rect | None = None
    replace_text: bool = True
    ref_label: str | None = None
    ref_rect: Rect | None = None
    ref_textbox: Rect | None = None
    ref_style: TextStyle | None = None
    lines: list[Rect] = Field(default_factory=list)
    line_count: int = 0
    warnings: list[str] = Field(default_factory=list)
    shrunk: bool = False
    edited: bool = False


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"


class Issue(BaseModel):
    code: str
    message: str
    severity: Severity = Severity.WARNING
    part: int | None = None
    ref: str | None = Field(default=None, description="song_id, passage id hoặc slide key")
