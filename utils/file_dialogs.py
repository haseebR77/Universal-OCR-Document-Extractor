"""Reliable file dialogs that stay visible on Windows."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QStandardPaths
from PyQt6.QtWidgets import QFileDialog, QWidget


def _default_dir(location: QStandardPaths.StandardLocation, fallback: str) -> str:
    path = QStandardPaths.writableLocation(location)
    if path and Path(path).exists():
        return path
    fallback_path = Path(fallback)
    if fallback_path.exists():
        return str(fallback_path)
    return str(Path.home())


def pick_image(parent: QWidget) -> str:
    parent.raise_()
    parent.activateWindow()

    start_dir = _default_dir(
        QStandardPaths.StandardLocation.PicturesLocation,
        str(Path.home() / "Desktop"),
    )
    filters = "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.tif *.webp *.gif *.jfif);;All Files (*.*)"

    dialog = QFileDialog(parent, "Open Image", start_dir, filters)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)

    if dialog.exec():
        files = dialog.selectedFiles()
        return files[0] if files else ""
    return ""


def pick_pdf(parent: QWidget) -> str:
    parent.raise_()
    parent.activateWindow()

    start_dir = _default_dir(
        QStandardPaths.StandardLocation.DocumentsLocation,
        str(Path.home() / "Desktop"),
    )

    dialog = QFileDialog(parent, "Open PDF", start_dir, "PDF Files (*.pdf);;All Files (*.*)")
    dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)

    if dialog.exec():
        files = dialog.selectedFiles()
        return files[0] if files else ""
    return ""


def pick_images_batch(parent: QWidget) -> list[str]:
    parent.raise_()
    parent.activateWindow()

    start_dir = _default_dir(
        QStandardPaths.StandardLocation.PicturesLocation,
        str(Path.home() / "Desktop"),
    )
    filters = "Images (*.png *.jpg *.jpeg *.bmp *.tiff);;PDF (*.pdf);;All Files (*.*)"

    dialog = QFileDialog(parent, "Batch Processing", start_dir, filters)
    dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)

    if dialog.exec():
        return dialog.selectedFiles()
    return []
