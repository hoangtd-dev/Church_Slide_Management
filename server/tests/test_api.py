import base64

import pytest
from fastapi.testclient import TestClient

from app.config import AppConfig
from app.container import assemble
from app.infra.disk_files import DiskFileStore
from app.infra.file_templates import FileTemplateRepository
from app.infra.json_songs import JsonSongRepository
from app.main import create_app
from app.pptx.validator import validate_package
from tests import fakes

ACCOUNT = {"username": "quản trị", "password": "mật khẩu #1"}
ACCOUNT_CONFIG = {"app_username": ACCOUNT["username"], "app_password": ACCOUNT["password"]}
CHAPTERS = {
    (18, 1): {n: f"Thi {n}" for n in range(1, 7)},
    (42, 3): {n: f"Câu {n}" for n in range(1, 21)},
}


@pytest.fixture
def world(tmp_path):
    config = AppConfig(
        _env_file=None, data_dir=tmp_path, songs_max_count=5, **ACCOUNT_CONFIG
    )
    world = {"source": fakes.FakeSource(CHAPTERS), "renderer": fakes.FakeRenderer()}
    container = assemble(
        config,
        templates=FileTemplateRepository(DiskFileStore(tmp_path)),
        songs=JsonSongRepository(DiskFileStore(tmp_path)),
        load_secret=lambda: b"k" * 32,
        **world,
    )
    world["data"] = tmp_path
    world["app"] = create_app(container, config)
    world["client"] = TestClient(world["app"], base_url="http://localhost")
    assert world["client"].post("/auth/login", json=ACCOUNT).status_code == 200
    return world


@pytest.fixture
def client(world):
    return world["client"]


@pytest.fixture
def song_ids(client):
    """Hai bài trong thư viện: một bài có lời, một bài thiếu lời."""
    values = [
        {"title": "Có lời", "raw_lyrics": "1. Câu một\nCâu hai", "approve": True},
        {"title": "Thiếu lời"},
    ]
    response = client.post("/songs/import", json={"songs": values})
    assert response.status_code == 201, response.text
    return [song["id"] for song in response.json()]


def upload_template(client, template, name="Mẫu"):
    response = client.put("/template", files={"file": (f"{name}.pptx", template)})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.fixture
def uploaded(client, template):
    body = upload_template(client, template)
    assert body["missing_roles"] == []
    return body


def service_config(song_id, **extra):
    return {
        "config": {
            "service_date": "2026-11-29",
            "songs": [{"song_id": song_id}],
            "part2": {"mode": "paste", "pasted": "Dòng đáp"},
            "part3": [
                {"id": "a", "book_idx": 42, "chapter": 3, "v_from": 16, "v_to": 17},
            ],
            **extra,
        }
    }


def test_preview_then_generate_returns_file_without_storing_it(
    world, client, uploaded, song_ids
):
    config = service_config(song_ids[0])
    preview = client.post("/services/preview", json=config).json()
    assert preview["file_name"] == "Thờ Phượng_29.11.2026.pptx"
    assert preview["counts"] | {"songs": []} == {
        "total": 8,
        "cover": 1,
        "part1": 2,
        "part2": 2,
        "part3": 3,
        "songs": [],
    }
    stored = sorted(world["data"].rglob("*"))

    response = client.post("/services/generate", json=config)

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["file_name"] == "Thờ Phượng_29.11.2026.pptx"
    assert body["report"]["checks"] == []
    assert validate_package(base64.b64decode(body["content_base64"])) == []
    assert sorted(world["data"].rglob("*")) == stored


@pytest.mark.parametrize("available", [True, False])
def test_generated_deck_says_whether_it_can_be_rendered(
    world, client, uploaded, song_ids, available
):
    world["renderer"].is_available = available
    body = client.post("/services/generate", json=service_config(song_ids[0])).json()
    assert body["can_render"] is available


def test_render_returns_images_of_the_uploaded_deck(world, client, template):
    response = client.post("/services/render", files={"file": ("a.pptx", template)})
    assert response.json() == {"images_base64": [base64.b64encode(b"png").decode()]}

    assert client.post("/services/render", files={"file": ("a.pptx", b"no")}).status_code == 400

    world["renderer"].is_available = False
    unavailable = client.post("/services/render", files={"file": ("a.pptx", template)})
    assert unavailable.status_code == 503


