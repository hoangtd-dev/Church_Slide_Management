import pytest

from app.domain.lyrics.cleaner import join_split_syllables, parse_song, remove_chords
from app.domain.models import SectionType


def lines(raw: str) -> list[str]:
    return [line for section in parse_song(raw).sections for line in section.lines]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("[G]Với tất cả vinh [D]quang", "Với tất cả vinh quang"),
        ("Hallelu[G]jah", "Hallelujah"),
        ("Hallelu[G]jah, Hallelu[C]jah", "Hallelujah, Hallelujah"),
        ("Gô-gô-[Am]tha", "Gô-gô-tha"),
        ("Chúa,[C]con yêu", "Chúa, con yêu"),
        ("vinh [D] quang", "vinh quang"),
    ],
)
def test_remove_chords(raw, expected):
    assert remove_chords(raw) == expected


def test_join_syllables_split_by_chords():
    assert lines("Ha- [D]lê-lu- [G]gia!") == ["Ha-lê-lu-gia!"]
    assert join_split_syllables("Ha- lê-lu- gia!") == "Ha-lê-lu-gia!"


def test_join_keeps_hyphen_before_uppercase():
    assert join_split_syllables("Chúa ôi- Ngài") == "Chúa ôi- Ngài"


@pytest.mark.parametrize(
    "label",
    [
        "Chorus:",
        "Bridge:",
        "Verse 1",
        "Verse 2:",
        "Điệp khúc",
        "ĐK :",
        "Câu 1",
        "Câu 5:",
        "Bài 1:",
        "[Chorus]",
        "(tự bỏ hợp âm đi)",
        "(Không lấy hợp âm)",
        "Hold for 1 measure",
        "(Rall) Ending",
    ],
)
def test_label_and_note_lines_are_removed(label):
    assert lines(f"{label}\nXin dâng Chúa") == ["Xin dâng Chúa"]


def test_inline_label_and_trailing_ending_are_removed():
    assert lines("ĐK: Sống trong ơn (Rall) Ending") == ["Sống trong ơn"]


def test_words_that_only_look_like_labels_are_kept():
    assert lines("Câu Chúa hứa ban bình an") == ["Câu Chúa hứa ban bình an"]
    assert lines("Bài ca mới dâng Ngài") == ["Bài ca mới dâng Ngài"]


def test_leading_stanza_numbers_are_removed():
    assert lines("1.Xin dâng\n\n2. Ha-lê-lu-gia") == ["Xin dâng", "Ha-lê-lu-gia"]


def test_spelling_is_never_changed_but_reported():
    song = parse_song("năng ực tươi mới .trong tâm con\nGiê-xu , quyền  bính\nJê-sus yêu")
    assert song.sections[0].lines == [
        "năng ực tươi mới .trong tâm con",
        "Giê-xu , quyền bính",
        "Jê-sus yêu",
    ]
    joined = " ".join(song.warnings)
    assert "Dấu cách trước dấu câu" in joined
    assert "Dấu câu dính chữ" in joined
    assert "Giê-xu" in joined


def test_cue_in_parentheses_is_kept():
    assert lines("Cùng ca vang (Hey!)") == ["Cùng ca vang (Hey!)"]


def test_unlabelled_blocks_merge_into_one_section():
    song = parse_song("câu một\ncâu hai\n\ncâu ba")
    assert [len(s.lines) for s in song.sections] == [3]


def test_verse_and_chorus_blocks_form_separate_sections():
    raw = "1. a\nb\n\nc\n\nĐK:\nd\n\ne\n\n2. f"
    song = parse_song(raw)
    assert [(s.type, s.lines) for s in song.sections] == [
        (SectionType.VERSE, ["a", "b", "c"]),
        (SectionType.CHORUS, ["d", "e"]),
        (SectionType.VERSE, ["f"]),
    ]


def test_label_followed_by_blank_line_still_applies():
    song = parse_song("Chorus:\n\nd\ne")
    assert [(s.type, s.lines) for s in song.sections] == [(SectionType.CHORUS, ["d", "e"])]


def test_repeated_chorus_is_kept_each_time():
    song = parse_song("ĐK: a\n\n1. b\n\nĐK: a")
    assert [s.type for s in song.sections] == ["DK", "V", "DK"]


def test_x2_at_end_of_chorus_repeats_whole_chorus():
    song = parse_song("Chorus:\na\n\nb (x2)")
    assert [(s.lines, s.repeat) for s in song.sections] == [(["a", "b"], 2)]


def test_x2_in_verse_repeats_only_that_block():
    song = parse_song("a\n\nb (x2)\n\nc")
    assert [(s.lines, s.repeat) for s in song.sections] == [(["a"], 1), (["b"], 2), (["c"], 1)]


def test_chord_only_line_does_not_split_a_block():
    assert [len(s.lines) for s in parse_song("a\n[G] [D]\nb").sections] == [2]


def test_empty_input_has_no_lyrics():
    assert not parse_song("  \n\n").has_lyrics
