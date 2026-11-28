"""Nơi duy nhất ráp các hiện thực hạ tầng vào service (composition root)."""

from dataclasses import dataclass
from typing import Literal

from app.config import AppConfig
from app.domain.layout import LayoutSettings
from app.infra.json_songs import JsonSongRepository
from app.infra.local_templates import LocalTemplateRepository
from app.infra.ports import BibleSource, DeckRenderer, SongRepository, TemplateRepository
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
    session_secret: bytes,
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
            session_secret,
            config.session_days * 24 * 3600,
        ),
        songs=SongService(songs, config.song_limits),
        templates=template_service,
        bible=bible_service,
        generation=generation,
        max_upload_bytes=config.max_upload_mb * 1024 * 1024,
        cookie_samesite=config.cookie_samesite,
    )


def build_production_container(config: AppConfig) -> Container:
    return assemble(
        config,
        templates=LocalTemplateRepository(config.data_dir / "template"),
        songs=JsonSongRepository(config.data_dir / "songs.json"),
        source=VietChristianSource(config.bible_base_url, config.bible_min_interval),
        renderer=LibreOfficeRenderer(),
        session_secret=load_or_create_secret(config.data_dir / "session.key"),
    )
