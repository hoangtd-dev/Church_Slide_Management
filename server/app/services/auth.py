"""Đăng nhập bằng một tài khoản khai báo qua biến môi trường (hoặc `server/.env`).

Phiên đăng nhập là token tự chứa hạn dùng, ký HMAC bằng khóa bí mật của máy chủ; không lưu
danh sách phiên. Đổi tên đăng nhập hoặc mật khẩu làm mọi phiên cũ hết hiệu lực.
"""

import hashlib
import hmac
import threading
import time
from collections.abc import Callable

from app.errors import AuthNotConfiguredError, TooManyAttemptsError, UnauthorizedError

MAX_FAILURES = 5
LOCK_SECONDS = 60


def _same(left: str, right: str) -> bool:
    """So sánh thời gian không đổi; mã hóa trước để nhận cả chữ có dấu."""
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


class AuthService:
    def __init__(
        self,
        username: str,
        password: str,
        load_secret: Callable[[], bytes],
        session_seconds: int,
        clock: Callable[[], float] = time.time,
    ):
        self._username = username
        self._password = password
        # Chỉ đọc khóa khi cần (kho trên mạng chỉ truy cập được trong lúc xử lý yêu cầu).
        self._load_secret = load_secret
        self._secret: bytes | None = None
        self.session_seconds = session_seconds
        self._clock = clock
        self._lock = threading.Lock()
        self._failures: list[float] = []

    @property
    def username(self) -> str:
        return self._username

    @property
    def configured(self) -> bool:
        return bool(self._username and self._password)

    def login(self, username: str, password: str) -> str:
        """Trả về token phiên nếu đúng tài khoản. Sai nhiều lần liên tiếp thì khóa tạm."""
        if not self.configured:
            raise AuthNotConfiguredError(
                "Chưa cấu hình đăng nhập. Đặt APP_USERNAME và APP_PASSWORD cho server "
                "rồi khởi động lại."
            )
        with self._lock:
            now = self._clock()
            self._failures = [t for t in self._failures if t > now - LOCK_SECONDS]
            if len(self._failures) >= MAX_FAILURES:
                raise TooManyAttemptsError(
                    f"Nhập sai quá nhiều lần. Hãy thử lại sau {LOCK_SECONDS} giây."
                )
            # So cả hai trước khi kết luận để thời gian phản hồi không lộ phần nào sai.
            matches = [_same(username, self._username), _same(password, self._password)]
            if not all(matches):
                self._failures.append(now)
                raise UnauthorizedError("Sai tên đăng nhập hoặc mật khẩu.")
            self._failures.clear()
        expires = str(int(now) + self.session_seconds)
        return f"{expires}.{self._sign(expires)}"

    def verify(self, token: str) -> bool:
        expires, _, signature = token.partition(".")
        if not (self.configured and expires.isascii() and expires.isdigit()):
            return False
        return _same(signature, self._sign(expires)) and int(expires) > self._clock()

    def _sign(self, expires: str) -> str:
        message = "\0".join((expires, self._username, self._password)).encode("utf-8")
        if self._secret is None:
            self._secret = self._load_secret()
        return hmac.new(self._secret, message, hashlib.sha256).hexdigest()
