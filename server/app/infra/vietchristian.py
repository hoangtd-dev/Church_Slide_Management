"""Nguồn Kinh Thánh duy nhất: vietchristian.com, Bản Truyền Thống (spec mục 6).

Không bao giờ tự chuyển sang nguồn khác. Nếu bị chặn thì thử trình duyệt headless
(khi đã cài Playwright); vẫn lỗi thì báo cho người dùng.
"""

import logging
import threading
import time
from collections.abc import Callable

import httpx

from app.domain.bible.books import get_book
from app.domain.bible.html_parser import BibleParseError, looks_blocked, parse_chapter
from app.errors import BibleUnavailableError

logger = logging.getLogger(__name__)

_USER_AGENT = "ChurchSlideBuilder/1.0"
_BLOCKED_STATUS = {401, 403, 429, 503}

PageFetcher = Callable[[str], str]


class RateLimiter:
    def __init__(self, min_interval: float):
        self._interval = min_interval
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self) -> None:
        with self._lock:
            delay = self._next - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self._next = time.monotonic() + self._interval


class _Blocked(Exception):
    pass


def fetch_with_browser(url: str) -> str:
    """Tải trang bằng trình duyệt thật (tùy chọn, cần `pip install playwright`)."""
    from playwright.sync_api import sync_playwright

    origin = url.split("/kinhthanh/")[0]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(f"{origin}/kinhthanh/", wait_until="domcontentloaded")
            return page.evaluate("url => fetch(url).then(r => r.text())", url)
        finally:
            browser.close()


class VietChristianSource:
    def __init__(
        self,
        base_url: str,
        min_interval: float,
        client: httpx.Client | None = None,
        browser: PageFetcher | None = fetch_with_browser,
    ):
        self._base_url = base_url.rstrip("/")
        self._limiter = RateLimiter(min_interval)
        self._client = client or httpx.Client(
            timeout=30, follow_redirects=True, headers={"User-Agent": _USER_AGENT}
        )
        self._browser = browser

    def chapter_url(self, book_idx: int, chapter: int) -> str:
        return f"{self._base_url}/tim.asp?btt/{book_idx}/{chapter}"

    def fetch_chapter(self, book_idx: int, chapter: int) -> dict[int, str]:
        url = self.chapter_url(book_idx, chapter)
        book = get_book(book_idx)
        self._limiter.wait()
        try:
            try:
                page = self._fetch_http(url)
            except _Blocked:
                page = self._fetch_browser(url)
            return parse_chapter(page, book.name, chapter)
        except BibleParseError as error:
            raise BibleUnavailableError(f"Không đọc được {book.name} {chapter}: {error}") from error

    def _fetch_http(self, url: str) -> str:
        try:
            response = self._client.get(url)
        except httpx.HTTPError as error:
            raise BibleUnavailableError(
                "Không kết nối được vietchristian.com. Hãy thử lại sau."
            ) from error
        if response.status_code in _BLOCKED_STATUS:
            raise _Blocked
        if response.status_code != 200:
            raise BibleUnavailableError(f"vietchristian.com trả lỗi {response.status_code}.")
        page = response.content.decode("utf-8", errors="replace")
        if looks_blocked(page):
            raise _Blocked
        return page

    def _fetch_browser(self, url: str) -> str:
        failure = BibleUnavailableError(
            "vietchristian.com đang chặn truy cập tự động. Hãy thử lại sau "
            "(Phần 2 có thể dùng chế độ dán văn bản)."
        )
        if self._browser is None:
            raise failure
        try:
            page = self._browser(url)
        except Exception as error:  # noqa: BLE001 - Playwright thiếu hoặc lỗi trình duyệt
            logger.warning("Trình duyệt headless thất bại: %s", error)
            raise failure from error
        if looks_blocked(page):
            raise failure
        return page
