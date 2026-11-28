"""Giao diện mà tầng service cần; hiện thực nằm ở các module cùng thư mục.

Bài hát và template là vài file trong một `FileStore` (đĩa hoặc Vercel Blob). Muốn chuyển sang
cơ sở dữ liệu sau này: viết lớp mới thỏa `SongRepository` rồi thay trong `app/container.py`.
"""

from typing import Protocol

from app.domain.records import SongRecord, TemplateRecord


class FileStore(Protocol):
    """Kho vài file nhỏ, gọi theo đường dẫn tương đối dùng dấu `/`."""

    def stamp(self, name: str) -> str | None:
        """Dấu hiệu rẻ tiền, đổi khi nội dung đổi; None nếu chưa có file."""

    def size(self, name: str) -> int:
        """Kích thước file; 0 nếu chưa có."""

    def read(self, name: str) -> bytes | None: ...
    def write(self, name: str, data: bytes) -> None:
        """Ghi đè; không bao giờ để lại file ghi dở."""

    def create(self, name: str, data: bytes) -> bool:
        """Ghi nếu file chưa có; False nếu đã có sẵn."""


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
