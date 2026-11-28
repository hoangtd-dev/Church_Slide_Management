"""Phân giải cấu hình buổi: nạp lời bài hát và câu Kinh Thánh, ghi nhận vấn đề."""

from dataclasses import dataclass, field

from pydantic import BaseModel

from app.domain.bible.books import get_book
from app.domain.layout import LayoutSettings
from app.domain.lyrics.cleaner import parse_song
from app.domain.models import Issue, ParsedSong, PassageConfig, ServiceConfig, Severity
from app.domain.records import SongRecord
from app.domain.report import SourceNote
from app.domain.slides.composer import ResolvedService
from app.domain.slides.context import ResolvedPassage, ResolvedSong, VerseLine
from app.domain.slides.resolve import (
    parse_pasted_reading,
    requested_verses,
    resolve_passage,
)
from app.errors import AppError
from app.infra.ports import SongRepository
from app.services.bible import BibleService, Chapter

_EXPECTED_SONGS = (5, 6)


class VerseTable(BaseModel):
    """Bảng "địa chỉ → số câu → nguyên văn" để người dùng xác nhận."""

    part: int
    passage_id: str | None = None
    label: str
    verses: list[dict]


@dataclass
class Resolution:
    service: ResolvedService
    issues: list[Issue] = field(default_factory=list)
    sources: list[SourceNote] = field(default_factory=list)
    tables: list[VerseTable] = field(default_factory=list)


def lyrics_of(song: SongRecord) -> ParsedSong:
    """Bản sửa tay được ưu tiên; ngược lại luôn phân tích lại từ bản gốc."""
    if song.manual_sections is not None:
        return ParsedSong(sections=song.manual_sections)
    return parse_song(song.raw_lyrics)


class ServiceResolver:
    def __init__(self, songs: SongRepository, bible: BibleService):
        self._songs = songs
        self._bible = bible

    def resolve(self, config: ServiceConfig, settings: LayoutSettings) -> Resolution:
        result = Resolution(service=ResolvedService(config))
        songs = self._resolve_songs(config, result)
        reading, reading_passages = self._resolve_reading(config, result)
        passages = [p for c in config.part3 if (p := self._resolve_sermon(c, settings, result))]
        result.service = ResolvedService(config, songs, reading, passages, reading_passages)
        return result

    def _error(self, result: Resolution, code: str, message: str, part: int, ref=None):
        result.issues.append(
            Issue(code=code, message=message, severity=Severity.ERROR, part=part, ref=ref)
        )

    def _resolve_songs(self, config: ServiceConfig, result: Resolution) -> list[ResolvedSong]:
        records = self._songs.get_many([c.song_id for c in config.songs])
        songs = []
        for choice in config.songs:
            record = records.get(choice.song_id)
            if record is None:
                self._error(
                    result,
                    "song_not_found",
                    "Có bài hát đã bị xóa khỏi thư viện.",
                    1,
                    choice.song_id,
                )
                continue
            lyrics = lyrics_of(record)
            # Chỉ nhắc, không chặn. Chỉ nhắc khi lời sẽ lên slide; thiếu lời đã được báo riêng.
            if record.approved_at is None and lyrics.has_lyrics and not choice.skip_lyrics:
                result.issues.append(
                    Issue(
                        code="song_not_approved",
                        message=f"“{record.title}” chưa được duyệt lời. Hãy kiểm tra trước khi "
                        "trình chiếu.",
                        part=1,
                        ref=choice.song_id,
                    )
                )
            songs.append(ResolvedSong(choice, record.title, lyrics))

        if len(config.songs) not in _EXPECTED_SONGS:
            result.issues.append(
                Issue(
                    code="song_count",
                    part=1,
                    message=f"Đang chọn {len(config.songs)} bài (thường là 5–6 bài).",
                )
            )
        return songs

    def _resolve_reading(
        self, config: ServiceConfig, result: Resolution
    ) -> tuple[list[VerseLine], list[ResolvedPassage]]:
        """Các câu đối đáp theo đúng thứ tự người dùng xếp, kèm các đoạn (nếu tra Kinh Thánh)."""
        reading = config.part2
        if reading is None:
            result.issues.append(
                Issue(code="no_reading", part=2, message="Chưa có Phần 2 (Kinh Thánh đối đáp).")
            )
            return [], []

        if reading.mode == "paste":
            verses = parse_pasted_reading(reading)
            if not verses:
                self._error(result, "empty_reading", "Phần 2 chưa có câu nào.", 2)
                return [], []
            label = "Văn bản dán tay"
            result.sources.append(SourceNote(label=f"Phần 2: {label}", manual=True))
            result.tables.append(self._table(2, None, label, verses))
            return verses, []

        if not reading.passages:
            self._error(result, "empty_reading", "Phần 2 chưa chọn đoạn nào.", 2)
        passages = [p for c in reading.passages if (p := self._resolve_passage(c, 2, result))]
        return [verse for passage in passages for verse in passage.verses], passages

    def _resolve_sermon(
        self, passage: PassageConfig, settings: LayoutSettings, result: Resolution
    ) -> ResolvedPassage | None:
        resolved = self._resolve_passage(passage, 3, result)
        if resolved is None:
            return None
        count = len(resolved.verses)
        if count > settings.long_passage_threshold and not passage.confirmed_long:
            self._error(
                result,
                "long_passage",
                f"{resolved.label} sẽ tạo {count} slide. Hãy xác nhận hoặc chọn khoảng câu.",
                3,
                passage.id,
            )
        return resolved

    def _resolve_passage(
        self, passage: PassageConfig, part: int, result: Resolution
    ) -> ResolvedPassage | None:
        """Tra một đoạn, ghi nhận câu thiếu, nguồn và bảng nguyên văn."""
        label = f"{get_book(passage.book_idx).name} {passage.chapter}"
        chapter = self._load(result, passage.book_idx, passage.chapter, part, label, passage.id)
        if chapter is None:
            return None
        self._check_missing(
            result, requested_verses(passage, chapter.texts), chapter, part, label, passage.id
        )
        resolved = resolve_passage(passage, chapter.texts, part)
        if not resolved.verses:
            self._error(result, "empty_passage", f"{label}: chưa chọn câu nào.", part, passage.id)
            return None
        self._add_source(result, f"Phần {part}: {resolved.label}", chapter)
        result.tables.append(self._table(part, passage.id, resolved.label, resolved.verses))
        return resolved

    def _load(
        self, result: Resolution, book_idx: int, chapter: int, part: int, label: str, ref=None
    ) -> Chapter | None:
        try:
            return self._bible.chapter(book_idx, chapter)
        except AppError as error:
            self._error(result, "bible_unavailable", f"{label}: {error.message}", part, ref)
            return None

    def _check_missing(
        self,
        result: Resolution,
        wanted: list[int],
        chapter: Chapter,
        part: int,
        label: str,
        ref=None,
    ) -> None:
        missing = sorted(set(wanted) - set(chapter.texts))
        if missing:
            listed = ", ".join(map(str, missing[:10]))
            self._error(result, "missing_verses", f"{label}: không có câu {listed}.", part, ref)

    @staticmethod
    def _add_source(result: Resolution, label: str, chapter: Chapter) -> None:
        result.sources.append(
            SourceNote(
                label=label,
                url=chapter.url,
                fetched_at=chapter.fetched_at.date().isoformat(),
            )
        )

    @staticmethod
    def _table(part: int, passage_id: str | None, label: str, verses: list[VerseLine]):
        return VerseTable(
            part=part,
            passage_id=passage_id,
            label=label,
            verses=[{"number": v.number, "text": v.text} for v in verses],
        )
