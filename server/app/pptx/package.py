"""Đọc / ghi gói OOXML (zip) trong bộ nhớ. Không đụng tới file gốc."""

import io
import posixpath
import zipfile

from lxml import etree

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
}
CONTENT_TYPES = "[Content_Types].xml"
PRESENTATION = "ppt/presentation.xml"
REL_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
REL_IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
REL_NOTES = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"
SLIDE_CONTENT_TYPE = "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"

_MAX_ENTRIES = 5000
_MAX_TOTAL_BYTES = 600 * 1024 * 1024


class PackageError(ValueError):
    pass


def qn(tag: str) -> str:
    """`p:sp` -> `{namespace}sp`."""
    prefix, name = tag.split(":")
    return f"{{{NS[prefix]}}}{name}"


def parse_xml(data: bytes) -> etree._Element:
    parser = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)
    return etree.fromstring(data, parser)


def serialize_xml(root: etree._Element) -> bytes:
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def rels_path(part: str) -> str:
    directory, name = posixpath.split(part)
    return posixpath.join(directory, "_rels", f"{name}.rels")


def resolve_target(source_part: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(source_part), target))


class OoxmlPackage:
    def __init__(self, parts: dict[str, bytes]):
        self.parts = parts

    @classmethod
    def open(cls, data: bytes) -> "OoxmlPackage":
        try:
            archive = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile as error:
            raise PackageError("File không phải .pptx hợp lệ.") from error
        entries = [i for i in archive.infolist() if not i.is_dir()]
        if len(entries) > _MAX_ENTRIES or sum(i.file_size for i in entries) > _MAX_TOTAL_BYTES:
            raise PackageError("File .pptx quá lớn.")
        package = cls({info.filename: archive.read(info) for info in entries})
        if CONTENT_TYPES not in package.parts or PRESENTATION not in package.parts:
            raise PackageError("File không phải bản trình chiếu PowerPoint.")
        return package

    def xml(self, part: str) -> etree._Element:
        try:
            return parse_xml(self.parts[part])
        except KeyError as error:
            raise PackageError(f"Thiếu thành phần {part} trong file.") from error

    def write_xml(self, part: str, root: etree._Element) -> None:
        self.parts[part] = serialize_xml(root)

    def relationships(self, part: str) -> list[etree._Element]:
        path = rels_path(part) if part else "_rels/.rels"
        if path not in self.parts:
            return []
        return list(self.xml(path).findall(qn("rel:Relationship")))

    def targets(self, part: str) -> list[tuple[str, str, str]]:
        """[(rId, type, part đích)] cho các quan hệ nội bộ."""
        return [
            (r.get("Id"), r.get("Type"), resolve_target(part, r.get("Target")))
            for r in self.relationships(part)
            if r.get("TargetMode") != "External"
        ]

    def slide_parts(self) -> list[str]:
        """Danh sách slide theo đúng thứ tự trình chiếu."""
        by_id = {rid: target for rid, _, target in self.targets(PRESENTATION)}
        ids = self.xml(PRESENTATION).findall("p:sldIdLst/p:sldId", NS)
        return [by_id[s.get(qn("r:id"))] for s in ids]

    def reachable_parts(self) -> set[str]:
        seen: set[str] = set()
        stack = [target for _, _, target in self.targets("")]
        while stack:
            part = stack.pop()
            if part in seen or part not in self.parts:
                continue
            seen.add(part)
            stack.extend(target for _, _, target in self.targets(part))
        return seen

    def prune_orphans(self) -> None:
        """Xóa slide / media / rels không còn được tham chiếu."""
        keep = self.reachable_parts()
        keep |= {rels_path(part) for part in keep}
        keep |= {CONTENT_TYPES, "_rels/.rels"}
        self.parts = {name: data for name, data in self.parts.items() if name in keep}

        types = self.xml(CONTENT_TYPES)
        for override in types.findall(qn("ct:Override")):
            if override.get("PartName").lstrip("/") not in self.parts:
                types.remove(override)
        self.write_xml(CONTENT_TYPES, types)

    def to_bytes(self) -> bytes:
        """`[Content_Types].xml` là entry đầu tiên, không ghi entry thư mục."""
        buffer = io.BytesIO()
        names = [CONTENT_TYPES, *sorted(n for n in self.parts if n != CONTENT_TYPES)]
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            for name in names:
                archive.writestr(name, self.parts[name])
        return buffer.getvalue()
