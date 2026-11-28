"""Template duy nhất: tải lên (thay bản cũ), phân tích và đọc."""

import mimetypes
from urllib.parse import quote

from pydantic import BaseModel

from app.domain.models import SlideRole
from app.domain.records import TemplateRecord, content_version
from app.errors import AppError, NotFoundError
from app.infra.ports import TemplateRepository
from app.pptx.analyzer import analyze_template, background_images
from app.pptx.package import PackageError

# Tên hiển thị khi file được chép thẳng vào thư mục dữ liệu.
_DROPPED_FILE_NAME = "template.pptx"


class TemplateDetail(BaseModel):
    template: TemplateRecord
    media: dict[str, str]
    missing_roles: list[SlideRole]


class TemplateService:
    def __init__(self, repository: TemplateRepository):
        self._repository = repository
        self._cached: tuple[str, bytes] | None = None

    def find(self) -> TemplateRecord | None:
        """Template hiện tại. File mới hoặc vừa bị thay bằng tay thì được phân tích ngay."""
        version = self._repository.version()
        if version is None:
            return None
        record = self._repository.get()
        if record is None or record.version != version:
            record = self._analyzed(_DROPPED_FILE_NAME, version, self._repository.read_file(), None)
            self._repository.update(record)
        return record

    def get(self) -> TemplateRecord:
        record = self.find()
        if record is None:
            raise NotFoundError("Chưa có template. Hãy tải file mẫu ở trang Template.")
        return record

    def upload(self, name: str, data: bytes) -> TemplateDetail:
        """Thay template hiện tại. File không phân tích được thì bản cũ giữ nguyên."""
        record = self._analyzed(name, content_version(data), data, None)
        self._repository.replace(record, data)
        return self._detail(record)

    def reanalyze(self, role_map: dict[SlideRole, int] | None = None) -> TemplateDetail:
        current = self.get()
        record = self._analyzed(current.name, current.version, self.load(current), role_map)
        self._repository.update(record)
        return self._detail(record)

    def detail(self) -> TemplateDetail | None:
        record = self.find()
        return self._detail(record) if record else None

    def media_urls(self, record: TemplateRecord) -> dict[str, str]:
        """Đường dẫn API của ảnh nền; `v` đổi theo template nên trình duyệt đệm được an toàn."""
        names = {r.bg_image for r in record.analysis.roles.values() if r.bg_image}
        return {
            name: f"/template/media/{quote(name)}?v={record.version}"
            for name in sorted(names)
        }

    def media(self, name: str) -> tuple[bytes, str]:
        record = self.get()
        content = background_images(self.load(record), record.analysis).get(name)
        if content is None:
            raise NotFoundError("Template không có ảnh này.")
        return content, mimetypes.guess_type(name)[0] or "application/octet-stream"

    def load(self, record: TemplateRecord) -> bytes:
        """Nội dung file template (đệm trong bộ nhớ; mỗi phiên bản không bao giờ bị ghi đè)."""
        cached = self._cached
        if cached is None or cached[0] != record.version:
            self._cached = cached = (record.version, self._repository.read_file())
        return cached[1]

    def _detail(self, record: TemplateRecord) -> TemplateDetail:
        return TemplateDetail(
            template=record,
            media=self.media_urls(record),
            missing_roles=record.analysis.missing_roles,
        )

    @staticmethod
    def _analyzed(
        name: str, version: str, data: bytes, role_map: dict[SlideRole, int] | None
    ) -> TemplateRecord:
        try:
            analysis = analyze_template(data, role_map)
        except (PackageError, KeyError, ValueError) as error:
            raise AppError(f"Không phân tích được template: {error}") from error
        return TemplateRecord(name=name, version=version, analysis=analysis)
