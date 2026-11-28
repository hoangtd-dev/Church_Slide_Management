"""Template duy nhất trên đĩa: file `template.pptx` và kết quả phân tích `template.json`.

Có thể chép đè `template.pptx` bằng tay: phiên bản là mã băm nội dung nên app nhận ra file
đã đổi và phân tích lại.
"""

from pathlib import Path

from pydantic import ValidationError

from app.domain.records import TemplateRecord, content_version
from app.errors import StorageError
from app.infra.files import atomic_write

TEMPLATE_FILE = "template.pptx"


class LocalTemplateRepository:
    def __init__(self, directory: Path):
        self._file = directory / TEMPLATE_FILE
        self._metadata = directory / "template.json"
        # (thời điểm sửa, kích thước) -> phiên bản, để không băm lại file ở mỗi yêu cầu.
        self._hashed: tuple[tuple[int, int], str] | None = None

    def version(self) -> str | None:
        """Phiên bản của file đang nằm trên đĩa; None nếu chưa có file."""
        if not self._file.exists():
            return None
        stat = self._file.stat()
        stamp = (stat.st_mtime_ns, stat.st_size)
        cached = self._hashed
        if cached is None or cached[0] != stamp:
            self._hashed = cached = (stamp, content_version(self.read_file()))
        return cached[1]

    def get(self) -> TemplateRecord | None:
        """Kết quả phân tích đã lưu. Thiếu hoặc hỏng thì trả None để phân tích lại."""
        try:
            return TemplateRecord.model_validate_json(self._metadata.read_bytes())
        except (FileNotFoundError, ValidationError):
            return None

    def read_file(self) -> bytes:
        try:
            return self._file.read_bytes()
        except OSError as error:
            raise StorageError(f"Không đọc được {TEMPLATE_FILE}. Hãy tải lại file mẫu.") from error

    def replace(self, record: TemplateRecord, data: bytes) -> None:
        atomic_write(self._file, data)
        self.update(record)

    def update(self, record: TemplateRecord) -> None:
        atomic_write(self._metadata, record.model_dump_json().encode("utf-8"))
