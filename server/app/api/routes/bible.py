from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import Deps
from app.domain.bible.books import BOOKS
from app.domain.bible.references import ParsedReference, parse_references
from app.services.bible import Chapter

router = APIRouter(prefix="/bible", tags=["bible"])


class BookInfo(BaseModel):
    idx: int
    name: str
    chapters: int
    aliases: list[str]


class ReferenceText(BaseModel):
    text: str = Field(max_length=5_000)


@router.get("/books")
def books() -> list[BookInfo]:
    return [
        BookInfo(idx=b.idx, name=b.name, chapters=b.chapters, aliases=list(b.aliases))
        for b in BOOKS
    ]


@router.get("/chapter")
def chapter(book: int, chapter: int, container: Deps) -> Chapter:
    return container.bible.chapter(book, chapter)


@router.post("/parse-reference")
def parse_reference(body: ReferenceText) -> list[ParsedReference]:
    return parse_references(body.text)
