"""Tạo template tối thiểu (7 vai trò) để test chạy được mà không cần file mẫu thật.

python-pptx chỉ dùng ở đây để tạo dữ liệu test.
"""

import io

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

from app.domain.models import Rect

WIDTH, HEIGHT = 12_192_000, 6_858_000
REF_RECT = Rect(x=3_447_393, y=5_557_807, cx=5_255_173, cy=933_632)


def _image(color: str) -> io.BytesIO:
    buffer = io.BytesIO()
    Image.new("RGB", (16, 9), color).save(buffer, "JPEG")
    buffer.seek(0)
    return buffer


def _textbox(slide, name: str, rect: Rect, text: str, size: int, italic: bool = False):
    box = slide.shapes.add_textbox(Emu(rect.x), Emu(rect.y), Emu(rect.cx), Emu(rect.cy))
    box.name = name
    run = box.text_frame.paragraphs[0].add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.italic = italic
    run.font.name = "CMG Sans Medium"
    return box


def _overlay(slide, alpha: int):
    box = slide.shapes.add_textbox(0, 0, WIDTH, HEIGHT)
    box.name = "TextBox 3"
    box.fill.solid()
    box.fill.fore_color.rgb = RGBColor(0, 0, 0)
    color = box.fill._xPr.find(qn("a:solidFill"))[0]
    color.append(color.makeelement(qn("a:alpha"), {"val": str(alpha)}))


def make_template() -> bytes:
    deck = Presentation()
    deck.slide_width, deck.slide_height = WIDTH, HEIGHT
    layout = deck.slide_layouts[6]
    wide = Rect(x=796_753, y=1_770_469, cx=10_598_494, cy=1_003_031)
    full = Rect(x=0, y=1_501_741, cx=WIDTH, cy=3_854_517)
    plan = [
        ("blue", None, None, None),
        ("red", 65098, "Song 1", 44),
        ("red", 65098, "Lời mẫu", 44),
        ("green", 50196, "KINH THÁNH ĐỐI ĐÁP", 44),
        ("green", 50196, "1 Câu mẫu", 42),
        ("green", 50196, "BÀI GIẢNG", 36),
        ("green", 50196, "12 Câu mẫu", 42),
    ]
    for index, (color, alpha, text, size) in enumerate(plan, start=1):
        slide = deck.slides.add_slide(layout)
        slide.shapes.add_picture(_image(color), 0, 0, WIDTH, HEIGHT)
        if alpha is None:
            slide.notes_slide.notes_text_frame.text = "bìa"
            continue
        _overlay(slide, alpha)
        _textbox(slide, "TextBox 5", full if index in (5, 7) else wide, text, size, index == 5)
        if index == 7:
            frame = slide.shapes.add_shape(
                MSO_SHAPE.RECTANGLE, REF_RECT.x, REF_RECT.y, REF_RECT.cx, REF_RECT.cy
            )
            frame.name = "Rectangle 6"
            frame.line.color.rgb = RGBColor(255, 255, 255)
            _textbox(
                slide,
                "TextBox 4",
                Rect(x=615_658, y=5_557_806, cx=10_960_681, cy=742_767),
                "Giăng 1:12-13",
                32,
                italic=True,
            )
    buffer = io.BytesIO()
    deck.save(buffer)
    return buffer.getvalue()
