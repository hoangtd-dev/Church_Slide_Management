import random

import pytest

from app.domain.lyrics.cleaner import parse_song
from app.domain.lyrics.splitter import partition, split_section
from app.domain.models import PassageConfig, ReadingConfig, SlideOverride, SongChoice
from app.domain.slides.context import ResolvedPassage, ResolvedSong, VerseLine
from app.domain.slides.resolve import parse_pasted_reading, resolve_passage
from app.domain.slides.scripture import compose_reading, compose_sermon
from app.domain.slides.songs import compose_songs

LONG = "Nguyện xin Thánh Linh của Chúa dẫy đầy trong tôi luôn luôn mỗi ngày"


def song(raw: str, **choice) -> ResolvedSong:
    return ResolvedSong(SongChoice(song_id="s", **choice), "Bài thử", parse_song(raw))


def texts(slide) -> list[str]:
    return [p.text for p in slide.paragraphs]


# ------------------------------------------------------------------ Chia nhóm


def test_partition_rules_hold_for_random_input(settings):
    rng = random.Random(7)
    for _ in range(500):
        counts = [rng.choice([1, 1, 1, 2, 3]) for _ in range(rng.randint(1, 14))]
        groups = partition(counts, settings)
        assert groups is not None
        assert [i for start, end in groups for i in range(start, end)] == list(range(len(counts)))
        for start, end in groups:
            group = counts[start:end]
            assert sum(group) <= 5
            if max(group) > 1:
                assert len(group) <= 2


def test_partition_avoids_lonely_lines_and_balances(settings):
    assert partition([1] * 6, settings) == [(0, 3), (3, 6)]
    sizes = [end - start for start, end in partition([1] * 11, settings)]
    assert sorted(sizes) == [3, 4, 4]


def test_font_shrinks_only_when_needed(settings, measurer):
    assert split_section(["Ngắn", "Ngắn"], measurer, settings).size == 44
    word = "Ha-lê-lu-gia "
    # Câu dài đúng 6 dòng ở 44pt nhưng vừa 5 dòng ở 40pt.
    repeats = next(
        n
        for n in range(1, 80)
        if measurer.line_count(word * n, 44, settings.lyrics_cx) > 5
        and measurer.line_count(word * n, 40, settings.lyrics_cx) <= 5
    )
    result = split_section([word * repeats], measurer, settings)
    assert (result.size, result.forced) == (40, False)
    assert split_section([word * 80], measurer, settings).forced


# ------------------------------------------------------------------ Phần 1


def test_song_slides_title_chorus_marker_and_geometry(context, settings):
    slides = compose_songs(context, [song("1. a\nb\n\nĐK:\nc\nd (x2)")])
    assert [texts(s) for s in slides] == [["Song 1"], ["a", "b"], ["DK: c", "d"], ["DK: c", "d"]]
    lyrics = slides[1]
    assert lyrics.textbox.cy == 2 * settings.line_height(44) + settings.box_padding
    assert lyrics.textbox.y == settings.centred_y(lyrics.textbox.cy)
    assert slides[0].textbox.y == settings.centred_y(slides[0].textbox.cy)
    assert (lyrics.textbox.x, lyrics.textbox.cx) == (796_753, 10_598_494)


def test_no_chorus_marker_unless_user_labels_it(context):
    slides = compose_songs(context, [song("a\nb\n\nc\nd")])
    assert not any(t.startswith("DK:") for s in slides for t in texts(s))


def test_x2_can_be_switched_off(context):
    slides = compose_songs(context, [song("ĐK: a (x2)", repeat_x2=False)])
    assert len(slides) == 2
    assert context.assumptions


def test_sections_never_share_a_slide(context):
    slides = compose_songs(context, [song("1. a\n\nĐK: b")])
    assert [texts(s) for s in slides[1:]] == [["a"], ["DK: b"]]


def test_missing_lyrics_blocks_unless_skipped(context):
    compose_songs(context, [song("")])
    assert context.issues[-1].severity == "error"
    slides = compose_songs(context, [song("", skip_lyrics=True)])
    assert len(slides) == 1 and context.issues[-1].severity == "warning"


def test_manual_split_and_merge(context):
    resolved = song("a\nb\nc\nd\ne\nf")
    first = compose_songs(context, [resolved])[1]
    context.overrides = {first.key: SlideOverride(merge_next=1)}
    assert [len(s.paragraphs) for s in compose_songs(context, [resolved])[1:]] == [6]
    context.overrides = {first.key: SlideOverride(split_at=1)}
    assert [len(s.paragraphs) for s in compose_songs(context, [resolved])[1:]] == [1, 2, 3]


