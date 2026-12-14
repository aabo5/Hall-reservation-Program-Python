"""Grand Hall — Conference Hall Reservation System.

Entry point:  python src/main.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PySide6.QtWidgets import QApplication

from app_window import AppWindow
from theme import STYLESHEET


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Grand Hall")
    app.setOrganizationName("Grand Hall Reservations")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    window = AppWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
