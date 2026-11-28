"""Đọc và sửa shape trong XML slide."""

from copy import deepcopy

from lxml import etree

from app.domain.models import Paragraph, Rect, TextStyle
from app.pptx.package import NS, qn

_CREATION_ID_TAGS = (
    "{http://schemas.microsoft.com/office/drawing/2014/main}creationId",
    "{http://schemas.microsoft.com/office/powerpoint/2010/main}creationId",
)
_DEFAULT_FONT = {"typeface": "CMG Sans Medium", "pitchFamily": "2", "charset": "77"}


def shape_name(shape: etree._Element) -> str:
    props = shape.find(".//p:cNvPr", NS)
    return "" if props is None else props.get("name", "")


def text_shapes(slide: etree._Element) -> list[etree._Element]:
    return slide.findall(".//p:spTree//p:sp", NS)


def find_shape(slide: etree._Element, name: str) -> etree._Element | None:
    return next((s for s in text_shapes(slide) if shape_name(s) == name), None)


def paragraph_texts(shape: etree._Element) -> list[str]:
    """Văn bản từng đoạn, bỏ các đoạn rỗng."""
    texts = (
        "".join(t.text or "" for t in p.findall(".//a:t", NS))
        for p in shape.findall("p:txBody/a:p", NS)
    )
    return [t for t in texts if t.strip()]


def geometry(shape: etree._Element) -> Rect | None:
    offset = shape.find("p:spPr/a:xfrm/a:off", NS)
    extent = shape.find("p:spPr/a:xfrm/a:ext", NS)
    if offset is None or extent is None:
        return None
    return Rect(
        x=int(offset.get("x")),
        y=int(offset.get("y")),
        cx=int(extent.get("cx")),
        cy=int(extent.get("cy")),
    )


def set_geometry(shape: etree._Element, rect: Rect) -> None:
    offset = shape.find("p:spPr/a:xfrm/a:off", NS)
    extent = shape.find("p:spPr/a:xfrm/a:ext", NS)
    if offset is None or extent is None:
        return
    offset.set("x", str(rect.x))
    offset.set("y", str(rect.y))
    extent.set("cx", str(rect.cx))
    extent.set("cy", str(rect.cy))


def text_style(shape: etree._Element) -> TextStyle:
    """Cỡ chữ, nghiêng, màu, font của run đầu tiên."""
    style = TextStyle()
    run = shape.find(".//a:r/a:rPr", NS)
    if run is None:
        return style
    color = run.find("a:solidFill/*", NS)
    font = run.find("a:latin", NS)
    return TextStyle(
        size=int(run.get("sz", str(style.size * 100))) // 100,
        italic=run.get("i") == "1",
        color=color.get("val") if color is not None else style.color,
        font=font.get("typeface") if font is not None else style.font,
    )


def _clean_text(value: str) -> str:
    """Bỏ ký tự điều khiển không hợp lệ trong XML (việc escape do lxml đảm nhiệm)."""
    return "".join(c for c in value if c >= " " or c == "\t")


def _default_paragraph_properties() -> etree._Element:
    props = etree.Element(qn("a:pPr"), algn="ctr")
    spacing = etree.SubElement(props, qn("a:lnSpc"))
    etree.SubElement(spacing, qn("a:spcPct"), val="150000")
    return props


def _default_run_properties() -> etree._Element:
    props = etree.Element(qn("a:rPr"), b="1", spc="200")
    fill = etree.SubElement(props, qn("a:solidFill"))
    etree.SubElement(fill, qn("a:schemeClr"), val="bg1")
    etree.SubElement(props, qn("a:latin"), **_DEFAULT_FONT)
    return props


def set_paragraphs(shape: etree._Element, paragraphs: list[Paragraph]) -> None:
    """Thay toàn bộ chữ, giữ nguyên định dạng của đoạn / run đầu tiên trong mẫu."""
    body = shape.find("p:txBody", NS)
    paragraph_props = body.find("a:p/a:pPr", NS)
    run_props = body.find("a:p/a:r/a:rPr", NS)
    paragraph_props = (
        _default_paragraph_properties() if paragraph_props is None else deepcopy(paragraph_props)
    )
    run_props = _default_run_properties() if run_props is None else deepcopy(run_props)

    for old in body.findall("a:p", NS):
        body.remove(old)

    for paragraph in paragraphs:
        element = etree.SubElement(body, qn("a:p"))
        element.append(deepcopy(paragraph_props))
        run = etree.SubElement(element, qn("a:r"))
        props = deepcopy(run_props)
        props.set("lang", "vi-VN")
        props.set("sz", str(paragraph.size * 100))
        props.set("dirty", "0")
        props.attrib.pop("err", None)
        if paragraph.italic:
            props.set("i", "1")
        else:
            props.attrib.pop("i", None)
        scheme = props.find("a:solidFill/a:schemeClr", NS)
        if scheme is not None:
            scheme.set("val", paragraph.color)
        run.append(props)
        etree.SubElement(run, qn("a:t")).text = _clean_text(paragraph.text)


def strip_creation_ids(slide: etree._Element) -> None:
    """Bỏ creationId để các slide nhân bản không trùng GUID."""
    for creation_id in list(slide.iter(*_CREATION_ID_TAGS)):
        extension = creation_id.getparent()
        extensions = extension.getparent()
        extensions.remove(extension)
        if len(extensions) == 0:
            extensions.getparent().remove(extensions)


def next_shape_id(slide: etree._Element) -> int:
    ids = [int(e.get("id")) for e in slide.findall(".//p:cNvPr", NS)]
    return max(ids, default=1) + 1