# ------------------------------------------------------------------ Phần 2 & 3


def test_pasted_reading_separates_typed_verse_numbers():
    config = ReadingConfig(mode="paste", pasted="Dòng một\n\n7 Dòng hai\nDòng ba")
    assert [(v.number, v.text) for v in parse_pasted_reading(config)] == [
        (None, "Dòng một"),
        (7, "Dòng hai"),
        (None, "Dòng ba"),
    ]
    config = config.model_copy(update={"excluded": [0]})
    assert [v.text for v in parse_pasted_reading(config)] == ["Dòng hai", "Dòng ba"]


def test_reading_slides_have_no_verse_numbers(context):
    _, slide = compose_reading(context, [VerseLine("v", 16, "Đáp lời")])
    assert texts(slide) == ["Đáp lời"]


def test_reading_alternates_upright_and_italic(context):
    verses = [VerseLine(f"v{n}", n, "Câu") for n in range(1, 6)]
    title, *slides = compose_reading(context, verses)
    assert [s.paragraphs[0].italic for s in slides] == [False, True, False, True, False]


def test_reading_verses_are_centred_and_shrink_without_splitting(context, settings):
    verses = [VerseLine("a", 1, "Ngắn"), VerseLine("b", 2, " ".join(["dài"] * 70))]
    _, short, long = compose_reading(context, verses)
    assert [short.shrunk, long.shrunk] == [False, True]
    for slide in (short, long):
        assert slide.textbox.y == settings.centred_y(slide.textbox.cy)
        assert slide.textbox.y >= settings.reading_top
        assert slide.textbox.bottom <= settings.reading_bottom


def test_sermon_is_centred_unless_that_would_reach_the_reference_box(context, settings):
    passage = ResolvedPassage(
        PassageConfig(id="a", book_idx=42, chapter=1),
        "Giăng 1",
        [VerseLine(f"v{n}", n, " ".join(["lời"] * (n * 8))) for n in range(1, 11)],
    )
    _, *slides = compose_sermon(context, [passage])
    lifted = 0
    for slide in slides:
        box = slide.textbox
        if slide.warnings:
            continue
        assert box.y >= settings.sermon_top and box.bottom <= settings.sermon_bottom
        assert box.bottom < slide.ref_rect.y
        if box.y != settings.centred_y(box.cy):
            lifted += 1
            assert box.bottom == settings.sermon_bottom  # chỉ nâng vừa đủ
    assert slides[0].textbox.y == settings.centred_y(slides[0].textbox.cy)
    assert lifted


def test_title_slides_are_centred_with_their_decoration(context, settings):
    reading_title = compose_reading(context, [])[0]
    blocks = [reading_title.textbox, *reading_title.lines]
    top, bottom = min(b.y for b in blocks), max(b.bottom for b in blocks)
    assert abs(top - (settings.slide_height - bottom)) <= 1


def test_reference_box_widens_and_stays_centred(context, analysis):
    def rect(label):
        passage = ResolvedPassage(
            PassageConfig(id="p", book_idx=0, chapter=1), label, [VerseLine("v", 1, "a")]
        )
        return compose_sermon(context, [passage])[1].ref_rect

    default = analysis.roles["sermon_verse"].ref_rect
    assert rect("Giăng 14:13") == default
    wide = rect("1 Tê-sa-lô-ni-ca 5:17")
    assert wide.cx > default.cx
    assert abs((wide.x + wide.cx / 2) - 6_096_000) <= 1


def test_passage_labels_follow_selected_verses():
    chapter = {n: f"câu {n}" for n in range(1, 11)}
    config = PassageConfig(id="p", book_idx=58, chapter=5, v_from=3, v_to=5)
    assert resolve_passage(config, chapter).label == "Gia-cơ 5:3-5"
    picked = config.model_copy(update={"selected_verses": [1, 3, 5, 6]})
    assert resolve_passage(picked, chapter).label == "Gia-cơ 5:1,3,5-6"
    whole = PassageConfig(id="p", book_idx=58, chapter=5)
    assert resolve_passage(whole, chapter).label == "Gia-cơ 5"
    custom = whole.model_copy(update={"label": "Gia-cơ đoạn 5"})
    assert resolve_passage(custom, chapter).label == "Gia-cơ đoạn 5"


@pytest.mark.parametrize(
    ("lines", "size", "height"),
    [(4, 44, 4_047_744), (2, 42, 1_979_676), (5, 36, 4_137_660)],
)
def test_box_height_matches_hand_made_slides(settings, lines, size, height):
    assert settings.box_height(lines, size) == height
