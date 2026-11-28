"""Dựng .pptx từ SlideSpec bằng cách nhân bản XML slide mẫu (spec mục 3)."""

import re
from copy import deepcopy
from dataclasses import dataclass

from lxml import etree

from app.domain.models import Paragraph, RoleStyle, SlideRole, SlideSpec, TemplateAnalysis
from app.pptx import shapes
from app.pptx.package import (
    CONTENT_TYPES,
    NS,
    PRESENTATION,
    REL_NOTES,
    REL_SLIDE,
    SLIDE_CONTENT_TYPE,
    OoxmlPackage,
    PackageError,
    parse_xml,
    qn,
    rels_path,
    serialize_xml,
)

_APP_XML = "docProps/app.xml"
_PRESENTATION_RELS = "ppt/_rels/presentation.xml.rels"
_FIRST_SLIDE_ID = 256
_FIRST_REL_NUMBER = 100


@dataclass(frozen=True)
class _SourceSlide:
    xml: bytes
    rels: bytes


def build_presentation(
    template: bytes, analysis: TemplateAnalysis, slides: list[SlideSpec]
) -> bytes:
    if not slides:
        raise PackageError("Không có slide nào để dựng.")
    package = OoxmlPackage.open(template)
    old_parts = package.slide_parts()
    sources = {
        number: _SourceSlide(
            xml=package.parts[old_parts[number - 1]],
            rels=package.parts[rels_path(old_parts[number - 1])],
        )
        for number in {s.template_slide for s in slides} | _helper_slides(analysis)
        if 1 <= number <= len(old_parts)
    }
    for part in old_parts:
        package.parts.pop(part, None)
        package.parts.pop(rels_path(part), None)

    new_parts = []
    for number, spec in enumerate(slides, start=1):
        part = f"ppt/slides/slide{number}.xml"
        source = sources[spec.template_slide]
        package.parts[part] = _render_slide(package, source, spec, analysis, sources)
        _write_rels(package, part, source, keep_notes=spec.kind == SlideRole.COVER)
        new_parts.append(part)

    _update_presentation(package, new_parts)
    _update_content_types(package, new_parts)
    _update_app_properties(package, len(new_parts))
    package.prune_orphans()
    return package.to_bytes()


def _helper_slides(analysis: TemplateAnalysis) -> set[int]:
    """Slide lời mẫu cung cấp textbox cho chữ trên bìa."""
    lyrics = analysis.roles.get(SlideRole.SONG_LYRICS)
    return {lyrics.slide} if lyrics else set()


def _render_slide(
    package: OoxmlPackage,
    source: _SourceSlide,
    spec: SlideSpec,
    analysis: TemplateAnalysis,
    sources: dict[int, _SourceSlide],
) -> bytes:
    root = parse_xml(source.xml)
    shapes.strip_creation_ids(root)
    if spec.kind != SlideRole.COVER:
        _move_lines(root, spec)
        if not spec.replace_text:
            _move_textbox(root, analysis.roles[spec.kind], spec)
    if spec.replace_text:
        if spec.kind == SlideRole.COVER:
            lyrics = analysis.roles[SlideRole.SONG_LYRICS]
            _add_textbox(root, parse_xml(sources[lyrics.slide].xml), lyrics, spec)
        else:
            style = analysis.roles[spec.kind]
            _fill(root, style.text_shape, spec.paragraphs, spec.textbox)
            if spec.ref_label is not None:
                _fill_reference(root, style, spec)
    return serialize_xml(root)


def _move_textbox(root: etree._Element, style: RoleStyle, spec: SlideSpec) -> None:
    """Giữ nguyên chữ của mẫu, chỉ đặt lại vị trí."""
    shape = shapes.find_shape(root, style.text_shape)
    if shape is not None and spec.textbox:
        shapes.set_geometry(shape, spec.textbox)


def _move_lines(root: etree._Element, spec: SlideSpec) -> None:
    """Đường trang trí đi cùng khối chữ; cùng thứ tự với lúc phân tích template."""
    connectors = [c for c in root.findall(".//p:cxnSp", NS) if shapes.geometry(c)]
    for connector, rect in zip(connectors, spec.lines, strict=False):
        shapes.set_geometry(connector, rect)


def _fill(root: etree._Element, name: str, paragraphs: list[Paragraph], rect) -> None:
    shape = shapes.find_shape(root, name)
    if shape is None:
        raise PackageError(f"Slide mẫu không còn shape “{name}”. Hãy phân tích lại template.")
    shapes.set_paragraphs(shape, paragraphs)
    if rect:
        shapes.set_geometry(shape, rect)


def _fill_reference(root: etree._Element, style: RoleStyle, spec: SlideSpec) -> None:
    rectangle = shapes.find_shape(root, style.ref_rect_shape)
    if rectangle is not None and spec.ref_rect:
        shapes.set_geometry(rectangle, spec.ref_rect)
    ref = spec.ref_style
    label = Paragraph(text=spec.ref_label, size=ref.size, italic=ref.italic, color=ref.color)
    _fill(root, style.ref_text_shape, [label], spec.ref_textbox)


