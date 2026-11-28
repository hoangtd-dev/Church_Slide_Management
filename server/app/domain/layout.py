"""Hằng số hình học và quy tắc cỡ chữ (spec mục 5, 7, 8).

Đơn vị: EMU cho hình học, point cho cỡ chữ.
"""

from pydantic import BaseModel

EMU_PER_PT = 12700

FontSizes = tuple[int, ...]


class LayoutSettings(BaseModel):
    slide_width: int = 12_192_000
    slide_height: int = 6_858_000

    # Đo chữ (mục 5.2)
    calibration: float = 0.9
    char_spacing_pt: float = 2.0
    text_inset: int = 182_880
    line_pitch: float = 1.77
    box_padding: int = 91_440

    # Phần 1 - lời bài hát (mục 5)
    lyrics_x: int = 796_753
    lyrics_cx: int = 10_598_494
    lyrics_top: int = 900_000
    lyrics_bottom: int = 5_950_000
    lyrics_sizes: FontSizes = (44, 40)
    lyrics_max_lines: int = 5
    lyrics_max_sentences_when_wrapped: int = 2

    # Phần 2 - Kinh Thánh đối đáp (mục 7): câu được canh giữa trong vùng này
    reading_top: int = 900_000
    reading_bottom: int = 5_950_000
    reading_sizes: FontSizes = (42, 36, 32)

    # Phần 3 - Bài giảng (mục 8): đáy vùng nằm trên ô tham chiếu
    sermon_top: int = 900_000
    sermon_bottom: int = 5_350_000
    sermon_sizes: FontSizes = (42, 36, 32, 30, 28)
    sermon_exception_below: int = 36
    ref_padding_pt: float = 70.0
    long_passage_threshold: int = 15

    def line_height(self, size: int) -> int:
        return round(self.line_pitch * size * EMU_PER_PT)

    def box_height(self, lines: int, size: int) -> int:
        return lines * self.line_height(size) + self.box_padding

    def centred_y(self, height: int) -> int:
        """Tọa độ y để khối cao `height` nằm giữa slide."""
        return (self.slide_height - height) // 2

    def text_width_pt(self, box_cx: int) -> float:
        return (box_cx - self.text_inset) / EMU_PER_PT
