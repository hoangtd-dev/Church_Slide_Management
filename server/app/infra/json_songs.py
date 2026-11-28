"""Thư viện bài hát trong một file JSON.

File được đọc lại ở mỗi lần dùng (nên sửa tay file vẫn có hiệu lực) và được ghi lại toàn bộ
khi thay đổi. Trước mỗi lần ghi, bản đang có được chép sang `<tên>.bak`.
Chỉ an toàn khi một tiến trình API dùng file này.
"""

import threading
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, ValidationError

from app.domain.records import SongRecord
from app.errors import StorageError
from app.infra.files import atomic_write

_FORMAT_VERSION = 1


class _SongFile(BaseModel):
    version: int = _FORMAT_VERSION
    songs: list[SongRecord] = []


class JsonSongRepository:
    def __init__(self, path: Path):
        self._path = path
        self._backup = path.with_name(f"{path.name}.bak")
        self._lock = threading.Lock()

    def all(self) -> list[SongRecord]:
        return self._read().songs

    def get_many(self, ids: list[str]) -> dict[str, SongRecord]:
        wanted = set(ids)
        return {song.id: song for song in self.all() if song.id in wanted}

    def add(self, songs: list[SongRecord]) -> None:
        self._change(lambda current: [*current, *songs])

    def update(self, song: SongRecord) -> bool:
        return self._change(
            lambda current: [song if s.id == song.id else s for s in current],
            only_if_exists=song.id,
        )

    def delete(self, song_id: str) -> bool:
        return self._change(
            lambda current: [s for s in current if s.id != song_id], only_if_exists=song_id
        )

    def size_bytes(self) -> int:
        return self._path.stat().st_size if self._path.exists() else 0

    def _change(
        self,
        edit: Callable[[list[SongRecord]], list[SongRecord]],
        only_if_exists: str | None = None,
    ) -> bool:
        """Đọc - sửa - ghi trong cùng một khóa để hai yêu cầu không ghi đè nhau."""
        with self._lock:
            content = self._read()
            if only_if_exists and all(s.id != only_if_exists for s in content.songs):
                return False
            updated = _SongFile(songs=edit(content.songs))
            if self._path.exists():
                atomic_write(self._backup, self._path.read_bytes())
            atomic_write(self._path, updated.model_dump_json(indent=2).encode("utf-8"))
            return True

    def _read(self) -> _SongFile:
        if not self._path.exists():
            return _SongFile()
        try:
            content = _SongFile.model_validate_json(self._path.read_bytes())
        except (OSError, ValidationError) as error:
            # Không bao giờ ghi đè file không đọc được: dữ liệu vẫn còn để khôi phục.
            raise StorageError(
                f"Không đọc được {self._path.name}. App giữ nguyên file; hãy sửa lại hoặc "
                f"khôi phục từ {self._backup.name}."
            ) from error
        if content.version != _FORMAT_VERSION:
            raise StorageError(f"{self._path.name} dùng phiên bản định dạng không được hỗ trợ.")
        return content
