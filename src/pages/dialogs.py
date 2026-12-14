"""Shared modal dialogs: hall form and reschedule form."""

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPushButton, QSpinBox, QTextEdit, QVBoxLayout,
)

from db_manager import CLOSE_HOUR, OPEN_HOUR
from theme import SERIF


def start_time_options():
    return [f"{h:02d}:00" for h in range(OPEN_HOUR, CLOSE_HOUR)]


class HallDialog(QDialog):
    """Add/edit form for one hall. Read values via .values()."""

    def __init__(self, parent=None, hall=None):
        super().__init__(parent)
        self.setWindowTitle("Edit hall" if hall else "Add hall")
        self.setModal(True)
        self.setMinimumWidth(420)

        title = QLabel("Edit hall" if hall else "Add a hall")
        title.setObjectName("sectionTitle")
        title.setStyleSheet(f'font-family: "{SERIF}"; font-size: 20px;')

        self.name_edit = QLineEdit(hall[1] if hall else "")
        self.name_edit.setPlaceholderText("e.g. Sapphire Hall")
        self.location_edit = QLineEdit(hall[4] if hall else "")
        self.location_edit.setPlaceholderText("e.g. Main building · Second floor")
        self.capacity_spin = QSpinBox()
        self.capacity_spin.setRange(1, 5000)
        self.capacity_spin.setValue(hall[2] if hall else 100)
        self.price_spin = QSpinBox()
        self.price_spin.setRange(1, 100_000)
        self.price_spin.setSuffix("  $ / hour")
        self.price_spin.setValue(int(hall[3]) if hall else 50)
        self.description_edit = QTextEdit(hall[5] if hall else "")
        self.description_edit.setPlaceholderText("What is this hall good for?")
        self.description_edit.setFixedHeight(72)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)
        form.setSpacing(12)
        for label, widget in [
            ("Name", self.name_edit),
            ("Location", self.location_edit),
            ("Capacity (seats)", self.capacity_spin),
            ("Price per hour", self.price_spin),
            ("Description", self.description_edit),
        ]:
            lbl = QLabel(label)
            lbl.setObjectName("fieldLabel")
            form.addRow(lbl, widget)

        buttons = QDialogButtonBox()
        save = QPushButton("Save hall")
        save.setObjectName("primaryButton")
        cancel = QPushButton("Cancel")
        cancel.setObjectName("secondaryButton")
        buttons.addButton(save, QDialogButtonBox.AcceptRole)
        buttons.addButton(cancel, QDialogButtonBox.RejectRole)
        save.clicked.connect(self._try_accept)
        cancel.clicked.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _try_accept(self):
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "Missing name", "Give the hall a name first.")
            return
        self.accept()

    def values(self):
        return (
            self.name_edit.text().strip(),
            self.capacity_spin.value(),
            float(self.price_spin.value()),
            self.location_edit.text().strip(),
            self.description_edit.toPlainText().strip(),
        )


class RescheduleDialog(QDialog):
    """Change date / start / duration of an existing reservation."""

    def __init__(self, parent=None, date="2026-01-01", start_time="09:00", duration=2):
        super().__init__(parent)
        self.setWindowTitle("Reschedule booking")
        self.setModal(True)
        self.setMinimumWidth(380)

        title = QLabel("Reschedule booking")
        title.setStyleSheet(f'font-family: "{SERIF}"; font-size: 20px; font-weight: 700;')

        self.date_edit = QDateEdit(QDate.fromString(date, "yyyy-MM-dd"))
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setMinimumDate(QDate.currentDate())
        self.date_edit.setDisplayFormat("yyyy-MM-dd")

        self.start_combo = QComboBox()
        self.start_combo.addItems(start_time_options())
        if start_time in start_time_options():
            self.start_combo.setCurrentText(start_time)

        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 12)
        self.duration_spin.setValue(duration)
        self.duration_spin.setSuffix(" h")

        form = QFormLayout()
        form.setSpacing(12)
        for label, widget in [
            ("New date", self.date_edit),
            ("Start time", self.start_combo),
            ("Duration", self.duration_spin),
        ]:
            lbl = QLabel(label)
            lbl.setObjectName("fieldLabel")
            form.addRow(lbl, widget)

        row = QHBoxLayout()
        cancel = QPushButton("Cancel")
        cancel.setObjectName("secondaryButton")
        cancel.clicked.connect(self.reject)
        save = QPushButton("Reschedule")
        save.setObjectName("primaryButton")
        save.clicked.connect(self.accept)
        row.addWidget(cancel)
        row.addStretch()
        row.addWidget(save)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addLayout(row)

    def values(self):
        return (
            self.date_edit.date().toString("yyyy-MM-dd"),
            self.start_combo.currentText(),
            self.duration_spin.value(),
        )
