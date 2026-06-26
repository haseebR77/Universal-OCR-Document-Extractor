"""Application entry point."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from config.settings import APP_NAME, ORG_NAME
from utils.tesseract_setup import tesseract_status
from views.main_window import MainWindow


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)

    ok, message = tesseract_status()
    if not ok:
        from PyQt6.QtWidgets import QMessageBox

        QMessageBox.warning(None, "Tesseract Not Found", message)

    window = MainWindow()
    window.show()

    print("Universal OCR is running.")
    print("  - Open an image: Ctrl+O")
    print("  - Run OCR: F5")
    print("  - Close the window to exit.")
    print()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
