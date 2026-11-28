"""Template duy nhất: file `template.pptx` và kết quả phân tích `template.json`.

Có thể chép đè `template.pptx` bằng tay: phiên bản là mã băm nội dung nên app nhận ra file
đã đổi và phân tích lại.
"""

from pydantic import ValidationError

from app.domain.records import TemplateRecord, content_version
from app.errors import StorageError
from app.infra.ports import FileStore

TEMPLATE_FILE = "template/template.pptx"
_METADATA_FILE = "template/template.json"


class FileTemplateRepository:
    def __init__(self, files: FileStore):
        self._files = files
        # (dấu hiệu của file, phiên bản), để không tải và băm lại file ở mỗi yêu cầu.
        self._hashed: tuple[str, str] | None = None

    def version(self) -> str | None:
        """Phiên bản của file mẫu đang có; None nếu chưa có file."""
        stamp = self._files.stamp(TEMPLATE_FILE)
        if stamp is None:
            return None
        cached = self._hashed
        if cached is None or cached[0] != stamp:
            self._hashed = cached = (stamp, content_version(self.read_file()))
        return cached[1]

    def get(self) -> TemplateRecord | None:
        """Kết quả phân tích đã lưu. Thiếu hoặc hỏng thì trả None để phân tích lại."""
        data = self._files.read(_METADATA_FILE)
        if data is None:
            return None
        try:
            return TemplateRecord.model_validate_json(data)
        except ValidationError:
            return None

    def read_file(self) -> bytes:
        data = self._files.read(TEMPLATE_FILE)
        if data is None:
            raise StorageError("Không đọc được template.pptx. Hãy tải lại file mẫu.")
        return data

    def replace(self, record: TemplateRecord, data: bytes) -> None:
        self._files.write(TEMPLATE_FILE, data)
        self.update(record)

    def update(self, record: TemplateRecord) -> None:
        self._files.write(_METADATA_FILE, record.model_dump_json().encode("utf-8"))