def test_uploading_replaces_the_only_template(world, client, template):
    assert client.get("/template").json() is None
    upload_template(client, template, "Cũ")

    upload_template(client, template, "Mới")

    assert client.get("/template").json()["template"]["name"] == "Mới"
    files = [p.name for p in (world["data"] / "template").glob("*.pptx")]
    assert files == ["template.pptx"]


def test_a_file_copied_into_the_data_folder_is_picked_up(world, client, template, uploaded):
    path = world["data"] / "template" / "template.pptx"
    path.parent.mkdir(exist_ok=True)
    # Cùng bộ slide nhưng khác byte, như khi người dùng chép đè một file mới.
    path.write_bytes(template + b"\0")

    replaced = client.get("/template").json()

    assert replaced["template"]["version"] != uploaded["template"]["version"]
    assert replaced["template"]["name"] == "template.pptx"
    assert replaced["missing_roles"] == []


def test_dropped_file_works_without_any_upload(world, client, template):
    path = world["data"] / "template" / "template.pptx"
    path.parent.mkdir()
    path.write_bytes(template)

    assert client.get("/template").json()["missing_roles"] == []

    path.write_bytes(b"not a pptx")
    broken = client.get("/template")
    assert broken.status_code == 400 and "template" in broken.json()["message"]
    upload_template(client, template)  # tải file tốt lên là khắc phục được


def test_failed_upload_keeps_the_current_template(client, uploaded):
    response = client.put("/template", files={"file": ("a.pptx", b"nope")})
    assert response.status_code == 400
    assert client.get("/template").json()["template"] == uploaded["template"]


def test_role_map_can_be_changed(client, uploaded):
    role_map = uploaded["template"]["analysis"]["role_map"]
    response = client.put("/template/role-map", json={"role_map": role_map})
    assert response.json()["template"]["analysis"]["role_map"] == role_map
    assert client.post("/template/analyze").status_code == 200


def test_preview_needs_a_template(client):
    response = client.post("/services/preview", json=service_config("x"))
    assert response.status_code == 404
    assert "template" in response.json()["message"]


@pytest.mark.parametrize(
    ("extra", "code"),
    [
        ({"songs": "missing"}, "missing_lyrics"),
        ({"part3": [{"id": "a", "book_idx": 42, "chapter": 3}]}, "long_passage"),
        ({"part3": [{"id": "a", "book_idx": 0, "chapter": 1}]}, "bible_unavailable"),
        (
            {"part3": [{"id": "a", "book_idx": 42, "chapter": 3, "v_from": 19, "v_to": 25}]},
            "missing_verses",
        ),
    ],
)
def test_generate_is_blocked(client, uploaded, song_ids, extra, code):
    if extra.get("songs") == "missing":
        extra = {"songs": [{"song_id": song_ids[1]}]}
    response = client.post("/services/generate", json=service_config(song_ids[0], **extra))
    assert response.status_code == 422
    assert code in {issue["code"] for issue in response.json()["details"]}


def test_blockers_can_be_acknowledged(client, uploaded, song_ids):
    config = service_config(
        song_ids[0],
        songs=[{"song_id": song_ids[1], "skip_lyrics": True}],
        part3=[{"id": "a", "book_idx": 42, "chapter": 3, "confirmed_long": True}],
    )
    assert client.post("/services/generate", json=config).status_code == 200


def test_bible_chapter_comes_from_the_source(client):
    body = client.get("/bible/chapter?book=42&chapter=3").json()
    assert body["verses"][0] == {"verse": 1, "text": "Câu 1"}
    assert body["url"] == "https://example.test/42/3"

    failed = client.get("/bible/chapter?book=0&chapter=1")
    assert failed.status_code == 502 and failed.json()["code"] == "bible_unavailable"


def test_song_parse_preview(client, uploaded):
    body = client.post("/songs/parse", json={"raw": "[G]Ha- [D]lê-lu-gia!"}).json()
    assert body["parsed"]["sections"][0]["lines"] == ["Ha-lê-lu-gia!"]
    assert body["slides"][0]["paragraphs"][0]["text"] == "Ha-lê-lu-gia!"
    assert body["render"]["media"]


