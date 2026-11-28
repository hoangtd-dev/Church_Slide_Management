"""Liệt kê chỗ nghi lỗi gõ để người dùng tự quyết (không tự sửa)."""

import re
from collections import defaultdict

from app.domain.text import search_key

_SPACE_BEFORE_PUNCT = re.compile(r"\s[,.;:!?]")
_PUNCT_GLUED = re.compile(r"(?<![.\d])[,.;:!?](?=[^\W\d_])")
# Tên riêng hay bị viết nhiều kiểu trong cùng một bài.
_NAME_VARIANTS = {
    "Ha-lê-lu-gia": re.compile(r"h[aá]l+[\s-]?[eê][\s-]?lu[\s-]?(?:gia|ja|yah|jah|ya)", re.I),
    "Giê-xu": re.compile(r"\b(?:gi[êe]|j[êe])[\s-]?(?:xu|su[sx]?)\b", re.I),
}


def find_suspects(lines: list[str]) -> list[str]:
    warnings: list[str] = []
    for line in lines:
        if _SPACE_BEFORE_PUNCT.search(line):
            warnings.append(f"Dấu cách trước dấu câu: “{line}”")
        if _PUNCT_GLUED.search(line):
            warnings.append(f"Dấu câu dính chữ: “{line}”")
        if line.count("(") != line.count(")") or "[" in line or "]" in line:
            warnings.append(f"Ngoặc không khớp: “{line}”")

    text = "\n".join(lines)
    for name, pattern in _NAME_VARIANTS.items():
        forms: dict[str, str] = defaultdict(str)
        for found in pattern.findall(text):
            forms[re.sub(r"\s+", " ", found.lower())] = found
        if len({search_key(f) for f in forms}) > 1 or len(forms) > 1:
            warnings.append(f"“{name}” được viết nhiều kiểu: {', '.join(sorted(forms.values()))}")

    return list(dict.fromkeys(warnings))
