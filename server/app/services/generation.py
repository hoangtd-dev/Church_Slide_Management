"""Use case: xem trước, dựng file và render kiểm tra. Không lưu lại kết quả."""

import base64
import logging
import re

from pydantic import BaseModel

from app.domain.layout import LayoutSettings
from app.domain.lyrics.cleaner import parse_song
from app.domain.measure import TextMeasurer
from app.domain.models import (
    Issue,
    ParsedSong,
    ServiceConfig,
    Severity,
    SlideSpec,
    SongChoice,
)
from app.domain.records import TemplateRecord
from app.domain.report import Report, SlideCounts, build_report, count_slides
from app.domain.slides.composer import Composition, compose, default_file_name
from app.domain.slides.context import ComposeContext, ResolvedSong
from app.domain.slides.songs import compose_lyrics
from app.errors import AppError, BlockedError, BuildError, RenderUnavailableError
from app.infra.ports import DeckRenderer
from app.pptx.builder import build_presentation
from app.pptx.package import PackageError
from app.pptx.validator import validate_package
from app.pptx.verifier import verify_deck
from app.services.resolver import Resolution, ServiceResolver, VerseTable
from app.services.templates import TemplateService

logger = logging.getLogger(__name__)
_UNSAFE_NAME = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


class RenderContext(BaseModel):
    """Thông tin frontend cần để vẽ SlideSpec bằng CSS."""

    slide_width: int
    slide_height: int
    theme_colors: dict[str, str]
    media: dict[str, str]


class Preview(BaseModel):
    file_name: str
    slides: list[SlideSpec]
    issues: list[Issue]
    assumptions: list[str]
    counts: SlideCounts
    tables: list[VerseTable]
    render: RenderContext


class SongPreview(BaseModel):
    parsed: ParsedSong
    slides: list[SlideSpec]
    issues: list[Issue]
    render: RenderContext | None = None


class GeneratedDeck(BaseModel):
    """File vừa dựng, trả thẳng cho trình duyệt."""

    file_name: str
    content_base64: str
    report: Report
    # False khi nơi chạy server không có LibreOffice (ví dụ Vercel): không có ảnh kiểm tra.
    can_render: bool


class RenderedGrids(BaseModel):
    images_base64: list[str]


def safe_file_name(config: ServiceConfig) -> str:
    name = _UNSAFE_NAME.sub("_", config.file_name).strip(" .")
    if not name:
        return default_file_name(config)
    return name if name.lower().endswith(".pptx") else f"{name}.pptx"


def _encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


class GenerationService:
    def __init__(
        self,
        templates: TemplateService,
        resolver: ServiceResolver,
        renderer: DeckRenderer,
        settings: LayoutSettings,
    ):
        self._templates = templates
        self._resolver = resolver
        self._renderer = renderer
        self._settings = settings
        self._measurer = TextMeasurer(settings)

    # ---------------------------------------------------------------- Xem trước

    def preview(self, config: ServiceConfig) -> Preview:
        template, resolution, composition = self._compose(config)
        return Preview(
            file_name=safe_file_name(config),
            slides=composition.slides,
            issues=composition.context.issues,
            assumptions=composition.context.assumptions,
            counts=count_slides(composition.slides),
            tables=resolution.tables,
            render=self._render_context(template),
        )

    def preview_song(self, raw: str, parsed: ParsedSong | None = None) -> SongPreview:
        """Xem trước ngay trong thư viện bài hát."""
        parsed = parsed or parse_song(raw)
        template = self._templates.find()
        if template is None or template.analysis.missing_roles:
            return SongPreview(parsed=parsed, slides=[], issues=[])
        context = ComposeContext(template.analysis, self._settings, self._measurer)
        song = ResolvedSong(SongChoice(song_id="preview", skip_lyrics=True), "Xem trước", parsed)
        slides = compose_lyrics(context, song, "preview") if parsed.has_lyrics else []
        for number, slide in enumerate(slides, start=1):
            slide.number = number
        return SongPreview(
            parsed=parsed,
            slides=slides,
            issues=context.issues,
            render=self._render_context(template),
        )

    # ---------------------------------------------------------------- Dựng file

    def generate(self, config: ServiceConfig) -> GeneratedDeck:
        template, resolution, composition = self._compose(config)
        errors = [i for i in composition.context.issues if i.severity == Severity.ERROR]
        if errors:
            raise BlockedError(
                "Còn vấn đề cần xử lý trước khi tạo slide.",
                details=[i.model_dump() for i in errors],
            )

        analysis = template.analysis
        try:
            deck = build_presentation(self._templates.load(template), analysis, composition.slides)
        except PackageError as error:
            raise BuildError(f"Không dựng được file: {error}") from error
        if problems := validate_package(deck):
            logger.error("File dựng ra không hợp lệ: %s", problems)
            raise BuildError("File dựng ra không đạt kiểm tra OOXML.", details=problems)

        file_name = safe_file_name(config)
        checks = verify_deck(deck, composition.slides, analysis, self._settings)
        report = build_report(
            resolution.service, composition, file_name, resolution.sources, checks
        )
        return GeneratedDeck(
            file_name=file_name,
            content_base64=_encode(deck),
            report=report,
            can_render=self._renderer.available(),
        )

    def render(self, deck: bytes) -> RenderedGrids:
        """Lưới thumbnail của đúng file người dùng vừa nhận."""
        if not self._renderer.available():
            raise RenderUnavailableError(
                "Máy chủ chưa cài LibreOffice / poppler nên không render kiểm tra được."
            )
        if validate_package(deck):
            raise AppError("File gửi lên không phải .pptx hợp lệ.")
        try:
            grids = self._renderer.render_grids(deck)
        except Exception as error:  # noqa: BLE001 - LibreOffice / ảnh có nhiều kiểu lỗi
            logger.exception("Render thất bại")
            raise BuildError(f"Render thất bại: {error}") from error
        return RenderedGrids(images_base64=[_encode(image) for image in grids])

    # ---------------------------------------------------------------- Nội bộ

    def _compose(self, config: ServiceConfig) -> tuple[TemplateRecord, Resolution, Composition]:
        template = self._templates.get()
        resolution = self._resolver.resolve(config, self._settings)
        composition = compose(
            resolution.service, template.analysis, self._settings, self._measurer
        )
        composition.context.issues[:0] = resolution.issues
        return template, resolution, composition

    def _render_context(self, template: TemplateRecord) -> RenderContext:
        analysis = template.analysis
        return RenderContext(
            slide_width=analysis.slide_width,
            slide_height=analysis.slide_height,
            theme_colors=analysis.theme_colors,
            media=self._templates.media_urls(template),
        )