def test_report_records_how_typed_addresses_were_read(client, uploaded, song_ids):
    config = service_config(
        song_ids[0],
        part3=[
            {
                "id": "a",
                "book_idx": 42,
                "chapter": 3,
                "v_from": 16,
                "v_to": 16,
                "source_input": "Giang 3:16",
            }
        ],
    )
    report = client.post("/services/generate", json=config).json()["report"]
    assert "Địa chỉ “Giang 3:16” được hiểu là Giăng 3:16." in report["assumptions"]


def test_preview_images_are_served(client, uploaded):
    url = next(iter(uploaded["media"].values()))
    assert url.startswith("/template/media/")
    image = client.get(url)
    assert image.status_code == 200 and image.headers["content-type"].startswith("image/")
    assert client.get("/template/media/..%2Ftemplate.json").status_code == 404


def test_song_library_crud(client):
    created = client.post("/songs", json={"title": "  Bài B  ", "raw_lyrics": "[G]Lời"}).json()
    client.post("/songs", json={"title": "Bài a"})
    assert created["title"] == "Bài B" and created["parsed"]["sections"][0]["lines"] == ["Lời"]

    manual = {"title": "Bài B", "manual_sections": [{"type": "DK", "lines": ["Sửa tay"]}]}
    updated = client.put(f"/songs/{created['id']}", json=manual).json()
    assert updated["manual_override"] and updated["created_at"] == created["created_at"]

    library = client.get("/songs").json()
    assert [s["title"] for s in library["songs"]] == ["Bài a", "Bài B"]
    assert library["songs"][1]["parsed"]["sections"][0]["lines"] == ["Sửa tay"]

    assert client.delete(f"/songs/{created['id']}").status_code == 204
    assert client.delete(f"/songs/{created['id']}").status_code == 404
    assert client.put(f"/songs/{created['id']}", json=manual).status_code == 404
    assert client.post("/songs", json={"title": "   "}).status_code == 422


def test_library_warns_when_nearly_full_but_still_saves(client):
    def level_after_adding(count):
        songs = [{"title": f"Bài {n}"} for n in range(count)]
        assert client.post("/songs/import", json={"songs": songs}).status_code == 201
        return client.get("/songs").json()["storage"]["level"]

    assert [level_after_adding(n) for n in (3, 1, 1, 1)] == [
        "ok",
        "warning",
        "exceeded",
        "exceeded",
    ]


# ------------------------------------------------------------------ Duyệt lời

PASTED = {"title": "Chép từ mạng", "raw_lyrics": "1. Câu một\nCâu hai"}


def test_new_songs_wait_for_review(client):
    assert client.post("/songs", json=PASTED).json()["approved"] is False
    imported = client.post("/songs/import", json={"songs": [PASTED]}).json()
    assert imported[0]["approved"] is False


def test_unreviewed_lyrics_only_raise_a_warning_until_approved(client, uploaded):
    song = client.post("/songs", json=PASTED).json()
    config = service_config(song["id"])

    def warnings() -> list[str]:
        response = client.post("/services/generate", json=config)
        assert response.status_code == 200, response.text
        issues = response.json()["report"]["issues"]
        return [i["severity"] for i in issues if i["code"] == "song_not_approved"]

    assert warnings() == ["warning"]
    approved = client.put(f"/songs/{song['id']}", json={**PASTED, "approve": True})
    assert approved.json()["approved"] is True
    assert warnings() == []


def test_title_only_slides_need_no_review(client, uploaded):
    song = client.post("/songs", json=PASTED).json()
    config = service_config(song["id"])
    config["config"]["songs"][0]["skip_lyrics"] = True
    preview = client.post("/services/preview", json=config).json()
    assert "song_not_approved" not in [i["code"] for i in preview["issues"]]


def test_changing_lyrics_withdraws_the_approval(client):
    song = client.post("/songs", json={**PASTED, "approve": True}).json()
    url = f"/songs/{song['id']}"

    renamed = client.put(url, json={**PASTED, "title": "Tên mới"}).json()
    assert renamed["approved"] is True
    changed = client.put(url, json={**PASTED, "raw_lyrics": "Lời khác"}).json()
    assert changed["approved"] is False
    hand_edit = {"type": "V", "lines": ["Sửa tay"]}
    again = client.put(url, json={**PASTED, "manual_sections": [hand_edit], "approve": True})
    assert again.json()["approved"] is True
    assert client.put(url, json=PASTED).json()["approved"] is False


