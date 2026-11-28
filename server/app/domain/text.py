"""Tiện ích chuỗi tiếng Việt."""

import re
import unicodedata


def nfc(value: str) -> str:
    return unicodedata.normalize("NFC", value)


def strip_diacritics(value: str) -> str:
    """Bỏ dấu tiếng Việt, đổi đ -> d."""
    decomposed = unicodedata.normalize("NFD", value)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return stripped.replace("đ", "d").replace("Đ", "D")


def search_key(value: str) -> str:
    """Khóa so khớp: không dấu, chữ thường, chỉ giữ chữ và số."""
    return re.sub(r"[^a-z0-9]", "", strip_diacritics(value).lower())


def collapse_spaces(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()
