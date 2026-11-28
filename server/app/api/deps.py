from typing import Annotated

from fastapi import Depends, Request, UploadFile

from app.container import Container
from app.errors import AppError, UnauthorizedError

SESSION_COOKIE = "church_session"


def get_container(request: Request) -> Container:
    return request.app.state.container


Deps = Annotated[Container, Depends(get_container)]


def require_user(request: Request, container: Deps) -> None:
    if not container.auth.verify(request.cookies.get(SESSION_COOKIE, "")):
        raise UnauthorizedError("Bạn cần đăng nhập.")


def read_upload(upload: UploadFile, max_bytes: int) -> bytes:
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise AppError(f"File lớn hơn giới hạn {max_bytes // 1024 // 1024} MB.")
    return data
