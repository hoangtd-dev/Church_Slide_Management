"""Dữ liệu được lưu lại (chỉ template và bài hát).

Chỉ lưu thứ người dùng nhập; những gì suy ra được (lời đã làm sạch) thì tính khi đọc.
"""

import hashlib
from datetime import datetime

from pydantic import BaseModel

from app.domain.models import Section, TemplateAnalysis


def content_version(data: bytes) -> str:
    """Phiên bản của file mẫu: đổi khi nội dung đổi."""
    return hashlib.sha256(data).hexdigest()[:32]


class TemplateRecord(BaseModel):
    """Template duy nhất của ứng dụng."""

    name: str
    version: str
    analysis: TemplateAnalysis


class SongRecord(BaseModel):
    id: str
    title: str
    author: str | None = None
    raw_lyrics: str = ""
    # Có giá trị = người dùng sửa tay và khóa ghi đè; None = phân tích từ raw_lyrics.
    manual_sections: list[Section] | None = None
    created_at: datetime
    # Thời điểm người dùng duyệt đúng phần lời đang lưu; None = chờ duyệt.
    approved_at: datetime | None = None
