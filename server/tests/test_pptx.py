import io
import zipfile
from pathlib import Path

import pytest

from app.domain.lyrics.cleaner import parse_song
from app.domain.models import PassageConfig, ServiceOptions, SongChoice
from app.domain.slides.composer import ResolvedService, compose, default_file_name
from app.domain.slides.context import ResolvedPassage, ResolvedSong, VerseLine
from app.pptx import shapes
from app.pptx.analyzer import analyze_template
from app.pptx.builder import build_presentation
from app.pptx.package import NS, OoxmlPackage
from app.pptx.validator import validate_package
from app.pptx.verifier import verify_deck

# File mẫu đang dùng thật (riêng tư, không đưa vào git); chưa có thì chỉ test mẫu tổng hợp.
REAL_TEMPLATE = Path(__file__).resolve().parents[1] / "data" / "template" / "template.pptx"


def sample_service(config) -> ResolvedService:
    song = ResolvedSong(
        SongChoice(song_id="s1"),
        "Bài <thử> & kiểm",
        parse_song("1. Câu <một> & hai\nCâu ba\n\nĐK:\n[G]Ha- [D]lê-lu-gia!"),
    )
    reading = [VerseLine("p2.v1", 1, "Đáp lời")]
    passage = ResolvedPassage(
        PassageConfig(id="a", book_idx=51, chapter=5),
        "1 Tê-sa-lô-ni-ca 5:17",
        [VerseLine("p3.a.v17", 17, "cầu nguyện không thôi,")],
    )
    return ResolvedService(config, [song], reading, [passage])


def build(template_bytes, config, settings, measurer):
    analysis = analyze_template(template_bytes)
    composition = compose(sample_service(config), analysis, settings, measurer)
    deck = build_presentation(template_bytes, analysis, composition.slides)
    return analysis, composition.slides, deck


def templates():
    yield pytest.param("synthetic", id="synthetic")
    if REAL_TEMPLATE.exists():
        yield pytest.param("real", id="real")


@pytest.fixture(params=templates())
def template_bytes(request, template):
    return template if request.param == "synthetic" else REAL_TEMPLATE.read_bytes()


def test_analyzer_finds_all_roles(template_bytes):
    analysis = analyze_template(template_bytes)
    assert not analysis.missing_roles
    assert analysis.roles["sermon_verse"].ref_rect.y == 5_557_807
    assert analysis.roles["dd_verse"].style.italic


def test_built_deck_is_valid_and_matches_specs(template_bytes, config, settings, measurer):
    analysis, slides, deck = build(template_bytes, config, settings, measurer)
    assert validate_package(deck) == []
    assert verify_deck(deck, slides, analysis, settings) == []
    assert [s.kind for s in slides] == [
        "cover",
        "song_title",
        "song_lyrics",
        "song_lyrics",
        "dd_title",
        "dd_verse",
        "sermon_title",
        "sermon_verse",
    ]


def test_built_deck_package_rules(template_bytes, config, settings, measurer):
    _, slides, deck = build(template_bytes, config, settings, measurer)
    with zipfile.ZipFile(io.BytesIO(deck)) as archive:
        names = archive.namelist()
    assert names[0] == "[Content_Types].xml"
    package = OoxmlPackage.open(deck)
    parts = package.slide_parts()
    assert len(parts) == len(slides)
    assert sorted(n for n in names if n.startswith("ppt/slides/slide")) == sorted(parts)
    assert b"sectionLst" not in package.parts["ppt/presentation.xml"]
    lyrics_xml = package.parts[parts[2]]
    assert b"creationId" not in lyrics_xml
    assert b"&lt;m\xe1\xbb\x99t&gt; &amp;" in lyrics_xml
    for part in parts[1:]:
        assert len(package.relationships(part)) == 2


def test_source_template_is_not_modified(template_bytes, config, settings, measurer):
    before = bytes(template_bytes)
    build(template_bytes, config, settings, measurer)
    assert template_bytes == before


def test_cover_text_is_optional(template_bytes, config, settings, measurer):
    config = config.model_copy(
        update={"options": ServiceOptions(cover_text=True, cover_title="Hội Thánh Mùa Gặt")}
    )
    analysis, slides, deck = build(template_bytes, config, settings, measurer)
    assert validate_package(deck) == [] and verify_deck(deck, slides, analysis, settings) == []
    package = OoxmlPackage.open(deck)
    cover = package.xml(package.slide_parts()[0])
    found = [t for s in shapes.text_shapes(cover) for t in shapes.paragraph_texts(s)]
    assert found == ["Hội Thánh Mùa Gặt", "29.11.2026"]


def test_reading_styles_and_centred_positions_reach_the_file(
    template_bytes, config, settings, measurer
):
    analysis = analyze_template(template_bytes)
    reading = [VerseLine(f"p2.v{n}", n, "Đáp lời") for n in (4, 9, 10)]
    composition = compose(ResolvedService(config, [], reading), analysis, settings, measurer)
    deck = build_presentation(template_bytes, analysis, composition.slides)
    package = OoxmlPackage.open(deck)

    written = []
    for part, spec in zip(package.slide_parts(), composition.slides, strict=True):
        if spec.part != 2:
            continue
        root = package.xml(part)
        shape = shapes.find_shape(root, analysis.roles[spec.kind].text_shape)
        assert shapes.geometry(shape) == spec.textbox, spec.number
        lines = [shapes.geometry(c) for c in root.findall(".//p:cxnSp", NS)]
        assert lines == spec.lines, spec.number
        written.append((shapes.paragraph_texts(shape)[0], shapes.text_style(shape).italic))

    assert written[1:] == [("Đáp lời", False), ("Đáp lời", True), ("Đáp lời", False)]


def test_default_file_name(config):
    assert default_file_name(config) == "Thờ Phượng_29.11.2026.pptx"
