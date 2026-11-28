from pathlib import PurePosixPath
from typing import Annotated

from fastapi import APIRouter, File, Response, UploadFile
from pydantic import BaseModel

from app.api.deps import Deps, read_upload
from app.domain.models import SlideRole
from app.services.templates import TemplateDetail

router = APIRouter(prefix="/template", tags=["template"])


class RoleMapUpdate(BaseModel):
    role_map: dict[SlideRole, int]


@router.get("")
def current(container: Deps) -> TemplateDetail | None:
    return container.templates.detail()


@router.put("")
def replace(container: Deps, file: Annotated[UploadFile, File()]) -> TemplateDetail:
    """Tải file mẫu mới, thay cho template hiện tại."""
    name = PurePosixPath(file.filename or "template.pptx").stem
    return container.templates.upload(name, read_upload(file, container.max_upload_bytes))


@router.post("/analyze")
def reanalyze(container: Deps) -> TemplateDetail:
    """Đoán lại vai trò slide từ file đang dùng."""
    return container.templates.reanalyze()


@router.put("/role-map")
def update_role_map(body: RoleMapUpdate, container: Deps) -> TemplateDetail:
    return container.templates.reanalyze(body.role_map)


@router.get("/media/{name}")
def media(name: str, container: Deps) -> Response:
    """Ảnh nền của template, dùng cho xem trước slide."""
    content, content_type = container.templates.media(name)
    headers = {"Cache-Control": "private, max-age=3600"}
    return Response(content, media_type=content_type, headers=headers)
