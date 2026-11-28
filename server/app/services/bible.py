"""Tra Kinh Thánh trực tiếp từ nguồn. Không lưu vào cơ sở dữ liệu hay ổ đĩa.

Chương vừa tra được giữ tạm trong bộ nhớ ít phút, vì mỗi lần chỉnh cấu hình là một lần
xem trước: không đệm thì app gọi lại trang web liên tục.
"""

import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime

from pydantic import BaseModel

from app.domain.bible.books import get_book
from app.errors import AppError
from app.infra.ports import BibleSource

CACHE_SECONDS = 15 * 60


class Verse(BaseModel):
    verse: int
    text: str


class Chapter(BaseModel):
    book_idx: int
    book_name: str
    chapter: int
    verses: list[Verse]
    url: str
    fetched_at: datetime

    @property
    def texts(self) -> dict[int, str]:
        return {row.verse: row.text for row in self.verses}


class BibleService:
    def __init__(self, source: BibleSource, clock: Callable[[], float] = time.monotonic):
        self._source = source
        self._clock = clock
        self._lock = threading.Lock()
        self._recent: dict[tuple[int, int], tuple[float, Chapter]] = {}

    def chapter(self, book_idx: int, chapter: int) -> Chapter:
        self._check(book_idx, chapter)
        key = (book_idx, chapter)
        with self._lock:
            now = self._clock()
            self._recent = {k: v for k, v in self._recent.items() if v[0] > now}
            if key in self._recent:
                return self._recent[key][1]
        result = self._fetch(book_idx, chapter)
        with self._lock:
            self._recent[key] = (self._clock() + CACHE_SECONDS, result)
        return result

    def _fetch(self, book_idx: int, chapter: int) -> Chapter:
        verses = self._source.fetch_chapter(book_idx, chapter)
        return Chapter(
            book_idx=book_idx,
            book_name=get_book(book_idx).name,
            chapter=chapter,
            verses=[Verse(verse=n, text=t) for n, t in sorted(verses.items())],
            url=self._source.chapter_url(book_idx, chapter),
            fetched_at=datetime.now(UTC),
        )

    @staticmethod
    def _check(book_idx: int, chapter: int) -> None:
        try:
            book = get_book(book_idx)
        except ValueError as error:
            raise AppError(str(error)) from error
        if not 1 <= chapter <= book.chapters:
            raise AppError(f"{book.name} chỉ có {book.chapters} chương.")
