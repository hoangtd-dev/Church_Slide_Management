import httpx
import pytest

from app.errors import BibleUnavailableError
from app.infra.vietchristian import VietChristianSource
from app.services.bible import CACHE_SECONDS, BibleService
from tests import fakes

PAGE = "<html><body><h1>Giăng 3</h1><div><sup>16</sup> Vì Đức Chúa Trời</div></body></html>"


def source(handler, browser=None) -> VietChristianSource:
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return VietChristianSource("https://x.test/kinhthanh", 0, client, browser)


def test_requests_the_documented_url():
    seen = []

    def handler(request):
        seen.append(str(request.url))
        return httpx.Response(200, content=PAGE.encode())

    assert source(handler).fetch_chapter(42, 3) == {16: "Vì Đức Chúa Trời"}
    assert seen == ["https://x.test/kinhthanh/tim.asp?btt/42/3"]


def test_blocked_request_falls_back_to_browser():
    blocked = source(lambda _: httpx.Response(403), browser=lambda _: PAGE)
    assert 16 in blocked.fetch_chapter(42, 3)


def test_reports_failure_instead_of_using_another_source():
    def broken_browser(_):
        raise RuntimeError("không có trình duyệt")

    with pytest.raises(BibleUnavailableError, match="thử lại"):
        source(lambda _: httpx.Response(403), broken_browser).fetch_chapter(42, 3)
    with pytest.raises(BibleUnavailableError):
        source(lambda _: httpx.Response(500)).fetch_chapter(42, 3)


def test_bible_chapters_are_only_held_briefly_in_memory():
    fake = fakes.FakeSource({(0, 1): {1: "a"}})
    now = [0.0]
    bible = BibleService(fake, clock=lambda: now[0])

    bible.chapter(0, 1)
    bible.chapter(0, 1)
    assert fake.calls == [(0, 1)]

    now[0] = CACHE_SECONDS + 1
    bible.chapter(0, 1)
    assert fake.calls == [(0, 1), (0, 1)]
