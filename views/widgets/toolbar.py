"""Application toolbar with professional icons and shortcuts."""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QKeySequence
from PyQt6.QtWidgets import QStyle, QToolBar, QWidget


class MainToolBar(QToolBar):
    action_triggered = pyqtSignal(str)

    _ICON_MAP = {
        "open": QStyle.StandardPixmap.SP_DialogOpenButton,
        "save": QStyle.StandardPixmap.SP_DialogSaveButton,
        "camera": QStyle.StandardPixmap.SP_ComputerIcon,
        "run_ocr": QStyle.StandardPixmap.SP_MediaPlay,
        "stop_ocr": QStyle.StandardPixmap.SP_MediaStop,
        "preprocess": QStyle.StandardPixmap.SP_FileDialogDetailedView,
        "export": QStyle.StandardPixmap.SP_DialogApplyButton,
        "reset": QStyle.StandardPixmap.SP_BrowserReload,
        "settings": QStyle.StandardPixmap.SP_FileDialogContentsView,
        "help": QStyle.StandardPixmap.SP_DialogHelpButton,
    }

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Main Toolbar", parent)
        self.setMovable(False)
        self.setFloatable(False)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self._actions: dict[str, QAction] = {}
        self._build_actions()

    def get_action(self, action_id: str) -> QAction | None:
        return self._actions.get(action_id)

    def _icon(self, action_id: str, theme_name: str) -> QIcon:
        icon = QIcon.fromTheme(theme_name)
        if icon.isNull():
            standard = self._ICON_MAP.get(action_id, QStyle.StandardPixmap.SP_FileIcon)
            icon = self.style().standardIcon(standard)
        return icon

    def _build_actions(self) -> None:
        actions = [
            ("open", "Open", "document-open", "Ctrl+O"),
            ("save", "Save", "document-save", "Ctrl+S"),
            ("camera", "Camera", "camera-photo", "Ctrl+Shift+C"),
            None,
            ("run_ocr", "Run OCR", "media-playback-start", "F5"),
            ("stop_ocr", "Stop", "media-playback-stop", "Escape"),
            None,
            ("preprocess", "Preprocess", "view-filter", "Ctrl+P"),
            ("export", "Export", "document-export", "Ctrl+E"),
            ("reset", "Reset", "edit-clear", "Ctrl+R"),
            None,
            ("settings", "Settings", "preferences-system", "Ctrl+,"),
            ("help", "Help", "help-contents", "F1"),
        ]

        for entry in actions:
            if entry is None:
                self.addSeparator()
                continue
            action_id, label, icon_name, shortcut = entry
            action = QAction(self._icon(action_id, icon_name), label, self)
            action.setToolTip(f"{label} ({shortcut})")
            action.setShortcut(QKeySequence(shortcut))
            action.setShortcutVisibleInContextMenu(True)
            action.triggered.connect(lambda checked=False, aid=action_id: self.action_triggered.emit(aid))
            self.addAction(action)
            self._actions[action_id] = action

            if action_id == "stop_ocr":
                action.setEnabled(False)
                self._stop_action = action
            elif action_id == "run_ocr":
                self._run_action = action

    def set_ocr_running(self, running: bool) -> None:
        self._run_action.setEnabled(not running)
        self._stop_action.setEnabled(running)
