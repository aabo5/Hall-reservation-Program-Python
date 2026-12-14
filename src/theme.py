"""Design tokens and the shared Qt stylesheet.

Direction: a university venue desk — warm limestone surfaces, a deep
walnut sidebar, one brass accent, serif display type for hall names.
One hue family for every neutral; colour is spent only on the primary
action, status and the booking total.
"""

# -- palette (single warm-neutral family + brass accent) ------------------
BG = "#F6F1E8"          # limestone page background
SURFACE = "#FFFFFF"
SIDEBAR = "#26211C"     # walnut
SIDEBAR_HOVER = "#342E26"
INK = "#221F1A"         # primary text
MUTED = "#7C766A"       # secondary text
BORDER = "#E4DCCB"
BRASS = "#A9762B"       # the one accent (primary actions, selection)
BRASS_DARK = "#8A5F20"
BRASS_SOFT = "#F3E7CF"
SUCCESS = "#2E7D52"
DANGER = "#B3402E"
WARNING = "#9A6B1F"

SERIF = "Georgia"
SANS = "Segoe UI"

STYLESHEET = """
* { font-family: "Segoe UI"; font-size: 13px; color: #221F1A; }
QMainWindow, QWidget#page, QWidget#gridHost { background-color: #F6F1E8; }
QWidget#formPanel { background-color: #F6F1E8; }
QWidget#venuePanel {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #33291D, stop:0.55 #26211C, stop:1 #171310);
}
QScrollArea { background-color: transparent; border: none; }
QWidget#sidebar { background-color: #26211C; }
QWidget#sidebar QLabel { color: #EDE6D6; }
QWidget#sidebar QLabel#sidebarMuted { color: #A79E8C; font-size: 12px; }
QPushButton#navButton {
    text-align: left; padding: 10px 14px; border: none; border-radius: 10px;
    color: #D8D0BE; font-size: 13px; background: transparent;
}
QPushButton#navButton:hover { background-color: #342E26; color: #FFFFFF; }
QPushButton#navButton:checked { background-color: #A9762B; color: #FFFFFF; font-weight: 600; }
QPushButton#navLogout {
    text-align: left; padding: 10px 14px; border: 1px solid #4A4234; border-radius: 10px;
    color: #EDE6D6; background: transparent;
}
QPushButton#navLogout:hover { background-color: #B3402E; border-color: #B3402E; color: white; }

QFrame#card {
    background-color: #FFFFFF; border: 1px solid #E4DCCB; border-radius: 14px;
}
QFrame#statCard {
    background-color: #FFFFFF; border: 1px solid #E4DCCB; border-radius: 14px;
}
QLabel#pageTitle { font-family: "Georgia"; font-size: 26px; font-weight: 700; color: #221F1A; }
QLabel#sectionTitle { font-family: "Georgia"; font-size: 17px; font-weight: 700; color: #221F1A; }
QLabel#muted { color: #7C766A; font-size: 12px; }
QLabel#statValue { font-family: "Georgia"; font-size: 28px; font-weight: 700; color: #221F1A; }
QLabel#statLabel { color: #7C766A; font-size: 12px; }
QLabel#fieldLabel { color: #4F4A40; font-weight: 600; font-size: 12px; }
QLabel#errorLabel { color: #B3402E; font-size: 12px; }
QLabel#totalValue { font-family: "Georgia"; font-size: 30px; font-weight: 700; color: #A9762B; }

QLineEdit, QComboBox, QSpinBox, QDateEdit {
    background-color: #FFFFFF; border: 1px solid #D9D0BC; border-radius: 9px;
    padding: 8px 10px; min-height: 22px; selection-background-color: #A9762B;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateEdit:focus {
    border: 1px solid #A9762B; outline: none;
}
QLineEdit[echoMode="2"] { padding-right: 34px; }
QComboBox::drop-down { border: none; width: 24px; }
QSpinBox { padding-right: 28px; }
QComboBox QAbstractItemView {
    background-color: #FFFFFF; border: 1px solid #D9D0BC; border-radius: 9px;
    selection-background-color: #F3E7CF; selection-color: #221F1A; padding: 4px;
}
QPushButton#primaryButton {
    background-color: #A9762B; color: #FFFFFF; border: none; border-radius: 10px;
    padding: 11px 22px; font-size: 14px; font-weight: 600; min-height: 24px;
}
QPushButton#primaryButton:hover { background-color: #8A5F20; }
QPushButton#primaryButton:disabled { background-color: #CBB98F; }
QPushButton#secondaryButton {
    background-color: #FFFFFF; color: #221F1A; border: 1px solid #D9D0BC;
    border-radius: 10px; padding: 10px 18px; font-weight: 600; min-height: 22px;
}
QPushButton#secondaryButton:hover { border-color: #A9762B; color: #8A5F20; }
QPushButton#dangerButton {
    background-color: #FFFFFF; color: #B3402E; border: 1px solid #E3B7AE;
    border-radius: 10px; padding: 10px 18px; font-weight: 600; min-height: 22px;
}
QPushButton#dangerButton:hover { background-color: #B3402E; color: #FFFFFF; }
QPushButton#bookButton {
    background-color: #221F1A; color: #FFFFFF; border: none; border-radius: 9px;
    padding: 8px 16px; font-weight: 600;
}
QPushButton#bookButton:hover { background-color: #A9762B; }

QTableWidget {
    background-color: #FFFFFF; border: 1px solid #E4DCCB; border-radius: 12px;
    gridline-color: #EFE9DA; selection-background-color: #F3E7CF; selection-color: #221F1A;
    outline: none;
}
QTableWidget::item { padding: 7px 10px; border-bottom: 1px solid #EFE9DA; }
QHeaderView::section {
    background-color: #FFFFFF; color: #7C766A; border: none;
    border-bottom: 1px solid #E4DCCB; padding: 10px; font-weight: 600; font-size: 12px;
}
QTabWidget::pane { border: none; background: transparent; }
QTabBar::tab {
    background: transparent; color: #7C766A; padding: 9px 18px; border: none;
    border-bottom: 2px solid transparent; font-weight: 600;
}
QTabBar::tab:selected { color: #8A5F20; border-bottom: 2px solid #A9762B; }
QTabBar::tab:hover { color: #221F1A; }
QListWidget {
    background-color: #FFFFFF; border: 1px solid #E4DCCB; border-radius: 12px;
    padding: 6px; outline: none;
}
QListWidget::item { padding: 8px 10px; border-radius: 8px; }
QListWidget::item:selected { background-color: #F3E7CF; color: #221F1A; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator {
    width: 18px; height: 18px; border-radius: 5px; border: 1px solid #C9BFA6;
    background-color: #FFFFFF;
}
QCheckBox::indicator:checked { background-color: #A9762B; border-color: #A9762B; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background-color: #D9D0BC; border-radius: 5px; min-height: 40px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QDialog { background-color: #F6F1E8; }
QMessageBox { background-color: #FFFFFF; }
"""


def money(value: float) -> str:
    return f"${value:,.2f}"


def end_time(start_time: str, duration_hours: int) -> str:
    hours, minutes = (int(p) for p in start_time.split(":"))
    total = hours * 60 + minutes + duration_hours * 60
    return f"{total // 60:02d}:{total % 60:02d}"
