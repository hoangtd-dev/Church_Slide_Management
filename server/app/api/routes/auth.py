from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from app.api.deps import SESSION_COOKIE, Deps, require_user

router = APIRouter(prefix="/auth", tags=["auth"])


class Credentials(BaseModel):
    username: str = Field(max_length=200)
    password: str = Field(max_length=200)


class User(BaseModel):
    username: str


def _cookie_options(request: Request, samesite: str) -> dict:
    # HttpOnly: mã JavaScript không đọc được token. Secure khi yêu cầu đi qua https (lớp phía
    # trước server báo qua X-Forwarded-Proto); SameSite=None thì trình duyệt bắt buộc Secure.
    https = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
    secure = https or samesite == "none"
    return {"httponly": True, "samesite": samesite, "secure": secure, "path": "/"}


@router.post("/login")
def login(body: Credentials, container: Deps, request: Request, response: Response) -> User:
    token = container.auth.login(body.username, body.password)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=container.auth.session_seconds,
        **_cookie_options(request, container.cookie_samesite),
    )
    return User(username=container.auth.username)


@router.post("/logout", status_code=204)
def logout(container: Deps, request: Request, response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, **_cookie_options(request, container.cookie_samesite))


@router.get("/me", dependencies=[Depends(require_user)])
def me(container: Deps) -> User:
    return User(username=container.auth.username)
