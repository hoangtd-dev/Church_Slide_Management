"""Lỗi nghiệp vụ trả về cho người dùng (mã + thông điệp tiếng Việt)."""

from typing import Any


class AppError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str, *, details: Any = None):
        super().__init__(message)
        self.message = message
        self.details = details


class NotFoundError(AppError):
    status = 404
    code = "not_found"


class BlockedError(AppError):
    """Cấu hình còn vấn đề cần xử lý trước khi Generate."""

    status = 422
    code = "blocked"


class BibleUnavailableError(AppError):
    status = 502
    code = "bible_unavailable"


class UnauthorizedError(AppError):
    status = 401
    code = "unauthorized"


class TooManyAttemptsError(AppError):
    status = 429
    code = "too_many_attempts"


class AuthNotConfiguredError(AppError):
    status = 503
    code = "auth_not_configured"


class StorageError(AppError):
    """File dữ liệu trên đĩa bị hỏng hoặc mất."""

    status = 500
    code = "storage_error"


class RenderUnavailableError(AppError):
    status = 503
    code = "render_unavailable"


class BuildError(AppError):
    status = 500
    code = "build_failed"
