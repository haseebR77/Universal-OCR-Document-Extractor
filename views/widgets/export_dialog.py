"""Export dialog with format selection and progress."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from core.export_manager import ExportManager
from models.ocr_result import OCRResult


class ExportWorker(QThread):
    finished = pyqtSignal()
    error = pyqtSignal(str)
    progress = pyqtSignal(int)

    def __init__(self, manager: ExportManager, result: OCRResult, path: str, fmt: str) -> None:
        super().__init__()
        self._manager = manager
        self._result = result
        self._path = path
        self._fmt = fmt

    def run(self) -> None:
        try:
            self._manager.export(
                self._result,
                self._path,
                self._fmt,
                progress_callback=self.progress.emit,
            )
            self.finished.emit()
        except Exception as exc:
            self.error.emit(str(exc))


class ExportDialog(QDialog):
    def __init__(
        self,
        result: OCRResult,
        default_dir: str,
        default_format: str = "JSON",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export Results")
        self.setMinimumWidth(420)
        self._result = result
        self._manager = ExportManager()
        self._worker: ExportWorker | None = None
        self._build_ui(default_dir, default_format)

    def _build_ui(self, default_dir: str, default_format: str) -> None:
        layout = QVBoxLayout(self)

        form = QFormLayout()
        self._format_combo = QComboBox()
        self._format_combo.addItems(ExportManager.FORMATS)
        idx = self._format_combo.findText(default_format.upper())
        if idx >= 0:
            self._format_combo.setCurrentIndex(idx)
        form.addRow("Format:", self._format_combo)

        path_row = QHBoxLayout()
        self._path_edit = QLineEdit(default_dir)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        path_row.addWidget(self._path_edit)
        path_row.addWidget(browse_btn)
        form.addRow("Location:", path_row)

        layout.addLayout(form)

        self._progress = QProgressBar()
        self._progress.setVisible(False)
        layout.addWidget(self._progress)

        self._status = QLabel("")
        self._status.setStyleSheet("color: #9AA0A6;")
        layout.addWidget(self._status)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._start_export)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        fmt = self._format_combo.currentText().lower()
        ext_map = {
            "txt": "Text (*.txt)",
            "json": "JSON (*.json)",
            "csv": "CSV (*.csv)",
            "excel": "Excel (*.xlsx)",
            "pdf": "PDF (*.pdf)",
            "searchable pdf": "PDF (*.pdf)",
        }
        filter_str = ext_map.get(fmt, "All Files (*)")
        path, _ = QFileDialog.getSaveFileName(self, "Export Location", self._path_edit.text(), filter_str)
        if path:
            self._path_edit.setText(path)

    def _start_export(self) -> None:
        path = self._path_edit.text().strip()
        if not path:
            self._status.setText("Please select an export location.")
            return

        fmt = self._format_combo.currentText()
        if not Path(path).suffix:
            ext_map = {"TXT": ".txt", "JSON": ".json", "CSV": ".csv", "EXCEL": ".xlsx", "PDF": ".pdf", "SEARCHABLE PDF": ".pdf"}
            path += ext_map.get(fmt.upper(), ".txt")
            self._path_edit.setText(path)

        self._progress.setVisible(True)
        self._progress.setValue(0)
        self._status.setText("Exporting...")

        self._worker = ExportWorker(self._manager, self._result, path, fmt)
        self._worker.progress.connect(self._progress.setValue)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_finished(self) -> None:
        self._status.setText("Export complete.")
        self._progress.setValue(100)
        self.accept()

    def _on_error(self, message: str) -> None:
        self._status.setText(f"Error: {message}")
        self._progress.setVisible(False)
