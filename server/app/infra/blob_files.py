"""File trong Vercel Blob (store loại private), dùng khi server chạy không có ổ đĩa.

Blob được phát qua CDN nên ngay sau khi ghi đè vẫn có thể nhận bản cũ. Vì vậy mỗi lần đọc hỏi
API (luôn mới) mã `etag` hiện tại, và tải theo địa chỉ kèm etag đó. Bản đã tải được đệm trong
bộ nhớ cho tới khi etag đổi.

Không khóa được giữa nhiều instance: hai người cùng sửa một lúc thì lần ghi sau thắng.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from urllib.parse import quote

from vercel.blob import BlobError, BlobNotFoundError
from vercel.blob import sync as vercel_blob

from app.errors import StorageError

_ACCESS = "private"
_CACHE_SECONDS = 60  # mức thấp nhất Vercel cho phép


@contextmanager
def _storage_errors() -> Iterator[None]:
    try:
        yield
    except BlobError as error:
        raise StorageError(
            "Không truy cập được Vercel Blob. Kiểm tra Blob store loại private đã kết nối với "
            f"project server ({type(error).__name__}: {error})"
        ) from error


class BlobFileStore:
    def __init__(self, api: Any = vercel_blob):
        self._api = api
        # tên file -> (etag, nội dung)
        self._cache: dict[str, tuple[str, bytes]] = {}

    def stamp(self, name: str) -> str | None:
        head = self._head(name)
        return head.etag if head else None

    def size(self, name: str) -> int:
        head = self._head(name)
        return head.size if head else 0

    def read(self, name: str) -> bytes | None:
        head = self._head(name)
        if head is None:
            return None
        cached = self._cache.get(name)
        if cached and cached[0] == head.etag:
            return cached[1]
        fresh_url = f"{head.url}?v={quote(head.etag.strip(chr(34)), safe='')}"
        with _storage_errors():
            data = self._api.get_blob(fresh_url, access=_ACCESS).body
        self._cache[name] = (head.etag, data)
        return data

    def write(self, name: str, data: bytes) -> None:
        with _storage_errors():
            self._put(name, data, overwrite=True)

    def create(self, name: str, data: bytes) -> bool:
        with _storage_errors():
            try:
                self._put(name, data, overwrite=False)
            except BlobError:
                # Thư viện không có lỗi riêng cho "đã tồn tại": hỏi lại cho chắc.
                if self._head(name) is not None:
                    return False
                raise
        return True

    def _put(self, name: str, data: bytes, *, overwrite: bool) -> None:
        result = self._api.put_blob(
            name,
            data,
            access=_ACCESS,
            allow_overwrite=overwrite,
            cache_control_max_age=_CACHE_SECONDS,
        )
        self._cache[name] = (result.etag, data)

    def _head(self, name: str) -> Any | None:
        with _storage_errors():
            try:
                return self._api.head_blob(name)
            except BlobNotFoundError:
                return None
