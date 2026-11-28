"""Render kiểm tra: LibreOffice → PDF → PNG → lưới thumbnail 4×5 có đánh số."""

import io
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.domain.measure import DEFAULT_FONT_PATH

_COLUMNS, _ROWS = 4, 5
_GAP = 8
_DPI = 40
_TIMEOUT = 600


class RenderError(RuntimeError):
    pass


class LibreOfficeRenderer:
    def _soffice(self) -> str | None:
        mac = "/Applications/LibreOffice.app/Contents/MacOS/soffice"
        return shutil.which("soffice") or (mac if Path(mac).exists() else None)

    def available(self) -> bool:
        return bool(self._soffice() and shutil.which("pdftoppm"))

    def render_grids(self, deck: bytes) -> list[bytes]:
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            source = work / "deck.pptx"
            source.write_bytes(deck)
            self._run(
                [
                    self._soffice(),
                    f"-env:UserInstallation={(work / 'profile').as_uri()}",
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(work),
                    str(source),
                ]
            )
            self._run(["pdftoppm", "-r", str(_DPI), "-png", "deck.pdf", "page"], cwd=work)
            pages = sorted(work.glob("page-*.png"), key=lambda p: int(p.stem.split("-")[1]))
            if not pages:
                raise RenderError("Không tạo được ảnh xem trước.")
            return compose_grids(pages)

    @staticmethod
    def _run(command: list[str], cwd: Path | None = None) -> None:
        try:
            subprocess.run(command, cwd=cwd, check=True, capture_output=True, timeout=_TIMEOUT)
        except (subprocess.SubprocessError, OSError) as error:
            raise RenderError(f"Render thất bại: {error}") from error


def compose_grids(pages: list[Path]) -> list[bytes]:
    per_grid = _COLUMNS * _ROWS
    font = ImageFont.truetype(str(DEFAULT_FONT_PATH), 16)
    grids = []
    for first in range(0, len(pages), per_grid):
        images = [Image.open(p).convert("RGB") for p in pages[first : first + per_grid]]
        width, height = images[0].size
        rows = (len(images) + _COLUMNS - 1) // _COLUMNS
        sheet = Image.new(
            "RGB",
            (_COLUMNS * (width + _GAP) + _GAP, rows * (height + _GAP) + _GAP),
            "#888888",
        )
        draw = ImageDraw.Draw(sheet)
        for offset, image in enumerate(images):
            x = _GAP + (offset % _COLUMNS) * (width + _GAP)
            y = _GAP + (offset // _COLUMNS) * (height + _GAP)
            sheet.paste(image, (x, y))
            label = str(first + offset + 1)
            draw.rectangle((x, y, x + 12 + 10 * len(label), y + 22), fill="#ffd520")
            draw.text((x + 5, y + 2), label, font=font, fill="black")
        buffer = io.BytesIO()
        sheet.save(buffer, "PNG", optimize=True)
        grids.append(buffer.getvalue())
    return grids
