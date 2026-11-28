"""Nơi duy nhất ráp các hiện thực hạ tầng vào service (composition root)."""

import os
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal

from app.config import AppConfig
from app.domain.layout import LayoutSettings
from app.infra.blob_files import BlobFileStore
from app.infra.disk_files import DiskFileStore
from app.infra.file_templates import FileTemplateRepository
from app.infra.json_songs import JsonSongRepository
from app.infra.ports import (
    BibleSource,
    DeckRenderer,
    FileStore,
    SongRepository,
    TemplateRepository,
)
from app.infra.renderer import LibreOfficeRenderer
from app.infra.secret import load_or_create_secret
from app.infra.vietchristian import VietChristianSource
from app.services.auth import AuthService
from app.services.bible import BibleService
from app.services.generation import GenerationService
from app.services.resolver import ServiceResolver
from app.services.songs import SongService
from app.services.templates import TemplateService


@dataclass
class Container:
    auth: AuthService
    songs: SongService
    templates: TemplateService
    bible: BibleService
    generation: GenerationService
    max_upload_bytes: int
    cookie_samesite: Literal["lax", "none"]


def assemble(
    config: AppConfig,
    *,
    templates: TemplateRepository,
    songs: SongRepository,
    source: BibleSource,
    renderer: DeckRenderer,
    load_secret: Callable[[], bytes],
) -> Container:
    template_service = TemplateService(templates)
    bible_service = BibleService(source)
    generation = GenerationService(
        template_service,
        ServiceResolver(songs, bible_service),
        renderer,
        LayoutSettings(),
    )
    return Container(
        auth=AuthService(
            config.app_username,
            config.app_password.get_secret_value(),
            load_secret,
            config.session_days * 24 * 3600,
        ),
        songs=SongService(songs, config.song_limits),
        templates=template_service,
        bible=bible_service,
        generation=generation,
        max_upload_bytes=config.max_upload_mb * 1024 * 1024,
        cookie_samesite=config.cookie_samesite,
    )


def _missing_blob_help(variables: Iterable[str]) -> str:
    """Giải thích vì sao đang dùng ổ đĩa; chỉ nêu tên biến, không bao giờ nêu giá trị."""
    related = sorted(
        name
        for name in variables
        if "BLOB" in name.upper() or name.upper().endswith(("STORE_ID", "READ_WRITE_TOKEN"))
    )
    return (
        "Server chưa dùng Vercel Blob vì không thấy biến BLOB_STORE_ID hay "
        f"BLOB_READ_WRITE_TOKEN (biến liên quan đang thấy: {', '.join(related) or 'không có'}). "
        "Thêm biến cho đúng project server, môi trường Production, rồi Redeploy."
    )


def build_production_container(config: AppConfig) -> Container:
    files: FileStore = (
        BlobFileStore()
        if config.uses_blob
        else DiskFileStore(config.data_dir, _missing_blob_help(os.environ))
    )
    return assemble(
        config,
        templates=FileTemplateRepository(files),
        songs=JsonSongRepository(files),
        source=VietChristianSource(config.bible_base_url, config.bible_min_interval),
        renderer=LibreOfficeRenderer(),
        load_secret=lambda: load_or_create_secret(files),
    )