def test_a_song_without_lyrics_cannot_be_approved(client):
    response = client.post("/songs", json={"title": "Trống", "approve": True})
    assert response.status_code == 400 and "chưa có lời" in response.json()["message"]
    assert client.get("/songs").json()["songs"] == []


def test_broken_song_file_is_reported(world, client):
    (world["data"] / "songs.json").write_text("{", encoding="utf-8")
    response = client.get("/songs")
    assert response.status_code == 500 and "songs.json.bak" in response.json()["message"]


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({}, 200),
        # Trang web ở cổng 5173 gọi thẳng server ở cổng 8000, dù người dùng gõ tên nào.
        ({"Host": "localhost:8000", "Origin": "http://localhost:5173"}, 200),
        ({"Host": "127.0.0.1:8000", "Origin": "http://127.0.0.1:5173"}, 200),
        ({"Host": "localhost:8000", "Origin": "http://localhost:9999"}, 403),
        ({"Origin": "https://evil.example"}, 403),
        ({"Origin": "null"}, 403),
        ({"Host": "evil.example", "Origin": "http://evil.example"}, 400),
    ],
)
def test_only_the_local_app_may_call_the_api(client, headers, status):
    assert client.get("/songs", headers=headers).status_code == status


# ------------------------------------------------------------------ Server chạy riêng

WEB = "https://slide.example.com"
SERVER = "https://api.example.com"


@pytest.fixture
def separate(tmp_path):
    """Server ở tên miền riêng, trang web gọi thẳng tới."""

    def build(**overrides):
        config = AppConfig(
            _env_file=None,
            data_dir=tmp_path,
            allowed_hosts="api.example.com",
            allowed_origins=f" {WEB.upper()}/ ",
            **ACCOUNT_CONFIG,
            **overrides,
        )
        container = assemble(
            config,
            templates=FileTemplateRepository(DiskFileStore(tmp_path)),
            songs=JsonSongRepository(DiskFileStore(tmp_path)),
            source=fakes.FakeSource(CHAPTERS),
            renderer=fakes.FakeRenderer(),
            load_secret=lambda: b"k" * 32,
        )
        return TestClient(create_app(container, config), base_url=SERVER)

    return build


def test_listed_web_origin_may_call_with_cookies(separate):
    client = separate()
    preflight = client.options(
        "/auth/login",
        headers={
            "Origin": WEB,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == WEB
    assert preflight.headers["access-control-allow-credentials"] == "true"

    login = client.post("/auth/login", json=ACCOUNT, headers={"Origin": WEB})
    assert login.status_code == 200 and login.headers["access-control-allow-origin"] == WEB
    assert client.get("/songs", headers={"Origin": WEB}).status_code == 200


def test_unlisted_web_origin_is_refused(separate):
    response = separate().post(
        "/auth/login", json=ACCOUNT, headers={"Origin": "https://evil.example"}
    )
    assert response.status_code == 403
    assert "access-control-allow-origin" not in response.headers


def test_cross_site_cookie_is_always_secure(separate):
    client = separate(cookie_samesite="none")
    cookie = client.post("/auth/login", json=ACCOUNT, headers={"X-Forwarded-Proto": "http"})
    cookie = cookie.headers["set-cookie"].lower()
    assert "samesite=none" in cookie and "secure" in cookie


def test_web_can_read_unexpected_errors(world, client, monkeypatch):
    def broken():
        raise RuntimeError("hỏng")

    monkeypatch.setattr(world["app"].state.container.songs, "library", broken)
    origin = "http://localhost:5173"

    response = client.get("/songs", headers={"Origin": origin})

    assert response.status_code == 500 and response.json()["code"] == "internal_error"
    assert "hỏng" not in response.text
    assert response.headers["access-control-allow-origin"] == origin


def test_vercel_domains_are_accepted_without_configuration(separate):
    client = separate(
        vercel_project_production_url="project.vercel.app",
        vercel_url="project-abc123.vercel.app",
    )
    for host in ("project.vercel.app", "project-abc123.vercel.app", "api.example.com"):
        assert client.get("/health", headers={"Host": host}).status_code == 200, host
    assert client.get("/health", headers={"Host": "evil.vercel.app"}).status_code == 400


def test_pasted_addresses_are_normalised():
    config = AppConfig(
        _env_file=None,
        allowed_hosts="'https://API.example.com/', other.example.com:443",
        allowed_origins='"https://Slide.example.com/songs", web.example.com,http://localhost:5173',
    )
    assert config.hosts == ["api.example.com", "other.example.com"]
    assert config.origins == [
        "https://slide.example.com",
        "https://web.example.com",
        "http://localhost:5173",
    ]


def test_wildcard_origin_is_rejected():
    with pytest.raises(ValueError, match="ALLOWED_ORIGINS"):
        AppConfig(_env_file=None, allowed_origins="*")


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/songs"),
        ("post", "/songs"),
        ("get", "/template"),
        ("get", "/template/media/image1.png"),
        ("get", "/bible/books"),
        ("post", "/services/generate"),
        ("get", "/auth/me"),
    ],
)
def test_everything_requires_login(world, method, path):
    stranger = TestClient(world["app"], base_url="http://localhost")
    assert getattr(stranger, method)(path).status_code == 401


