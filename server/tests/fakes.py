"""Thay thế cho dịch vụ bên ngoài khi test. Nơi lưu dữ liệu dùng bản thật trong thư mục tạm."""

from app.errors import BibleUnavailableError


class FakeSource:
    def __init__(self, chapters: dict[tuple[int, int], dict[int, str]] | None = None):
        self.chapters = chapters or {}
        self.calls: list[tuple[int, int]] = []

    def chapter_url(self, book_idx, chapter):
        return f"https://example.test/{book_idx}/{chapter}"

    def fetch_chapter(self, book_idx, chapter):
        self.calls.append((book_idx, chapter))
        if (book_idx, chapter) not in self.chapters:
            raise BibleUnavailableError("Không tải được.")
        return self.chapters[(book_idx, chapter)]


class FakeRenderer:
    def __init__(self, available=True):
        self.is_available = available

    def available(self):
        return self.is_available

    def render_grids(self, deck):
        return [b"png"]
