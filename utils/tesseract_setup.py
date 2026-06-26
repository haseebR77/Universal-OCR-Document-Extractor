"""Locate Tesseract OCR on Windows and configure pytesseract."""

from __future__ import annotations

import os
import shutil
from pathlib import Path


WINDOWS_CANDIDATES = (
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    Path.home() / "AppData" / "Local" / "Programs" / "Tesseract-OCR" / "tesseract.exe",
)


def find_tesseract_executable() -> str | None:
    found = shutil.which("tesseract")
    if found:
        return found

    for candidate in WINDOWS_CANDIDATES:
        if candidate.is_file():
            return str(candidate)

    return None


def configure_tesseract() -> str | None:
    import pytesseract

    path = find_tesseract_executable()
    if path:
        pytesseract.pytesseract.tesseract_cmd = path
        tessdata = Path(path).parent / "tessdata"
        if tessdata.is_dir():
            os.environ.setdefault("TESSDATA_PREFIX", str(tessdata))
    return path


def tesseract_status() -> tuple[bool, str]:
    path = configure_tesseract()
    if not path:
        return False, (
            "Tesseract OCR is not installed.\n\n"
            "Install it with:\n"
            "  winget install UB-Mannheim.TesseractOCR\n\n"
            "Or download from:\n"
            "  https://github.com/UB-Mannheim/tesseract/wiki"
        )
    return True, path