def test_login_sets_a_protected_cookie_and_logout_clears_it(world):
    client = TestClient(world["app"], base_url="http://localhost")

    response = client.post("/auth/login", json=ACCOUNT)

    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert ACCOUNT["password"] not in response.text
    assert client.get("/auth/me").json() == {"username": ACCOUNT["username"]}

    assert client.post("/auth/logout").status_code == 204
    assert client.get("/auth/me").status_code == 401


def test_wrong_password_is_rejected(world):
    client = TestClient(world["app"], base_url="http://localhost")
    response = client.post("/auth/login", json={**ACCOUNT, "password": "sai"})
    assert response.status_code == 401 and "set-cookie" not in response.headers


@pytest.mark.parametrize(("proto", "secure"), [("http", False), ("https", True)])
def test_cookie_is_secure_behind_https(world, proto, secure):
    client = TestClient(world["app"], base_url="http://localhost")
    response = client.post("/auth/login", json=ACCOUNT, headers={"X-Forwarded-Proto": proto})
    assert ("secure" in response.headers["set-cookie"].lower()) == secure


def test_reading_combines_passages_in_order_without_verse_numbers(client, uploaded, song_ids):
    config = service_config(
        song_ids[0],
        part2={
            "mode": "bible",
            "passages": [
                {"id": "r1", "book_idx": 42, "chapter": 3, "selected_verses": [16, 17]},
                {"id": "r2", "book_idx": 18, "chapter": 1, "v_from": 5, "v_to": 6},
            ],
        },
        part3=[],
    )

    body = client.post("/services/preview", json=config).json()

    verses = [s for s in body["slides"] if s["kind"] == "dd_verse"]
    assert [s["paragraphs"][0]["text"] for s in verses] == [
        "Câu 16",
        "Câu 17",
        "Thi 5",
        "Thi 6",
    ]
    assert [s["paragraphs"][0]["italic"] for s in verses] == [False, True, False, True]
    assert [t["label"] for t in body["tables"]] == ["Giăng 3:16-17", "Thi-thiên 1:5-6"]
    report = client.post("/services/generate", json=config).json()["report"]
    assert [s["label"] for s in report["sources"]] == [
        "Phần 2: Giăng 3:16-17",
        "Phần 2: Thi-thiên 1:5-6",
    ]


def test_long_reading_needs_no_confirmation(client, uploaded, song_ids):
    reading = {"mode": "bible", "passages": [{"id": "r", "book_idx": 42, "chapter": 3}]}
    config = service_config(song_ids[0], part2=reading, part3=[])
    assert client.post("/services/generate", json=config).status_code == 200


@pytest.mark.parametrize(
    ("passages", "code"),
    [
        ([], "empty_reading"),
        ([{"id": "r", "book_idx": 0, "chapter": 1}], "bible_unavailable"),
        ([{"id": "r", "book_idx": 18, "chapter": 1, "v_from": 6, "v_to": 9}], "missing_verses"),
    ],
)
def test_reading_problems_block_generation(client, uploaded, song_ids, passages, code):
    reading = {"mode": "bible", "passages": passages}
    config = service_config(song_ids[0], part2=reading)
    response = client.post("/services/generate", json=config)
    assert response.status_code == 422
    issue = next(i for i in response.json()["details"] if i["code"] == code)
    assert issue["part"] == 2
