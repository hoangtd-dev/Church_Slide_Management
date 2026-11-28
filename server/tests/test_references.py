import pytest

from app.domain.bible.references import format_reference, parse_references


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Luca 15:11-31", "Lu-ca 15:11-31"),
        ("Rôma 5:8", "Rô-ma 5:8"),
        ("I giăng 4:9", "1 Giăng 4:9"),
        ("Ị Giăng 5:1-18", "1 Giăng 5:1-18"),
        ("1 Giăng 5", "1 Giăng 5"),
        ("1Giăng 4:9", "1 Giăng 4:9"),
        ("I.Giăng 4:9", "1 Giăng 4:9"),
        ("IGiăng 4:9", "1 Giăng 4:9"),
        ("II Tymothy 2:15", "2 Ti-mô-thê 2:15"),
        ("II Phiero 3:9", "2 Phi-e-rơ 3:9"),
        ("II sử ký đoan 20", "2 Sử-ký 20"),
        ("II sử ký đoạn 20", "2 Sử-ký 20"),
        ("Giacơ 5:7", "Gia-cơ 5:7"),
        ("Cvu 6:4", "Công-vụ các Sứ-đồ 6:4"),
        ("Khai huyen 12:11", "Khải-huyền 12:11"),
        ("Êphêsô 6:17", "Ê-phê-sô 6:17"),
        ("Hêbơrơ 2:14", "Hê-bơ-rơ 2:14"),
        ("Giêremi 29:11", "Giê-rê-mi 29:11"),
        ("Giê re mi 31:3", "Giê-rê-mi 31:3"),
        ("Thi Thiên 91", "Thi-thiên 91"),
        ("I Tesalonica 5:17", "1 Tê-sa-lô-ni-ca 5:17"),
        ("Giăng chương 14:13", "Giăng 14:13"),
        ("Giăng ch 14", "Giăng 14"),
        ("Ê-sai 53", "Ê-sai 53"),
    ],
)
def test_real_world_spellings(text, expected):
    [result] = parse_references(text)
    label = format_reference(result.book_name, result.chapter, result.verses)
    assert label == expected
    assert not result.needs_confirmation


def test_multiple_references():
    results = parse_references("Cvu 6:4; Khai huyen 12:11; II sử ký 20")
    assert [(r.book_idx, r.chapter, r.v_from) for r in results] == [
        (43, 6, 4),
        (65, 12, 11),
        (13, 20, None),
    ]


def test_comma_continues_the_same_book():
    results = parse_references("Giê-rê-mi 29:11, 31:3")
    assert [(r.book_idx, r.chapter, r.verses) for r in results] == [(23, 29, [11]), (23, 31, [3])]


def test_comma_inside_verse_list():
    [result] = parse_references("Giăng 3:1,3,5-6")
    assert result.verses == [1, 3, 5, 6]


def test_misspelling_asks_for_confirmation_with_suggestions():
    [result] = parse_references("Phiero 3:9")  # thiếu "I" hay "II"
    assert result.needs_confirmation
    assert {"1 Phi-e-rơ", "2 Phi-e-rơ"} <= {s.name for s in result.suggestions}


def test_chapter_out_of_range():
    [result] = parse_references("Giu-đe 1:3")
    assert not result.error
    [result] = parse_references("Giăng 40")
    assert result.error


def test_unreadable_input():
    [result] = parse_references("1 Giăng")
    assert result.error


@pytest.mark.parametrize(
    ("verses", "expected"),
    [([1, 2, 3], "X 3:1-3"), ([1, 3, 5, 6], "X 3:1,3,5-6"), ([4], "X 3:4"), ([], "X 3")],
)
def test_format_reference(verses, expected):
    assert format_reference("X", 3, verses) == expected
