"""Main view model coordinating UI and business logic."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from config.settings import SettingsManager
from core.camera_manager import CameraManager
from core.export_manager import ExportManager
from core.image_processor import ImageProcessor, PreprocessParams
from core.ocr_engine import OCREngine
from models.ocr_result import OCRResult
from utils.logger import setup_logging
from workers.ocr_worker import OCRWorker


class MainViewModel(QObject):
    image_loaded = pyqtSignal(object)
    ocr_started = pyqtSignal()
    ocr_finished = pyqtSignal(object)
    ocr_progress = pyqtSignal(int)
    ocr_log = pyqtSignal(str)
    ocr_error = pyqtSignal(str)
    ocr_cancelled = pyqtSignal()
    status_changed = pyqtSignal(str)
    preview_updated = pyqtSignal(object)

    def __init__(self) -> None:
        super().__init__()
        self.logger = setup_logging()
        self.settings_manager = SettingsManager()
        self.image_processor = ImageProcessor()
        self.ocr_engine = OCREngine()
        self.camera_manager = CameraManager()
        self.export_manager = ExportManager()

        self._source_image: np.ndarray | None = None
        self._display_image: np.ndarray | None = None
        self._ocr_result: OCRResult | None = None
        self._preprocess_params = PreprocessParams()
        self._worker: OCRWorker | None = None
        self._current_path: str = ""

        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(120)
        self._preview_timer.timeout.connect(self._apply_preview)

        self._apply_settings()

    def _apply_settings(self) -> None:
        s = self.settings_manager.settings
        self.ocr_engine.configure(s.ocr_engine, s.language, s.use_gpu)
        self._preprocess_params = PreprocessParams(
            brightness=s.preprocessing.brightness,
            contrast=s.preprocessing.contrast,
            sharpness=s.preprocessing.sharpness,
            noise_reduction=s.preprocessing.noise_reduction,
            threshold=s.preprocessing.threshold,
            gamma=s.preprocessing.gamma,
            rotation=s.preprocessing.rotation,
            perspective=s.preprocessing.perspective,
        )

    def reload_settings(self) -> None:
        self._apply_settings()

    @property
    def current_image(self) -> np.ndarray | None:
        return self._display_image

    @property
    def source_image(self) -> np.ndarray | None:
        return self._source_image

    @property
    def ocr_result(self) -> OCRResult | None:
        return self._ocr_result

    @property
    def current_path(self) -> str:
        return self._current_path

    @property
    def is_processing(self) -> bool:
        return self._worker is not None and self._worker.isRunning()

    def load_image(self, path: str) -> bool:
        path = str(Path(path))
        image = self.image_processor.load_image(path)
        if image is None:
            self.ocr_error.emit(
                f"Could not open image.\n\nFile: {path}\n\n"
                "Supported: PNG, JPG, JPEG, BMP, TIFF, WEBP, GIF"
            )
            return False

        self._source_image = image
        self._display_image = image.copy()
        self._ocr_result = None
        self._current_path = path
        self._preprocess_params = PreprocessParams()
        self.settings_manager.add_recent_file(path)
        self.status_changed.emit(f"Loaded: {Path(path).name}")
        self.image_loaded.emit(self._display_image)
        return True

    def load_pdf(self, path: str) -> bool:
        path = str(Path(path))
        image = self.image_processor.load_pdf_first_page(path)
        if image is None:
            self.ocr_error.emit(f"Could not open PDF.\n\nFile: {path}")
            return False

        self._source_image = image
        self._display_image = image.copy()
        self._ocr_result = None
        self._current_path = path
        self._preprocess_params = PreprocessParams()
        self.settings_manager.add_recent_file(path)
        self.status_changed.emit(f"Loaded PDF: {Path(path).name}")
        self.image_loaded.emit(self._display_image)
        return True

    def set_camera_frame(self, frame: np.ndarray) -> None:
        self._source_image = frame
        self._display_image = frame.copy()
        self._current_path = ""
        self._preprocess_params = PreprocessParams()
        self.image_loaded.emit(self._display_image)

    def set_preprocess_params(self, params: PreprocessParams) -> None:
        self._preprocess_params = params
        self._preview_timer.start()

    def apply_preprocess_now(self) -> None:
        self._preview_timer.stop()
        self._apply_preview()

    def _apply_preview(self) -> None:
        if self._source_image is None:
            return
        processed, _ = self.image_processor.apply(self._source_image, self._preprocess_params)
        self._display_image = processed
        self.preview_updated.emit(processed)

    def reset_preprocessing(self) -> None:
        self._preprocess_params = PreprocessParams()
        self._apply_preview()

    def run_ocr(self) -> None:
        if self._display_image is None:
            self.ocr_error.emit("No image loaded.")
            return
        if self.is_processing:
            return

        self.ocr_started.emit()
        self.status_changed.emit("Running OCR...")

        threshold = self.settings_manager.settings.confidence_threshold
        self._worker = OCRWorker(
            self._display_image.copy(),
            self.ocr_engine,
            self._preprocess_params,
            threshold,
        )
        self._worker.progress.connect(self.ocr_progress.emit)
        self._worker.log_message.connect(self.ocr_log.emit)
        self._worker.finished.connect(self._on_ocr_finished)
        self._worker.error.connect(self._on_ocr_error)
        self._worker.cancelled.connect(self._on_ocr_cancelled)
        self._worker.start()

    def stop_ocr(self) -> None:
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self.status_changed.emit("Cancelling OCR...")

    def _on_ocr_cancelled(self) -> None:
        self.status_changed.emit("OCR cancelled.")
        self.ocr_cancelled.emit()

    def _on_ocr_finished(self, result: OCRResult) -> None:
        self._ocr_result = result
        self.ocr_finished.emit(result)
        self.status_changed.emit("OCR complete.")

        if self.settings_manager.settings.auto_save:
            self._auto_export(result)

    def _on_ocr_error(self, message: str) -> None:
        self.logger.error(message)
        self.ocr_error.emit(message)
        self.status_changed.emit("OCR failed.")

    def _auto_export(self, result: OCRResult) -> None:
        s = self.settings_manager.settings
        export_dir = Path(s.save_location)
        export_dir.mkdir(parents=True, exist_ok=True)
        stem = Path(self._current_path).stem if self._current_path else "capture"
        ext_map = {"TXT": ".txt", "JSON": ".json", "CSV": ".csv", "EXCEL": ".xlsx", "PDF": ".pdf", "SEARCHABLE PDF": ".pdf"}
        ext = ext_map.get(s.export_format.upper(), ".json")
        path = str(export_dir / f"{stem}_ocr{ext}")
        try:
            self.export_manager.export(result, path, s.export_format)
            self.ocr_log.emit(f"Auto-saved to {path}")
        except Exception as exc:
            self.logger.error("Auto-export failed: %s", exc)

    def get_device_label(self) -> str:
        s = self.settings_manager.settings
        if s.use_gpu and s.ocr_engine == "EasyOCR":
            return "GPU"
        return "CPU"
