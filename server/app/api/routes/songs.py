from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import Deps
from app.domain.models import ParsedSong
from app.services.generation import SongPreview
from app.services.songs import SongInput, SongLibrary, SongView

router = APIRouter(prefix="/songs", tags=["songs"])


class ParseRequest(BaseModel):
    raw: str = Field(default="", max_length=50_000)
    parsed: ParsedSong | None = Field(default=None, description="Bản sửa tay (nếu khóa ghi đè)")


class ImportRequest(BaseModel):
    songs: list[SongInput] = Field(min_length=1, max_length=500)


@router.get("")
def library(container: Deps) -> SongLibrary:
    return container.songs.library()


@router.post("", status_code=201)
def create(body: SongInput, container: Deps) -> SongView:
    return container.songs.create([body])[0]


@router.post("/import", status_code=201)
def import_songs(body: ImportRequest, container: Deps) -> list[SongView]:
    return container.songs.create(body.songs)


@router.post("/parse")
def parse(body: ParseRequest, container: Deps) -> SongPreview:
    return container.generation.preview_song(body.raw, body.parsed)


@router.put("/{song_id}")
def update(song_id: str, body: SongInput, container: Deps) -> SongView:
    return container.songs.update(song_id, body)


@router.delete("/{song_id}", status_code=204)
def delete(song_id: str, container: Deps) -> None:
    container.songs.delete(song_id)
