from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest

from app.domain.library import CapacityLevel, LibraryLimits, storage_status
from app.domain.models import Section
from app.domain.records import SongRecord
from app.errors import StorageError
from app.infra.disk_files import DiskFileStore
from app.infra.json_songs import JsonSongRepository


def song(song_id: str, title: str = "Bài") -> SongRecord:
    return SongRecord(
        id=song_id, title=title, raw_lyrics="Lời có dấu", created_at=datetime.now(UTC)
    )


@pytest.fixture
def path(tmp_path):
    return tmp_path / "data" / "songs.json"


def on_disk(path) -> JsonSongRepository:
    return JsonSongRepository(DiskFileStore(path.parent))


def test_songs_survive_a_restart(path):
    repository = on_disk(path)
    assert repository.all() == [] and repository.size_bytes() == 0

    saved = song("a").model_copy(update={"manual_sections": [Section(lines=["Một"])]})
    repository.add([saved])

    assert on_disk(path).all() == [saved]
    assert "Lời có dấu" in path.read_text(encoding="utf-8")  # đọc được bằng mắt
    assert repository.size_bytes() == path.stat().st_size


def test_update_and_delete(path):
    repository = on_disk(path)
    repository.add([song("a"), song("b")])

    assert repository.update(song("a", "Mới"))
    assert repository.delete("b")

    assert [(s.id, s.title) for s in repository.all()] == [("a", "Mới")]
    assert not repository.update(song("x")) and not repository.delete("x")


def test_previous_version_is_kept_as_backup(path):
    repository = on_disk(path)
    repository.add([song("a")])
    before = path.read_bytes()

    repository.delete("a")

    assert path.with_name("songs.json.bak").read_bytes() == before
    assert [p.name for p in path.parent.iterdir() if p.suffix == ".tmp"] == []


@pytest.mark.parametrize("content", [b"{ hong", b'{"version": 99, "songs": []}'])
def test_unreadable_file_is_never_overwritten(path, content):
    path.parent.mkdir()
    path.write_bytes(content)
    repository = on_disk(path)

    with pytest.raises(StorageError):
        repository.add([song("a")])

    assert path.read_bytes() == content


def test_concurrent_writes_do_not_lose_songs(path):
    repository = on_disk(path)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda n: repository.add([song(str(n))]), range(40)))
    assert len(repository.all()) == 40


@pytest.mark.parametrize(
    ("songs", "size", "level"),
    [
        (50, 80_000, CapacityLevel.OK),
        (799, 10, CapacityLevel.OK),
        (800, 10, CapacityLevel.WARNING),
        (10, 1_600_000, CapacityLevel.WARNING),
        (1000, 10, CapacityLevel.EXCEEDED),
        (10, 2_000_000, CapacityLevel.EXCEEDED),
    ],
)
def test_capacity_warns_before_the_limit(songs, size, level):
    status = storage_status(songs, size, LibraryLimits(max_songs=1000, max_bytes=2_000_000))
    assert status.level == level
    assert bool(status.message) == (level != CapacityLevel.OK)
