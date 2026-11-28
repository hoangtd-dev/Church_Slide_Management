from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.domain.library import LibraryLimits

_SERVER_DIR = Path(__file__).resolve().parents[1]


def _comma_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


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
        return _comma_list(self.allowed_hosts)

    @property
    def origins(self) -> list[str]:
        """Dạng trình duyệt gửi trong header Origin: chữ thường, không có `/` ở cuối."""
        return [origin.rstrip("/").lower() for origin in _comma_list(self.allowed_origins)]

    @property
    def song_limits(self) -> LibraryLimits:
        return LibraryLimits(
            max_songs=self.songs_max_count, max_bytes=int(self.songs_max_mb * 1024 * 1024)
        )
