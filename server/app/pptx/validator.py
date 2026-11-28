"""Kiểm tra cấu trúc OOXML của file đã dựng (spec mục 3.9)."""

import io
import posixpath
import zipfile

from lxml import etree
from pptx import Presentation

from app.pptx.package import (
    CONTENT_TYPES,
    NS,
    PRESENTATION,
    OoxmlPackage,
    PackageError,
    parse_xml,
    qn,
    resolve_target,
)


def validate_package(data: bytes) -> list[str]:
    """Trả về danh sách lỗi; rỗng nghĩa là file đạt."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = archive.namelist()
        package = OoxmlPackage.open(data)
    except (zipfile.BadZipFile, PackageError) as error:
        return [str(error)]

    problems: list[str] = []
    if names[0] != CONTENT_TYPES:
        problems.append("[Content_Types].xml không phải entry đầu tiên.")
    if any(n.endswith("/") for n in names):
        problems.append("Zip chứa entry thư mục.")

    for name, content in package.parts.items():
        if name.endswith((".xml", ".rels")):
            try:
                parse_xml(content)
            except etree.XMLSyntaxError as error:
                problems.append(f"XML lỗi ở {name}: {error}")
    if problems:
        return problems

    problems += _check_content_types(package)
    problems += _check_relationships(package)
    problems += _check_slide_ids(package)

    try:  # chỉ mở để đọc
        Presentation(io.BytesIO(data))
    except Exception as error:  # noqa: BLE001 - thư viện ném nhiều kiểu lỗi
        problems.append(f"Không mở được bằng thư viện đọc pptx: {error}")
    return problems


def _check_content_types(package: OoxmlPackage) -> list[str]:
    types = package.xml(CONTENT_TYPES)
    defaults = {d.get("Extension").lower() for d in types.findall(qn("ct:Default"))}
    overrides = {o.get("PartName").lstrip("/") for o in types.findall(qn("ct:Override"))}
    problems = [
        f"Override trỏ tới part không tồn tại: {p}" for p in overrides - package.parts.keys()
    ]
    for name in package.parts:
        extension = posixpath.basename(name).rsplit(".", 1)[-1].lower()
        if name != CONTENT_TYPES and name not in overrides and extension not in defaults:
            problems.append(f"Thiếu content type cho {name}")
    return problems


def _check_relationships(package: OoxmlPackage) -> list[str]:
    problems = []
    for name in package.parts:
        if not name.endswith(".rels"):
            continue
        directory = posixpath.dirname(posixpath.dirname(name))
        source = posixpath.join(directory, posixpath.basename(name).removesuffix(".rels"))
        for relationship in package.xml(name):
            if relationship.get("TargetMode") == "External":
                continue
            target = resolve_target(source, relationship.get("Target"))
            if target not in package.parts:
                problems.append(f"{name}: quan hệ trỏ tới part không tồn tại ({target})")
    return problems


def _check_slide_ids(package: OoxmlPackage) -> list[str]:
    ids = [int(e.get("id")) for e in package.xml(PRESENTATION).findall("p:sldIdLst/p:sldId", NS)]
    problems = []
    if len(ids) != len(set(ids)) or any(i < 256 for i in ids):
        problems.append("sldId trùng hoặc nhỏ hơn 256.")
    return problems
