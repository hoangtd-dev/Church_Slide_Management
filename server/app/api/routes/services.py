from typing import Annotated

from fastapi import APIRouter, File, UploadFile
from pydantic import BaseModel

from app.api.deps import Deps, read_upload
from app.domain.models import ServiceConfig
from app.services.generation import GeneratedDeck, Preview, RenderedGrids

router = APIRouter(prefix="/services", tags=["services"])


class ConfigBody(BaseModel):
    config: ServiceConfig


@router.post("/preview")
def preview(body: ConfigBody, container: Deps) -> Preview:
    return container.generation.preview(body.config)


@router.post("/generate")
def generate(body: ConfigBody, container: Deps) -> GeneratedDeck:
    return container.generation.generate(body.config)


@router.post("/render")
def render(container: Deps, file: Annotated[UploadFile, File()]) -> RenderedGrids:
    return container.generation.render(read_upload(file, container.max_upload_bytes))
