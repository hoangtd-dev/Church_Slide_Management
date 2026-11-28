"""Sức chứa của thư viện bài hát khi lưu bằng một file JSON."""

from enum import StrEnum

from pydantic import BaseModel

WARNING_RATIO = 0.8


class CapacityLevel(StrEnum):
    OK = "ok"
    WARNING = "warning"  # sắp tới giới hạn
    EXCEEDED = "exceeded"  # đã vượt; vẫn lưu được nhưng app sẽ chậm dần


class LibraryLimits(BaseModel):
    max_songs: int
    max_bytes: int


class StorageStatus(BaseModel):
    songs: int
    size_bytes: int
    limits: LibraryLimits
    level: CapacityLevel
    message: str = ""


def storage_status(songs: int, size_bytes: int, limits: LibraryLimits) -> StorageStatus:
    """Mức được tính theo giới hạn nào đầy hơn: số bài hoặc dung lượng file."""
    used = max(songs / limits.max_songs, size_bytes / limits.max_bytes)
    usage = (
        f"{songs}/{limits.max_songs} bài, "
        f"{size_bytes / 1024:.0f}/{limits.max_bytes / 1024:.0f} KB"
    )
    if used >= 1:
        level = CapacityLevel.EXCEEDED
        message = (
            f"File bài hát đã vượt giới hạn ({usage}). App sẽ chậm dần: "
            "đã đến lúc chuyển sang cơ sở dữ liệu."
        )
    elif used >= WARNING_RATIO:
        level = CapacityLevel.WARNING
        message = f"File bài hát sắp đầy ({usage}). Hãy chuẩn bị chuyển sang cơ sở dữ liệu."
    else:
        level, message = CapacityLevel.OK, ""
    return StorageStatus(
        songs=songs, size_bytes=size_bytes, limits=limits, level=level, message=message
    )
