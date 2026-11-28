"""Lớp bảo vệ ngoài cùng, bổ sung cho đăng nhập.

- Chỉ nhận `Host` đã khai báo (chống DNS rebinding).
- Chặn yêu cầu do trang web lạ trong trình duyệt gửi tới: `Origin` phải nằm trong
  `ALLOWED_ORIGINS` (hoặc là chính địa chỉ của server).
- Trả header CORS cho các trang trong `ALLOWED_ORIGINS`.
"""

from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.config import AppConfig


def protect(app: FastAPI, config: AppConfig) -> None:
    allowed = set(config.origins)

    # Middleware thêm sau nằm ngoài: Host được xét trước, rồi CORS, rồi tới Origin.
    @app.middleware("http")
    async def reject_foreign_origins(request: Request, call_next):
        origin = request.headers.get("origin")
        if (
            origin is not None
            and origin not in allowed
            and urlsplit(origin).netloc != request.headers.get("host")
        ):
            return JSONResponse(
                status_code=403,
                content={"code": "forbidden", "message": "Nguồn yêu cầu không được phép."},
            )
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type"],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.hosts)