def _add_textbox(
    root: etree._Element, donor_root: etree._Element, donor: RoleStyle, spec: SlideSpec
) -> None:
    shape = shapes.find_shape(donor_root, donor.text_shape)
    if shape is None:
        raise PackageError("Không tìm thấy textbox mẫu cho slide bìa.")
    shape = deepcopy(shape)
    shapes.strip_creation_ids(shape)
    props = shape.find(".//p:cNvPr", NS)
    shape_id = shapes.next_shape_id(root)
    props.set("id", str(shape_id))
    props.set("name", f"TextBox {shape_id}")
    shapes.set_paragraphs(shape, spec.paragraphs)
    shapes.set_geometry(shape, spec.textbox)
    root.find("p:cSld/p:spTree", NS).append(shape)


def _write_rels(package: OoxmlPackage, part: str, source: _SourceSlide, *, keep_notes: bool):
    path = rels_path(part)
    package.parts[path] = source.rels
    root = package.xml(path)
    notes = [r for r in root.findall(qn("rel:Relationship")) if r.get("Type") == REL_NOTES]
    if not notes:
        return
    if not keep_notes:
        for relationship in notes:
            root.remove(relationship)
        package.write_xml(path, root)
        return
    # Ghi chú của bìa phải trỏ ngược về tên slide mới.
    for _, kind, notes_part in package.targets(part):
        if kind != REL_NOTES or rels_path(notes_part) not in package.parts:
            continue
        notes_rels = package.xml(rels_path(notes_part))
        for relationship in notes_rels.findall(qn("rel:Relationship")):
            if relationship.get("Type") == REL_SLIDE:
                relationship.set("Target", f"../slides/{part.rsplit('/', 1)[1]}")
        package.write_xml(rels_path(notes_part), notes_rels)


def _update_presentation(package: OoxmlPackage, slide_parts: list[str]) -> None:
    rels = package.xml(_PRESENTATION_RELS)
    for relationship in rels.findall(qn("rel:Relationship")):
        if relationship.get("Type") == REL_SLIDE:
            rels.remove(relationship)

    used = [r.get("Id") for r in rels]
    numbers = [int(m.group(1)) for rid in used if (m := re.fullmatch(r"rId(\d+)", rid))]
    base = max(_FIRST_REL_NUMBER, max(numbers, default=0) + 1)

    presentation = package.xml(PRESENTATION)
    slide_list = presentation.find("p:sldIdLst", NS)
    if slide_list is None:
        raise PackageError("Template không có danh sách slide.")
    for child in list(slide_list):
        slide_list.remove(child)

    for index, part in enumerate(slide_parts):
        rid = f"rId{base + index}"
        etree.SubElement(
            rels,
            qn("rel:Relationship"),
            Id=rid,
            Type=REL_SLIDE,
            Target=part.removeprefix("ppt/"),
        )
        entry = etree.SubElement(slide_list, qn("p:sldId"))
        entry.set("id", str(_FIRST_SLIDE_ID + index))
        entry.set(qn("r:id"), rid)

    _remove_stale_references(presentation)
    package.write_xml(_PRESENTATION_RELS, rels)
    package.write_xml(PRESENTATION, presentation)


def _remove_stale_references(presentation: etree._Element) -> None:
    """sectionLst và custShowLst tham chiếu id slide cũ -> PowerPoint báo lỗi."""
    for show_list in presentation.findall("p:custShowLst", NS):
        presentation.remove(show_list)
    extensions = presentation.find("p:extLst", NS)
    if extensions is None:
        return
    for extension in list(extensions):
        if any(etree.QName(e).localname == "sectionLst" for e in extension.iter(etree.Element)):
            extensions.remove(extension)
    if len(extensions) == 0:
        presentation.remove(extensions)


def _update_content_types(package: OoxmlPackage, slide_parts: list[str]) -> None:
    types = package.xml(CONTENT_TYPES)
    for override in types.findall(qn("ct:Override")):
        if override.get("PartName").startswith("/ppt/slides/"):
            types.remove(override)
    for part in slide_parts:
        etree.SubElement(
            types, qn("ct:Override"), PartName=f"/{part}", ContentType=SLIDE_CONTENT_TYPE
        )
    package.write_xml(CONTENT_TYPES, types)


def _update_app_properties(package: OoxmlPackage, slide_count: int) -> None:
    if _APP_XML not in package.parts:
        return
    root = package.xml(_APP_XML)
    for child in list(root):
        name = etree.QName(child).localname
        if name in ("HeadingPairs", "TitlesOfParts"):
            root.remove(child)
        elif name == "Slides":
            child.text = str(slide_count)
        elif name == "Notes":
            child.text = "1"
    package.write_xml(_APP_XML, root)
