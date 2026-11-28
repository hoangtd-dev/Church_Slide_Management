from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from vercel.blob import BlobError, BlobNotFoundError
from vercel.headers import get_headers

from app.config import AppConfig
from app.container import assemble, build_production_container
from app.domain.records import SongRecord
from app.errors import StorageError
from app.infra.blob_files import BlobFileStore
from app.infra.file_templates import FileTemplateRepository
from app.infra.json_songs import JsonSongRepository
from app.infra.secret import load_or_create_secret
from app.main import create_app
from tests import fakes


class FakeBlob:
    """Giống Vercel Blob ở điểm quan trọng: CDN giữ nội dung theo địa chỉ, kể cả sau ghi đè."""

    def __init__(self):
        self.files: dict[str, tuple[str, bytes]] = {}
        self.cdn: dict[str, bytes] = {}
        self.downloads = 0
        self.writes = 0
        self.failing = False

    def _url(self, name: str) -> str:
        return f"https://store.private.blob.vercel-storage.com/{name}"

    def put_blob(self, name, body, *, access, allow_overwrite, cache_control_max_age):
        assert access == "private" and cache_control_max_age >= 60
        self._check()
        if name in self.files and not allow_overwrite:
            raise BlobError("This blob already exists")
        self.writes += 1
        etag = f'"v{self.writes}"'
        self.files[name] = (etag, bytes(body))
        return SimpleNamespace(etag=etag)

    def head_blob(self, name):
        self._check()
        if name not in self.files:
            raise BlobNotFoundError("not found")
        etag, data = self.files[name]
        return SimpleNamespace(etag=etag, size=len(data), url=self._url(name))

    def get_blob(self, url, *, access):
        assert access == "private"
        self._check()
        if url not in self.cdn:
            name = url.split(".com/", 1)[1].split("?", 1)[0]
            self.cdn[url] = self.files[name][1]
        self.downloads += 1
        return SimpleNamespace(body=self.cdn[url])

    def _check(self):
        if self.failing:
            raise BlobError("store unavailable")


def test_missing_file():
    store = BlobFileStore(FakeBlob())
    assert store.read("a") is None and store.stamp("a") is None and store.size("a") == 0


def test_another_instance_sees_the_latest_content_despite_the_cdn():
    api = FakeBlob()
    writer, reader = BlobFileStore(api), BlobFileStore(api)
    writer.write("songs.json", b"one")
    assert reader.read("songs.json") == b"one"

    writer.write("songs.json", b"two")

    assert reader.read("songs.json") == b"two"
    assert reader.size("songs.json") == 3


def test_unchanged_content_is_downloaded_once():
    api = FakeBlob()
    BlobFileStore(api).write("a", b"data")
    reader = BlobFileStore(api)

    assert reader.read("a") == reader.read("a") == b"data"
    assert api.downloads == 1


def test_create_never_replaces_an_existing_file():
    api = FakeBlob()
    store = BlobFileStore(api)

    assert store.create("key", b"first")
    assert not store.create("key", b"second")
    assert BlobFileStore(api).read("key") == b"first"


def test_instances_share_one_session_secret():
    api = FakeBlob()
    first = load_or_create_secret(BlobFileStore(api))
    assert load_or_create_secret(BlobFileStore(api)) == first


def test_blob_failures_are_reported():
    api = FakeBlob()
    api.failing = True
    actions = (
        lambda store: store.read("a"),
        lambda store: store.write("a", b""),
        lambda store: store.create("a", b""),
    )
    for action in actions:
        with pytest.raises(StorageError, match="Vercel Blob"):
            action(BlobFileStore(api))


def test_songs_and_template_work_on_blob(template):
    api = FakeBlob()
    songs = JsonSongRepository(BlobFileStore(api))
    song = SongRecord(id="a", title="Bài", created_at=datetime.now(UTC))
    songs.add([song])
    songs.add([song.model_copy(update={"id": "b"})])

    assert [s.id for s in JsonSongRepository(BlobFileStore(api)).all()] == ["a", "b"]
    assert "songs.json.bak" in api.files

    account = {"username": "u", "password": "p"}
    config = AppConfig(_env_file=None, app_username="u", app_password="p")
    files = BlobFileStore(api)
    container = assemble(
        config,
        templates=FileTemplateRepository(files),
        songs=songs,
        source=fakes.FakeSource({}),
        renderer=fakes.FakeRenderer(),
        load_secret=lambda: load_or_create_secret(files),
    )
    client = TestClient(create_app(container, config), base_url="http://localhost")
    assert client.post("/auth/login", json=account).status_code == 200
    upload = client.put("/template", files={"file": ("Mẫu.pptx", template)})
    assert upload.status_code == 200, upload.text
    assert client.get("/template").json()["template"]["name"] == "Mẫu"


@pytest.mark.parametrize(
    ("settings", "uses_blob"),
    [({}, False), ({"blob_store_id": "store_x"}, True), ({"blob_read_write_token": "t"}, True)],
)
def test_blob_is_used_when_vercel_provides_it(tmp_path, settings, uses_blob):
    config = AppConfig(_env_file=None, data_dir=tmp_path, **settings)
    assert config.uses_blob == uses_blob


def test_starting_up_touches_no_storage(tmp_path):
    # Trên Vercel, lúc nạp module chưa có token của yêu cầu và ổ đĩa chỉ đọc.
    config = AppConfig(_env_file=None, data_dir=tmp_path / "data")
    create_app(build_production_container(config), config)
    assert not (tmp_path / "data").exists()


def test_health_tells_which_storage_is_used(tmp_path):
    for settings, storage in (({}, "disk"), ({"blob_store_id": "store_x"}, "blob")):
        config = AppConfig(_env_file=None, data_dir=tmp_path, **settings)
        app = create_app(build_production_container(config), config)
        response = TestClient(app, base_url="http://localhost").get("/health")
        assert response.json() == {"status": "ok", "storage": storage}


def test_unwritable_disk_names_related_variables_but_no_values(tmp_path, monkeypatch):
    monkeypatch.delenv("BLOB_STORE_ID", raising=False)
    monkeypatch.delenv("BLOB_READ_WRITE_TOKEN", raising=False)
    monkeypatch.setenv("MYBLOB_STORE_ID", "gia-tri-bi-mat")
    read_only = tmp_path / "read-only"
    read_only.mkdir(mode=0o500)  # giống ổ đĩa của Vercel: đọc được, không ghi được
    config = AppConfig(
        _env_file=None, data_dir=read_only / "data", app_username="u", app_password="p"
    )
    app = create_app(build_production_container(config), config)

    client = TestClient(app, base_url="http://localhost")
    response = client.post("/auth/login", json={"username": "u", "password": "p"})

    message = response.json()["message"]
    assert response.status_code == 500 and "MYBLOB_STORE_ID" in message
    assert "gia-tri-bi-mat" not in message


def test_request_headers_reach_the_blob_library(tmp_path):
    config = AppConfig(_env_file=None, data_dir=tmp_path)
    app = create_app(build_production_container(config), config)

    @app.get("/seen-token")
    def seen_token():  # chạy trong thread riêng như các router thật
        return {"token": (get_headers() or {}).get("x-vercel-oidc-token")}

    client = TestClient(app, base_url="http://localhost")
    response = client.get("/seen-token", headers={"x-vercel-oidc-token": "abc"})
    assert response.json() == {"token": "abc"}
