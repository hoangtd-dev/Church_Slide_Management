"""Khóa bí mật để ký phiên đăng nhập: sinh một lần, giữ trong thư mục dữ liệu."""

import secrets
from pathlib import Path

from app.infra.files import atomic_write

_SIZE = 32


def load_or_create_secret(path: Path) -> bytes:
    if path.exists() and len(secret := path.read_bytes()) >= _SIZE:
        return secret
    secret = secrets.token_bytes(_SIZE)
    atomic_write(path, secret)  # file chỉ chủ sở hữu đọc được
    return secret
