"""Ước lượng độ rộng và số dòng hiển thị của chữ (spec mục 5.2)."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import ImageFont

from app.domain.layout import LayoutSettings

DEFAULT_FONT_PATH = Path(__file__).resolve().parents[2] / "assets" / "fonts" / "DejaVuSans-Bold.ttf"
_SCALE = 10  # đo ở độ phân giải gấp 10 rồi chia lại


class TextMeasurer:
    def __init__(self, settings: LayoutSettings):
        self._settings = settings
        self._font_data = DEFAULT_FONT_PATH.read_bytes()
        self._font = lru_cache(maxsize=32)(self._load_font)

    def _load_font(self, size: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(BytesIO(self._font_data), size * _SCALE)

    def width(self, text: str, size: int) -> float:
        """Độ rộng (pt) của chuỗi, tính cả giãn chữ."""
        raw = self._font(size).getlength(text) / _SCALE
        return raw * self._settings.calibration + self._settings.char_spacing_pt * len(text)

    def wrap(self, text: str, size: int, max_width: float) -> list[str]:
        """Xuống dòng greedy theo từ."""
        lines: list[str] = []
        current = ""
        for word in text.split():
            candidate = f"{current} {word}" if current else word
            if current and self.width(candidate, size) > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines or [""]

    def line_count(self, text: str, size: int, box_cx: int) -> int:
        return len(self.wrap(text, size, self._settings.text_width_pt(box_cx)))
