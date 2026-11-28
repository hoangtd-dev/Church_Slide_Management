"""Khóa bí mật để ký phiên đăng nhập: sinh một lần, giữ cùng dữ liệu của app."""

import secrets

from app.infra.ports import FileStore

SECRET_FILE = "session.key"
_SIZE = 32


def load_or_create_secret(files: FileStore) -> bytes:
    current = files.read(SECRET_FILE)
    if current is not None and len(current) >= _SIZE:
        return current
    secret = secrets.token_bytes(_SIZE)
    if current is not None:
        files.write(SECRET_FILE, secret)  # file hỏng: thay mới
    elif not files.create(SECRET_FILE, secret):
        # Một instance khác vừa tạo khóa: dùng chung khóa đó.
        return load_or_create_secret(files)
    return secret
