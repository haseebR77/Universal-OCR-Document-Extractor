"""Left sidebar navigation panel."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QFrame,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from config.settings import SettingsManager


class SidebarPanel(QFrame):
    action_triggered = pyqtSignal(str)

    ACTIONS = [
        ("project", "Project Explorer"),
        ("recent", "Recent Files"),
        ("upload_image", "Upload Image"),
        ("upload_pdf", "Upload PDF"),
        ("camera", "Open Camera"),
        ("batch", "Batch Processing"),
        ("history", "OCR History"),
        ("saved", "Saved Results"),
        ("settings", "Settings"),
        ("about", "About"),
    ]

    def __init__(self, settings_manager: SettingsManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("sidebarPanel")
        self.setMinimumWidth(180)
        self.setMaximumWidth(260)
        self._settings = settings_manager
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QLabel("NAVIGATION")
        header.setStyleSheet(
            "color: #9AA0A6; font-size: 10px; font-weight: 600; "
            "letter-spacing: 1px; padding: 12px 12px 6px 12px;"
        )
        layout.addWidget(header)

        self._nav_list = QListWidget()
        self._nav_list.setFrameShape(QFrame.Shape.NoFrame)
        self._nav_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        icons = {
            "project": QIcon.fromTheme("folder"),
            "recent": QIcon.fromTheme("document-open-recent"),
            "upload_image": QIcon.fromTheme("image-x-generic"),
            "upload_pdf": QIcon.fromTheme("application-pdf"),
            "camera": QIcon.fromTheme("camera-photo"),
            "batch": QIcon.fromTheme("view-list-details"),
            "history": QIcon.fromTheme("view-history"),
            "saved": QIcon.fromTheme("document-save"),
            "settings": QIcon.fromTheme("preferences-system"),
            "about": QIcon.fromTheme("help-about"),
        }

        self._nav_list.blockSignals(True)
        for action_id, label in self.ACTIONS:
            item = QListWidgetItem(icons.get(action_id, QIcon()), f"  {label}")
            item.setData(Qt.ItemDataRole.UserRole, action_id)
            item.setSizeHint(item.sizeHint().expandedTo(item.sizeHint()))
            self._nav_list.addItem(item)
        self._nav_list.blockSignals(False)

        self._nav_list.itemClicked.connect(self._on_item_clicked)
        layout.addWidget(self._nav_list, stretch=1)

        recent_header = QLabel("RECENT")
        recent_header.setStyleSheet(
            "color: #9AA0A6; font-size: 10px; font-weight: 600; "
            "letter-spacing: 1px; padding: 8px 12px 4px 12px;"
        )
        layout.addWidget(recent_header)

        self._recent_list = QListWidget()
        self._recent_list.setFrameShape(QFrame.Shape.NoFrame)
        self._recent_list.setMaximumHeight(120)
        self._recent_list.itemDoubleClicked.connect(self._on_recent_clicked)
        layout.addWidget(self._recent_list)

        self.refresh_recent_files()

    def refresh_recent_files(self) -> None:
        self._recent_list.clear()
        for path in self._settings.load_recent_files()[:5]:
            name = path.split("\\")[-1].split("/")[-1]
            item = QListWidgetItem(f"  {name}")
            item.setData(Qt.ItemDataRole.UserRole, path)
            item.setToolTip(path)
            self._recent_list.addItem(item)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        action_id = item.data(Qt.ItemDataRole.UserRole)
        if action_id:
            self.action_triggered.emit(action_id)

    def _on_recent_clicked(self, item: QListWidgetItem) -> None:
        path = item.data(Qt.ItemDataRole.UserRole)
        if path:
            self.action_triggered.emit(f"open_file:{path}")
