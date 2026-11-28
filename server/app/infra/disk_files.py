"""File trên ổ đĩa. Ghi an toàn: mất điện hay lỗi giữa chừng không làm hỏng bản đang có."""

import os
import tempfile
from pathlib import Path

from app.errors import StorageError


def _atomic_write(path: Path, data: bytes) -> None:
    """Ghi ra file tạm cùng thư mục rồi đổi tên đè lên file đích (thao tác nguyên tử).

    File tạo ra chỉ chủ sở hữu đọc được.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


class DiskFileStore:
    def __init__(self, root: Path, write_help: str = ""):
        self._root = root
        # Gợi ý thêm vào thông báo khi không ghi được.
        self._write_help = write_help

    def stamp(self, name: str) -> str | None:
        try:
            stat = (self._root / name).stat()
        except FileNotFoundError:
            return None
        return f"{stat.st_mtime_ns}-{stat.st_size}"

    def size(self, name: str) -> int:
        path = self._root / name
        return path.stat().st_size if path.exists() else 0

    def read(self, name: str) -> bytes | None:
        try:
            return (self._root / name).read_bytes()
        except FileNotFoundError:
            return None
        except OSError as error:
            raise StorageError(f"Không đọc được {name}.") from error

    def write(self, name: str, data: bytes) -> None:
        try:
            _atomic_write(self._root / name, data)
        except OSError as error:
            message = f"Không ghi được {name} vào ổ đĩa. {self._write_help}".strip()
            raise StorageError(message) from error

    def create(self, name: str, data: bytes) -> bool:
        # Đủ an toàn vì chỉ một tiến trình server dùng thư mục dữ liệu.
        if (self._root / name).exists():
            return False
        self.write(name, data)
        return True
