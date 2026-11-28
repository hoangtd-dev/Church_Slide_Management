"""Báo cáo giao file (spec mục 11)."""

from pydantic import BaseModel, Field

from app.domain.models import Issue, SlideRole, SlideSpec
from app.domain.slides.composer import Composition, ResolvedService

RENDER_NOTE = (
    "Ảnh kiểm tra dùng font dự phòng (rộng hơn font thật), nên khi mở bằng PowerPoint "
    "với font CMG Sans Medium chữ sẽ gọn hơn."
)


class SongSummary(BaseModel):
    song_id: str
    title: str
    slides: int


class ShrunkSlide(BaseModel):
    number: int
    part: int
    size: int
    label: str
    exceptional: bool = False


class SourceNote(BaseModel):
    label: str
    url: str | None = None
    fetched_at: str | None = None
    manual: bool = False


class SlideCounts(BaseModel):
    total: int = 0
    cover: int = 0
    part1: int = 0
    part2: int = 0
    part3: int = 0
    songs: list[SongSummary] = Field(default_factory=list)


class Boundary(BaseModel):
    part: int
    first: int
    last: int


class Report(BaseModel):
    file_name: str
    counts: SlideCounts
    boundaries: list[Boundary] = Field(default_factory=list)
    shrunk: list[ShrunkSlide] = Field(default_factory=list)
    sources: list[SourceNote] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    spelling: dict[str, list[str]] = Field(default_factory=dict)
    issues: list[Issue] = Field(default_factory=list)
    checks: list[str] = Field(default_factory=list, description="Lỗi từ bước kiểm tra file")
    render_note: str = RENDER_NOTE
    next_step: str = ""


def count_slides(slides: list[SlideSpec]) -> SlideCounts:
    counts = SlideCounts(total=len(slides))
    songs: dict[str, SongSummary] = {}
    for slide in slides:
        if slide.part == 0:
            counts.cover += 1
        elif slide.part == 1:
            counts.part1 += 1
            song_key = slide.key.rsplit(".title", 1)[0].rsplit(".s", 1)[0]
            summary = songs.setdefault(
                song_key,
                SongSummary(
                    song_id=song_key.removeprefix("p1.").split("#")[0],
                    title=slide.group,
                    slides=0,
                ),
            )
            summary.slides += 1
        elif slide.part == 2:
            counts.part2 += 1
        else:
            counts.part3 += 1
    counts.songs = list(songs.values())
    return counts


def _shrunk_slides(composition: Composition) -> list[ShrunkSlide]:
    exceptional_below = composition.context.settings.sermon_exception_below
    result = []
    for slide in composition.slides:
        if not slide.shrunk:
            continue
        size = slide.paragraphs[0].size
        label = slide.group if slide.part == 1 else slide.paragraphs[0].text[:40]
        if slide.kind == SlideRole.SERMON_VERSE:
            label = f"{slide.group} (câu {slide.paragraphs[0].text.split(' ', 1)[0]})"
        result.append(
            ShrunkSlide(
                number=slide.number,
                part=slide.part,
                size=size,
                label=label,
                exceptional=size < exceptional_below,
            )
        )
    return result


def build_report(
    service: ResolvedService,
    composition: Composition,
    file_name: str,
    sources: list[SourceNote],
    checks: list[str] | None = None,
) -> Report:
    slides = composition.slides
    assumptions = list(composition.context.assumptions)
    for passage in [*service.reading_passages, *service.passages]:
        if typed := passage.config.source_input:
            assumptions.append(f"Địa chỉ “{typed}” được hiểu là {passage.label}.")
    for passage in service.passages:
        if len(passage.verses) > composition.context.settings.long_passage_threshold:
            assumptions.append(
                f"{passage.label}: {len(passage.verses)} slide (đã xác nhận đoạn dài)."
            )
    assumptions.append(f"Tên file: {file_name}.")
    if edited := [s.number for s in slides if s.edited]:
        assumptions.append("Slide chỉnh tay: " + ", ".join(map(str, edited)) + ".")

    boundaries = []
    for part in (1, 2, 3):
        numbers = [s.number for s in slides if s.part == part]
        if numbers:
            boundaries.append(Boundary(part=part, first=numbers[0], last=numbers[-1]))

    shrunk = _shrunk_slides(composition)
    if checks:
        next_step = "Xem lại các lỗi kiểm tra trước khi dùng file."
    elif shrunk:
        next_step = "Mở file bằng PowerPoint và xem lại các slide đã hạ cỡ chữ."
    else:
        next_step = "Mở file bằng PowerPoint và trình chiếu thử một lượt."

    return Report(
        file_name=file_name,
        counts=count_slides(slides),
        boundaries=boundaries,
        shrunk=shrunk,
        sources=sources,
        assumptions=assumptions,
        spelling={s.title: s.parsed.warnings for s in service.songs if s.parsed.warnings},
        issues=composition.context.issues,
        checks=checks or [],
        next_step=next_step,
    )
