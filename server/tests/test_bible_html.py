import pytest

from app.domain.bible.html_parser import BibleParseError, parse_chapter


def page(marker: str, heading: str = "1 Tê-sa-lô-ni-ca 5") -> str:
    return f"""<html><body><div>
<p><a href="#">menu</a> <sup><span>mới</span></sup></p><h1>{heading}</h1>
<div id="player"></div></p>
{marker.format(16)} Hãy vui mừng  mãi mãi,
{marker.format(17)} cầu <i>nguyện</i> không thôi,
{marker.format(18)} phàm làm việc gì cũng phải tạ ơn Chúa.
<p><span>@</span> <a href="https://kinhthanh.app">KinhThanh.app</a></p>
<p><a>Gửi Tin Nhắn</a></p><script>var x = 1;</script>
</div></body></html>"""


@pytest.mark.parametrize("marker", ['<a href="#" class="VersePrintClass">{}</a>', "<sup>{}</sup>"])
def test_extracts_verses_for_both_markup_styles(marker):
    assert parse_chapter(page(marker), "1 Tê-sa-lô-ni-ca", 5) == {
        16: "Hãy vui mừng mãi mãi,",
        17: "cầu nguyện không thôi,",
        18: "phàm làm việc gì cũng phải tạ ơn Chúa.",
    }


def test_rejects_wrong_chapter():
    with pytest.raises(BibleParseError):
        parse_chapter(page("<sup>{}</sup>", "1 Tê-sa-lô-ni-ca 4"), "1 Tê-sa-lô-ni-ca", 5)


def test_rejects_page_without_verses():
    with pytest.raises(BibleParseError):
        parse_chapter("<html><body><h1>Giăng 3</h1></body></html>", "Giăng", 3)
