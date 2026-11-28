"""66 sách: tên theo vietchristian.com, số chương và bí danh (spec mục 6.3, 6.4).

Chỉ số sách bắt đầu từ 0. Bí danh được so khớp không dấu, không phân biệt hoa thường.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Book:
    idx: int
    name: str
    chapters: int
    aliases: tuple[str, ...]


# (tên hiển thị, số chương, bí danh cách nhau bởi dấu phẩy)
_DATA: tuple[tuple[str, int, str], ...] = (
    ("Sáng-thế Ký", 50, "Sáng thế, Sáng, St, Genesis, Gen"),
    ("Xuất Ê-díp-tô Ký", 40, "Xuất Ê-díp-tô, Xuất, Xh, Exodus, Exo"),
    ("Lê-vi Ký", 27, "Lê-vi, Lv, Leviticus, Lev"),
    ("Dân-số Ký", 36, "Dân số, Dân, Ds, Numbers, Num"),
    ("Phục-truyền Luật-lệ Ký", 34, "Phục truyền, Phục, Pt, Deuteronomy, Deut"),
    ("Giô-suê", 24, "Giôsuê, Gsuê, Joshua, Josh"),
    ("Các Quan Xét", 21, "Quan Xét, Qx, Judges"),
    ("Ru-tơ", 4, "Ru, Ruth"),
    ("1 Sa-mu-ên", 31, "1 Sa, 1 Sm, 1 Samuel, 1 Sam"),
    ("2 Sa-mu-ên", 24, "2 Sa, 2 Sm, 2 Samuel, 2 Sam"),
    ("1 Các Vua", 22, "1 Vua, 1 Kings"),
    ("2 Các Vua", 25, "2 Vua, 2 Kings"),
    ("1 Sử-ký", 29, "1 Sử, 1 Chronicles, 1 Chron"),
    ("2 Sử-ký", 36, "2 Sử, 2 Chronicles, 2 Chron"),
    ("E-xơ-ra", 10, "Era, Ezra"),
    ("Nê-hê-mi", 13, "Nê, Nehemiah, Neh"),
    ("Ê-xơ-tê", 10, "Êxtê, Esther"),
    ("Gióp", 42, "Job"),
    ("Thi-thiên", 150, "Thi, Tt, Tv, Thánh Vịnh, Psalm, Psalms, Ps"),
    ("Châm-ngôn", 31, "Châm, Cn, Proverbs, Prov"),
    ("Truyền-đạo", 12, "Truyền, Tđ, Ecclesiastes"),
    ("Nhã-ca", 8, "Nhã, Song of Songs"),
    ("Ê-sai", 66, "Es, Isaiah, Isa"),
    ("Giê-rê-mi", 52, "Giê, Gr, Gêrêmi, Jeremiah, Jer"),
    ("Ca-thương", 5, "Ca, Lamentations, Lam"),
    ("Ê-xê-chi-ên", 48, "Êxê, Êzêchiên, Ezekiel, Ezek"),
    ("Đa-ni-ên", 12, "Đa, Đn, Daniel, Dan"),
    ("Ô-sê", 14, "Ôs, Hosea"),
    ("Giô-ên", 3, "Joel"),
    ("A-mốt", 9, "Am, Amos"),
    ("Áp-đia", 1, "Áp, Obadiah"),
    ("Giô-na", 4, "Jonah"),
    ("Mi-chê", 7, "Mi, Micah"),
    ("Na-hum", 3, "Nahum"),
    ("Ha-ba-cúc", 3, "Haba, Habakkuk"),
    ("Sô-phô-ni", 3, "Sôphô, Zephaniah"),
    ("A-ghê", 2, "Haggai"),
    ("Xa-cha-ri", 14, "Xacha, Zechariah, Zech"),
    ("Ma-la-chi", 4, "Mal, Malachi"),
    ("Ma-thi-ơ", 28, "Mathiơ, Mt, Matthew, Matt"),
    ("Mác", 16, "Mc, Mark"),
    ("Lu-ca", 24, "Lu, Lc, Luke"),
    ("Giăng", 21, "Gi, Gg, John"),
    ("Công-vụ các Sứ-đồ", 28, "Công vụ, Cvu, Cv, Cvsđ, Acts"),
    ("Rô-ma", 16, "Rô, Rm, Romans, Rom"),
    ("1 Cô-rinh-tô", 16, "1 Cô, 1 Cor, 1 Corinthians"),
    ("2 Cô-rinh-tô", 13, "2 Cô, 2 Cor, 2 Corinthians"),
    ("Ga-la-ti", 6, "Ga, Gl, Gal, Galatians"),
    ("Ê-phê-sô", 6, "Êph, Êp, Ephesians, Eph"),
    ("Phi-líp", 4, "Pl, Phil, Philippians"),
    ("Cô-lô-se", 4, "Côl, Cl, Colossians, Col"),
    ("1 Tê-sa-lô-ni-ca", 5, "1 Tê, 1 Ts, 1 Thessalonians, 1 Thess"),
    ("2 Tê-sa-lô-ni-ca", 3, "2 Tê, 2 Ts, 2 Thessalonians, 2 Thess"),
    ("1 Ti-mô-thê", 6, "1 Ti, 1 Tm, 1 Timothy, 1 Tim"),
    ("2 Ti-mô-thê", 4, "2 Ti, 2 Tm, 2 Timothy, 2 Tim"),
    ("Tít", 3, "Titus"),
    ("Phi-lê-môn", 1, "Plm, Philemon"),
    ("Hê-bơ-rơ", 13, "Hê, Hb, Hebrews, Heb"),
    ("Gia-cơ", 5, "Gia, Gc, James"),
    ("1 Phi-e-rơ", 5, "1 Phi, 1 Pr, 1 Peter, 1 Pet"),
    ("2 Phi-e-rơ", 3, "2 Phi, 2 Pr, 2 Peter, 2 Pet"),
    ("1 Giăng", 5, "1 Gi, 1 Gg, 1 John"),
    ("2 Giăng", 1, "2 Gi, 2 Gg, 2 John"),
    ("3 Giăng", 1, "3 Gi, 3 Gg, 3 John"),
    ("Giu-đe", 1, "Gđ, Jude"),
    ("Khải-huyền", 22, "Khải, Kh, Revelation, Rev"),
)

BOOKS: tuple[Book, ...] = tuple(
    Book(
        idx=idx,
        name=name,
        chapters=chapters,
        aliases=(name, *(a.strip() for a in aliases.split(",") if a.strip())),
    )
    for idx, (name, chapters, aliases) in enumerate(_DATA)
)


def get_book(idx: int) -> Book:
    if not 0 <= idx < len(BOOKS):
        raise ValueError(f"Chỉ số sách không hợp lệ: {idx}")
    return BOOKS[idx]
