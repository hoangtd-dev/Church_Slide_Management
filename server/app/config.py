from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.library import LibraryLimits

_SERVER_DIR = Path(__file__).resolve().parents[1]


def _comma_list(value: str) -> list[str]:
    """Tách theo dấu phẩy; bỏ khoảng trắng và dấu nháy dễ dính khi dán vào bảng cấu hình."""
    items = (item.strip().strip("'\"").strip() for item in value.split(","))
    return [item for item in items if item]


def _host_name(value: str) -> str:
    """Chỉ lấy tên máy, kể cả khi người dùng dán cả địa chỉ `https://…/`."""
    return urlsplit(value if "//" in value else f"//{value}").hostname or ""


def _origin(value: str) -> str:
    """Dạng trình duyệt gửi trong header Origin: `https://tên-miền`, không có đường dẫn."""
    parts = urlsplit(value if "//" in value else f"https://{value}")
    return f"{parts.scheme}://{parts.netloc}".lower()


class AppConfig(BaseSettings):
    """Cấu hình qua biến môi trường; trừ tài khoản đăng nhập, mọi giá trị đều có mặc định."""

    model_config = SettingsConfigDict(env_file=_SERVER_DIR / ".env", extra="ignore")

    # Tài khoản đăng nhập; để trống thì không ai vào được.
    app_username: str = ""
    app_password: SecretStr = SecretStr("")
    session_days: int = 30

    # Nơi lưu bài hát và template trên ổ đĩa.
    data_dir: Path = _SERVER_DIR / "data"
    # Vercel tự đặt một trong hai khi kết nối Blob store; khi đó dữ liệu nằm trong Blob.
    blob_store_id: str = ""
    blob_read_write_token: SecretStr = SecretStr("")
    # Ngưỡng của file bài hát; đạt 80% là bắt đầu cảnh báo.
    songs_max_count: int = 1000
    songs_max_mb: float = 2.0

    # Tên miền mà server nhận (header Host), cách nhau bằng dấu phẩy.
    allowed_hosts: str = "localhost,127.0.0.1"
    # Vercel tự đặt: tên miền của project, của nhánh và của bản deploy; luôn được nhận.
    vercel_project_production_url: str = ""
    vercel_branch_url: str = ""
    vercel_url: str = ""
    # Địa chỉ các trang web được gọi API, ví dụ https://slide.example.com.
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    # "none" khi trang web và server khác tên miền gốc (bắt buộc chạy https).
    cookie_samesite: Literal["lax", "none"] = "lax"

    bible_base_url: str = "https://vietchristian.com/kinhthanh"
    bible_min_interval: float = 0.7
    max_upload_mb: int = 100

    @field_validator("allowed_origins")
    @classmethod
    def _no_wildcard_origin(cls, value: str) -> str:
        # Cookie đăng nhập được gửi kèm nên phải liệt kê đích danh từng trang web.
        if "*" in value:
            raise ValueError("ALLOWED_ORIGINS không nhận dấu *; hãy ghi đúng địa chỉ trang web.")
        return value

    @property
    def uses_blob(self) -> bool:
        return bool(self.blob_store_id or self.blob_read_write_token.get_secret_value())

    @property
    def hosts(self) -> list[str]:
        values = [
            *_comma_list(self.allowed_hosts),
            self.vercel_project_production_url,
            self.vercel_branch_url,
            self.vercel_url,
        ]
        return [host for host in map(_host_name, values) if host]

    @property
    def origins(self) -> list[str]:
        return [_origin(value) for value in _comma_list(self.allowed_origins)]

    @property
    def song_limits(self) -> LibraryLimits:
        return LibraryLimits(
            max_songs=self.songs_max_count, max_bytes=int(self.songs_max_mb * 1024 * 1024)
        )
