"""Điểm khởi động FastAPI: `uvicorn app.main:create_app --factory`."""

import logging

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from vercel.headers import set_headers

from app.api.deps import require_user
from app.api.routes import auth, bible, services, songs, templates
from app.api.security import protect
from app.config import AppConfig
from app.container import Container, build_production_container
from app.errors import AppError

logger = logging.getLogger(__name__)


def _error(status: int, code: str, message: str, details=None) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"code": code, "message": message, "details": details}
    )


def create_app(container: Container | None = None, config: AppConfig | None = None) -> FastAPI:
    config = config or AppConfig()
    container = container or build_production_container(config)

    app = FastAPI(title="Church Slide API")
    app.state.container = container

    @app.middleware("http")
    async def share_request_headers(request: Request, call_next):
        # Trên Vercel, thư viện Blob lấy token ngắn hạn từ header của yêu cầu đang xử lý.
        set_headers(request.headers)
        return await call_next(request)

    # Đăng ký trước `protect` để nằm trong lớp CORS: nếu không, trình duyệt không đọc được lỗi
    # 500 từ trang web khác địa chỉ và báo nhầm là mất kết nối.
    @app.middleware("http")
    async def report_unexpected_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception:
            logger.exception("Lỗi không mong đợi")
            return _error(
                500, "internal_error", "Có lỗi ở máy chủ. Xem log của API để biết chi tiết."
            )

    protect(app, config)

    @app.exception_handler(AppError)
    def on_app_error(_: Request, error: AppError):
        return _error(error.status, error.code, error.message, error.details)

    @app.exception_handler(RequestValidationError)
    def on_validation_error(_: Request, error: RequestValidationError):
        details = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in error.errors()]
        return _error(422, "invalid_request", "Dữ liệu gửi lên không hợp lệ.", details)

    @app.get("/health")
    def health() -> dict[str, str]:
        # `storage` cho biết ngay server đã nhận cấu hình Blob hay chưa.
        return {"status": "ok", "storage": "blob" if config.uses_blob else "disk"}

    app.include_router(auth.router)
    for module in (templates, songs, bible, services):
        app.include_router(module.router, dependencies=[Depends(require_user)])
    return app
