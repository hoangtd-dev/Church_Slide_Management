"""Quản lý thư viện bài hát và theo dõi sức chứa của nơi lưu."""

import uuid
from datetime import UTC, datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.domain.library import LibraryLimits, StorageStatus, storage_status
from app.domain.models import ParsedSong, Section
from app.domain.records import SongRecord
from app.errors import NotFoundError
from app.infra.ports import SongRepository
from app.services.resolver import lyrics_of

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class SongInput(BaseModel):
    title: Title
    author: str | None = Field(default=None, max_length=200)
    raw_lyrics: str = Field(default="", max_length=50_000)
    manual_sections: list[Section] | None = Field(default=None, max_length=100)


class SongView(BaseModel):
    """Bài hát kèm lời đã làm sạch để hiển thị."""

    id: str
    title: str
    author: str | None
    raw_lyrics: str
    manual_override: bool
    parsed: ParsedSong
    created_at: datetime


class SongLibrary(BaseModel):
    songs: list[SongView]
    storage: StorageStatus


def _view(song: SongRecord) -> SongView:
    return SongView(
        **song.model_dump(exclude={"manual_sections"}),
        manual_override=song.manual_sections is not None,
        parsed=lyrics_of(song),
    )


class SongService:
    def __init__(self, repository: SongRepository, limits: LibraryLimits):
        self._repository = repository
        self._limits = limits

    def library(self) -> SongLibrary:
        songs = sorted(self._repository.all(), key=lambda s: s.title.casefold())
        return SongLibrary(
            songs=[_view(song) for song in songs],
            storage=storage_status(len(songs), self._repository.size_bytes(), self._limits),
        )

    def create(self, values: list[SongInput]) -> list[SongView]:
        """Thêm một hoặc nhiều bài trong một lần ghi."""
        now = datetime.now(UTC)
        records = [
            SongRecord(id=str(uuid.uuid4()), created_at=now, **value.model_dump())
            for value in values
        ]
        self._repository.add(records)
        return [_view(record) for record in records]

    def update(self, song_id: str, value: SongInput) -> SongView:
        current = self._repository.get_many([song_id]).get(song_id)
        if current is not None:
            record = SongRecord(id=song_id, created_at=current.created_at, **value.model_dump())
            if self._repository.update(record):
                return _view(record)
        raise NotFoundError("Không tìm thấy bài hát.")

    def delete(self, song_id: str) -> None:
        if not self._repository.delete(song_id):
            raise NotFoundError("Không tìm thấy bài hát.")
