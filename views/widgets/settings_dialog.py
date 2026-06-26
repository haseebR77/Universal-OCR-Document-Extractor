"""Application settings dialog."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import AppSettings, SettingsManager
from core.ocr_engine import OCREngine


class SettingsDialog(QDialog):
    def __init__(self, settings_manager: SettingsManager, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(460)
        self._manager = settings_manager
        self._settings = AppSettings(
            ocr_engine=settings_manager.settings.ocr_engine,
            language=settings_manager.settings.language,
            use_gpu=settings_manager.settings.use_gpu,
            theme=settings_manager.settings.theme,
            confidence_threshold=settings_manager.settings.confidence_threshold,
            export_format=settings_manager.settings.export_format,
            save_location=settings_manager.settings.save_location,
            auto_save=settings_manager.settings.auto_save,
            recent_files_limit=settings_manager.settings.recent_files_limit,
        )
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        ocr_tab = QWidget()
        ocr_form = QFormLayout(ocr_tab)
        self._engine_combo = QComboBox()
        self._engine_combo.addItems(OCREngine.ENGINES)
        self._engine_combo.setCurrentText(self._settings.ocr_engine)
        ocr_form.addRow("OCR Engine:", self._engine_combo)

        self._lang_combo = QComboBox()
        self._lang_combo.addItems(["eng", "deu", "fra", "spa", "ara"])
        self._lang_combo.setCurrentText(self._settings.language)
        ocr_form.addRow("Language:", self._lang_combo)

        self._gpu_check = QCheckBox("Enable GPU acceleration")
        self._gpu_check.setChecked(self._settings.use_gpu)
        ocr_form.addRow("", self._gpu_check)

        self._confidence_spin = QDoubleSpinBox()
        self._confidence_spin.setRange(0.0, 1.0)
        self._confidence_spin.setSingleStep(0.05)
        self._confidence_spin.setValue(self._settings.confidence_threshold)
        ocr_form.addRow("Confidence Threshold:", self._confidence_spin)
        tabs.addTab(ocr_tab, "OCR")

        export_tab = QWidget()
        export_form = QFormLayout(export_tab)
        self._format_combo = QComboBox()
        self._format_combo.addItems(["TXT", "JSON", "CSV", "Excel", "PDF", "Searchable PDF"])
        self._format_combo.setCurrentText(self._settings.export_format)
        export_form.addRow("Default Format:", self._format_combo)

        path_row = QHBoxLayout()
        self._save_path = QLineEdit(self._settings.save_location)
        browse = QPushButton("Browse")
        browse.clicked.connect(self._browse_save)
        path_row.addWidget(self._save_path)
        path_row.addWidget(browse)
        export_form.addRow("Save Location:", path_row)

        self._auto_save = QCheckBox("Auto-save results after OCR")
        self._auto_save.setChecked(self._settings.auto_save)
        export_form.addRow("", self._auto_save)
        tabs.addTab(export_tab, "Export")

        general_tab = QWidget()
        general_form = QFormLayout(general_tab)
        self._theme_combo = QComboBox()
        self._theme_combo.addItems(["dark", "light"])
        self._theme_combo.setCurrentText(self._settings.theme)
        general_form.addRow("Theme:", self._theme_combo)

        self._recent_limit = QSpinBox()
        self._recent_limit.setRange(5, 50)
        self._recent_limit.setValue(self._settings.recent_files_limit)
        general_form.addRow("Recent Files Limit:", self._recent_limit)
        tabs.addTab(general_tab, "General")

        layout.addWidget(tabs)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse_save(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Save Location", self._save_path.text())
        if path:
            self._save_path.setText(path)

    def _save(self) -> None:
        s = self._manager.settings
        s.ocr_engine = self._engine_combo.currentText()
        s.language = self._lang_combo.currentText()
        s.use_gpu = self._gpu_check.isChecked()
        s.confidence_threshold = self._confidence_spin.value()
        s.export_format = self._format_combo.currentText()
        s.save_location = self._save_path.text()
        s.auto_save = self._auto_save.isChecked()
        s.theme = self._theme_combo.currentText()
        s.recent_files_limit = self._recent_limit.value()
        self._manager.save()
        self.accept()
