"""Main application window."""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from config.settings import APP_NAME, APP_VERSION
from utils.file_dialogs import pick_image, pick_images_batch, pick_pdf
from utils.notifications import NotificationManager
from viewmodels.main_viewmodel import MainViewModel
from views.widgets.analysis_panel import AnalysisPanel
from views.widgets.camera_view import CameraPanel
from views.widgets.export_dialog import ExportDialog
from views.widgets.image_viewer import ImageViewer
from views.widgets.preprocessing_controls import PreprocessingPanel
from views.widgets.settings_dialog import SettingsDialog
from views.widgets.sidebar import SidebarPanel
from views.widgets.status_bar import StatusBarPanel
from views.widgets.table_viewer import TableViewer
from views.widgets.toolbar import MainToolBar


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.view_model = MainViewModel()
        self.notifications = NotificationManager(self)
        self._camera_panel: CameraPanel | None = None
        self._camera_dock: QDockWidget | None = None

        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setMinimumSize(1280, 800)
        self.resize(1440, 900)

        self._load_theme()
        self._build_toolbar()
        self._build_central()
        self._build_menu()
        self._build_docks()
        self._build_status_bar()
        self._connect_signals()

        s = self.view_model.settings_manager.settings
        self._status_bar.set_engine(s.ocr_engine)
        self._status_bar.set_device(self.view_model.get_device_label())
        self._status_bar.set_status("Ready — open an image to begin (Ctrl+O)")

        QTimer.singleShot(400, self._show_startup_hint)

    def _load_theme(self) -> None:
        theme_path = Path(__file__).parent / "styles" / "theme.qss"
        if theme_path.exists():
            self.setStyleSheet(theme_path.read_text(encoding="utf-8"))

    def _build_menu(self) -> None:
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")
        file_menu.addAction(self._toolbar.get_action("open"))
        pdf_action = QAction("Open &PDF...", self)
        pdf_action.setShortcut(QKeySequence("Ctrl+Shift+O"))
        pdf_action.triggered.connect(self._open_pdf)
        file_menu.addAction(pdf_action)
        file_menu.addAction(self._toolbar.get_action("save"))
        file_menu.addAction(self._toolbar.get_action("export"))
        file_menu.addSeparator()
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence("Ctrl+Q"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        ocr_menu = menubar.addMenu("&OCR")
        ocr_menu.addAction(self._toolbar.get_action("run_ocr"))
        ocr_menu.addAction(self._toolbar.get_action("stop_ocr"))

        view_menu = menubar.addMenu("&View")
        for label, slot in [
            ("Zoom &In", self._image_viewer.zoom_in),
            ("Zoom &Out", self._image_viewer.zoom_out),
            ("&Fit to Screen", self._image_viewer.fit_to_screen),
            ("&Rotate 90°", self._image_viewer.rotate_clockwise),
        ]:
            action = QAction(label, self)
            action.triggered.connect(slot)
            view_menu.addAction(action)

        tools_menu = menubar.addMenu("&Tools")
        tools_menu.addAction(self._toolbar.get_action("settings"))

        help_menu = menubar.addMenu("&Help")
        help_menu.addAction(self._toolbar.get_action("help"))

    def _build_toolbar(self) -> None:
        self._toolbar = MainToolBar(self)
        self.addToolBar(self._toolbar)
        for action in self._toolbar.actions():
            if not action.isSeparator():
                self.addAction(action)

    def _build_central(self) -> None:
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self._sidebar = SidebarPanel(self.view_model.settings_manager)
        splitter.addWidget(self._sidebar)

        center_widget = QWidget()
        center_layout = QVBoxLayout(center_widget)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)

        self._image_viewer = ImageViewer()
        center_layout.addWidget(self._image_viewer, stretch=1)

        self._preprocess_panel = PreprocessingPanel()
        self._preprocess_panel.setMaximumHeight(220)
        self._preprocess_panel.setVisible(False)
        center_layout.addWidget(self._preprocess_panel)

        splitter.addWidget(center_widget)

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        self._analysis_panel = AnalysisPanel()
        self._table_viewer = TableViewer()
        right_splitter.addWidget(self._analysis_panel)
        right_splitter.addWidget(self._table_viewer)
        right_splitter.setSizes([400, 200])

        splitter.addWidget(right_splitter)
        splitter.setSizes([200, 700, 320])

        layout.addWidget(splitter)
        self.setCentralWidget(central)

    def _build_docks(self) -> None:
        self._camera_dock = QDockWidget("Camera", self)
        self._camera_dock.setAllowedAreas(
            Qt.DockWidgetArea.BottomDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        self._camera_dock.setVisible(False)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._camera_dock)

    def _build_status_bar(self) -> None:
        self._status_bar = StatusBarPanel(self)
        self.setStatusBar(self._status_bar)

        self._progress = QProgressBar()
        self._progress.setMaximumWidth(150)
        self._progress.setVisible(False)
        self._status_bar.addPermanentWidget(self._progress)

    def _connect_signals(self) -> None:
        vm = self.view_model

        self._sidebar.action_triggered.connect(self._on_sidebar_action)
        self._toolbar.action_triggered.connect(self._on_toolbar_action)
        self._preprocess_panel.params_changed.connect(vm.set_preprocess_params)

        vm.image_loaded.connect(self._on_image_loaded)
        vm.preview_updated.connect(self._on_preview_updated)
        vm.ocr_started.connect(self._on_ocr_started)
        vm.ocr_finished.connect(self._on_ocr_finished)
        vm.ocr_progress.connect(self._progress.setValue)
        vm.ocr_log.connect(self._analysis_panel.append_log)
        vm.ocr_error.connect(self._on_error)
        vm.ocr_cancelled.connect(self._on_ocr_cancelled)
        vm.status_changed.connect(self._status_bar.set_status)

        self._image_viewer.mouse_moved.connect(
            lambda x, y: self._status_bar.set_mouse_position(x, y)
        )
        self._image_viewer.zoom_changed.connect(self._status_bar.set_zoom)
        self._image_viewer.block_clicked.connect(self._on_block_clicked)
        self._image_viewer.block_hovered.connect(self._on_block_hovered)

        self._image_viewer.file_dropped.connect(self._open_dropped_file)

        self._analysis_panel.block_selected.connect(self._on_block_clicked)
        self._analysis_panel.block_hovered.connect(self._on_block_hovered)

    def _show_startup_hint(self) -> None:
        if self.view_model.current_image is None:
            self.notifications.show(
                "Welcome! Open an image (Ctrl+O), then press F5 to run OCR.",
                "info",
            )

    def _open_dropped_file(self, path: str) -> None:
        path = str(Path(path))
        lower = path.lower()
        if lower.endswith(".pdf"):
            ok = self.view_model.load_pdf(path)
        elif lower.endswith((".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".webp", ".gif", ".jfif")):
            ok = self.view_model.load_image(path)
        else:
            QMessageBox.warning(
                self,
                "Unsupported File",
                f"This file type is not supported:\n{path}\n\nUse PNG, JPG, BMP, TIFF, WEBP, or PDF.",
            )
            return
        if ok:
            self._preprocess_panel.reset(emit=False)
            self.notifications.show("File loaded", "success")
            self._sidebar.refresh_recent_files()
        else:
            QMessageBox.warning(self, "Load Failed", f"Could not load:\n{path}")

    def _on_sidebar_action(self, action_id: str) -> None:
        if action_id == "upload_image":
            self._open_image()
        elif action_id == "upload_pdf":
            self._open_pdf()
        elif action_id == "camera":
            self._open_camera()
        elif action_id == "settings":
            self._open_settings()
        elif action_id == "about":
            self._show_about()
        elif action_id == "export" or action_id == "saved":
            self._export()
        elif action_id.startswith("open_file:"):
            path = action_id.split(":", 1)[1]
            if path.lower().endswith(".pdf"):
                self.view_model.load_pdf(path)
            else:
                self.view_model.load_image(path)
        elif action_id == "recent":
            self._sidebar.refresh_recent_files()
        elif action_id == "batch":
            self._batch_process()
        elif action_id == "history":
            self.notifications.show("OCR history available in ~/.universal_ocr/history", "info")
        elif action_id == "project":
            self.notifications.show("Project Explorer — open files from sidebar or File menu", "info")

    def _on_toolbar_action(self, action_id: str) -> None:
        handlers = {
            "open": self._open_image,
            "save": self._export,
            "camera": self._open_camera,
            "run_ocr": self.view_model.run_ocr,
            "stop_ocr": self.view_model.stop_ocr,
            "preprocess": self._toggle_preprocess,
            "export": self._export,
            "reset": self._reset,
            "settings": self._open_settings,
            "help": self._show_about,
        }
        handler = handlers.get(action_id)
        if handler:
            handler()

    def _open_image(self) -> None:
        path = pick_image(self)
        if not path:
            return
        if self.view_model.load_image(path):
            self._preprocess_panel.reset(emit=False)
            self.notifications.show("Image loaded", "success")
            self._sidebar.refresh_recent_files()
        else:
            QMessageBox.warning(self, "Open Image Failed", f"Could not load:\n{path}")

    def _open_pdf(self) -> None:
        path = pick_pdf(self)
        if not path:
            return
        if self.view_model.load_pdf(path):
            self._preprocess_panel.reset(emit=False)
            self.notifications.show("PDF loaded", "success")
            self._sidebar.refresh_recent_files()
        else:
            QMessageBox.warning(self, "Open PDF Failed", f"Could not load:\n{path}")

    def _open_camera(self) -> None:
        if self._camera_panel is None:
            self._camera_panel = CameraPanel(self.view_model.camera_manager, self)
            self._camera_panel.snapshot_captured.connect(self.view_model.set_camera_frame)
            self._camera_panel.closed.connect(self._close_camera)
            if self._camera_dock:
                self._camera_dock.setWidget(self._camera_panel)

        if self._camera_panel.start():
            if self._camera_dock:
                self._camera_dock.setVisible(True)
            self.notifications.show("Camera connected", "success")
        else:
            self.notifications.show("Failed to open camera", "error")

    def _close_camera(self) -> None:
        if self._camera_dock:
            self._camera_dock.setVisible(False)

    def _export(self) -> None:
        result = self.view_model.ocr_result
        if result is None:
            self.notifications.show("No OCR results to export. Run OCR first.", "warning")
            return
        s = self.view_model.settings_manager.settings
        dialog = ExportDialog(result, s.save_location, s.export_format, self)
        if dialog.exec():
            self.notifications.show("Export finished", "success")

    def _open_settings(self) -> None:
        dialog = SettingsDialog(self.view_model.settings_manager, self)
        if dialog.exec():
            self.view_model.reload_settings()
            s = self.view_model.settings_manager.settings
            self._status_bar.set_engine(s.ocr_engine)
            self._status_bar.set_device(self.view_model.get_device_label())

    def _reset(self) -> None:
        self._preprocess_panel.reset()
        self.view_model.reset_preprocessing()
        if self.view_model.source_image is not None:
            self._image_viewer.set_image(self.view_model.source_image)

    def _batch_process(self) -> None:
        paths = pick_images_batch(self)
        if not paths:
            return
        self.notifications.show(f"Batch: {len(paths)} files queued — processing first file", "info")
        path = paths[0]
        if path.lower().endswith(".pdf"):
            self.view_model.load_pdf(path)
        else:
            self.view_model.load_image(path)

    def _on_image_loaded(self, image) -> None:
        self._image_viewer.set_image(image)
        w, h = self._image_viewer.image_resolution
        self._status_bar.set_resolution(w, h)
        self._status_bar.set_status("Image loaded — press F5 to run OCR")

    def _on_preview_updated(self, image) -> None:
        self._image_viewer.update_image(image)

    def _toggle_preprocess(self) -> None:
        visible = not self._preprocess_panel.isVisible()
        self._preprocess_panel.setVisible(visible)
        if visible and self.view_model.source_image is not None:
            self.view_model.apply_preprocess_now()

    def _on_ocr_cancelled(self) -> None:
        self._toolbar.set_ocr_running(False)
        self._progress.setVisible(False)

    def _on_ocr_started(self) -> None:
        self._toolbar.set_ocr_running(True)
        self._progress.setVisible(True)
        self._progress.setValue(0)
        self._status_bar.set_status("Processing...")

    def _on_ocr_finished(self, result) -> None:
        self._toolbar.set_ocr_running(False)
        self._progress.setVisible(False)
        self._analysis_panel.set_result(result)
        self._image_viewer.set_ocr_result(result)
        self._table_viewer.set_tables(result.tables)
        self._status_bar.set_processing_time(result.statistics.ocr_time_ms)
        self._status_bar.set_confidence(result.statistics.average_confidence)
        self.notifications.show("OCR complete", "success")

    def _on_error(self, message: str) -> None:
        self._toolbar.set_ocr_running(False)
        self._progress.setVisible(False)
        self.notifications.show(message, "error")
        if "Could not open" in message or "Failed to load" in message or "not installed" in message.lower():
            QMessageBox.warning(self, "Error", message)

    def _on_block_clicked(self, index: int) -> None:
        self._image_viewer.highlight_block(index)
        self._analysis_panel.highlight_block(index)

    def _on_block_hovered(self, index: int) -> None:
        self._image_viewer.highlight_block(index)

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            f"About {APP_NAME}",
            f"<b>{APP_NAME}</b> v{APP_VERSION}<br><br>"
            "Professional OCR document extraction tool.<br>"
            "Supports Tesseract and EasyOCR engines.",
        )

    def closeEvent(self, event) -> None:
        if self._camera_panel:
            self._camera_panel.stop()
        if self.view_model.is_processing:
            self.view_model.stop_ocr()
        event.accept()
