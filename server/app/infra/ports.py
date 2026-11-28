"""Giao diện mà tầng service cần; hiện thực nằm ở các module cùng thư mục.

Muốn chuyển sang cơ sở dữ liệu sau này: viết lớp mới thỏa các giao diện lưu trữ bên dưới
rồi thay trong `app/container.py`.
"""

from typing import Protocol

from app.domain.records import SongRecord, TemplateRecord


class TemplateRepository(Protocol):
    def version(self) -> str | None:
        """Mã của nội dung file mẫu hiện có; None nếu chưa có file."""

    def get(self) -> TemplateRecord | None:
        """Kết quả phân tích đã lưu (có thể cũ hơn file)."""

    def read_file(self) -> bytes: ...
    def replace(self, record: TemplateRecord, data: bytes) -> None:
        """Lưu file mẫu mới đè lên bản cũ."""

    def update(self, record: TemplateRecord) -> None:
        """Lưu thông tin phân tích; file không đổi."""


class SongRepository(Protocol):
    def all(self) -> list[SongRecord]: ...
    def get_many(self, ids: list[str]) -> dict[str, SongRecord]: ...
    def add(self, songs: list[SongRecord]) -> None: ...
    def update(self, song: SongRecord) -> bool: ...
    def delete(self, song_id: str) -> bool: ...
    def size_bytes(self) -> int: ...


class BibleSource(Protocol):
    def chapter_url(self, book_idx: int, chapter: int) -> str: ...
    def fetch_chapter(self, book_idx: int, chapter: int) -> dict[int, str]: ...


class DeckRenderer(Protocol):
    def available(self) -> bool: ...
    def render_grids(self, deck: bytes) -> list[bytes]: ...
