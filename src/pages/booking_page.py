"""New booking: choose a hall, date, start time and duration.

The price and the day's already-booked slots update live as the form
changes, so a clash is visible before the user reaches payment.
"""

from datetime import date as today_date

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QFrame, QFormLayout, QHBoxLayout, QLabel,
    QListWidget, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from db_manager import CLOSE_HOUR, OPEN_HOUR
from pages.dialogs import start_time_options
from theme import SERIF, end_time, money


class BookingPage(QWidget):
    bookingRequested = Signal(dict)
    slotsRequested = Signal(int, str)  # hall id, yyyy-MM-dd

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("page")
        self._halls = {}
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(18)

        title = QLabel("New booking")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Choose a hall and time. The total updates as you go.")
        subtitle.setObjectName("muted")
        root.addWidget(title)
        root.addWidget(subtitle)

        columns = QHBoxLayout()
        columns.setSpacing(20)
        columns.addWidget(self._form_card(), 3)
        columns.addWidget(self._summary_card(), 2)
        root.addLayout(columns, 1)

    def _form_card(self):
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)

        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(Qt.AlignRight)

        self._hall_combo = QComboBox()
        self._hall_combo.currentIndexChanged.connect(self._on_change)
        self._date_edit = QDateEdit(QDate.currentDate())
        self._date_edit.setCalendarPopup(True)
        self._date_edit.setMinimumDate(QDate.currentDate())
        self._date_edit.setDisplayFormat("yyyy-MM-dd")
        self._date_edit.dateChanged.connect(self._on_change)

        self._start_combo = QComboBox()
        self._start_combo.addItems(start_time_options())
        self._start_combo.currentTextChanged.connect(self._update_summary)

        self._duration_spin = QSpinBox()
        self._duration_spin.setRange(1, 12)
        self._duration_spin.setValue(2)
        self._duration_spin.setSuffix(" hours")
        self._duration_spin.valueChanged.connect(self._update_summary)

        for label_text, widget in [
            ("Hall", self._hall_combo),
            ("Date", self._date_edit),
            ("Start time", self._start_combo),
            ("Duration", self._duration_spin),
        ]:
            lbl = QLabel(label_text)
            lbl.setObjectName("fieldLabel")
            form.addRow(lbl, widget)
        layout.addLayout(form)

        slots_title = QLabel("Already booked on this day")
        slots_title.setObjectName("fieldLabel")
        layout.addWidget(slots_title)
        self._slots_list = QListWidget()
        self._slots_list.setMaximumHeight(150)
        layout.addWidget(self._slots_list)

        self._error = QLabel("")
        self._error.setObjectName("errorLabel")
        self._error.setWordWrap(True)
        layout.addWidget(self._error)
        layout.addStretch()
        return card

    def _summary_card(self):
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)

        head = QLabel("Your booking")
        head.setStyleSheet(f'font-family: "{SERIF}"; font-size: 19px; font-weight: 700;')
        layout.addWidget(head)

        self._sum_hall = QLabel("—")
        self._sum_when = QLabel("—")
        self._sum_rate = QLabel("—")
        for w in (self._sum_hall, self._sum_when, self._sum_rate):
            w.setWordWrap(True)
            layout.addWidget(w)

        self._sum_total = QLabel(money(0))
        self._sum_total.setObjectName("totalValue")
        total_label = QLabel("TOTAL")
        total_label.setObjectName("statLabel")
        layout.addWidget(total_label)
        layout.addWidget(self._sum_total)
        layout.addStretch()

        self._reserve_button = QPushButton("Continue to payment")
        self._reserve_button.setObjectName("primaryButton")
        self._reserve_button.setMinimumHeight(46)
        self._reserve_button.clicked.connect(self._submit)
        layout.addWidget(self._reserve_button)
        hint = QLabel(f"Halls are open {OPEN_HOUR:02d}:00–{CLOSE_HOUR:02d}:00.")
        hint.setObjectName("muted")
        layout.addWidget(hint)
        return card

    # -- data -------------------------------------------------------------
    def set_halls(self, halls, preselect_id=None):
        self._halls = {h[0]: h for h in halls}
        self._hall_combo.blockSignals(True)
        self._hall_combo.clear()
        for hall_id, name, capacity, price, *_ in halls:
            self._hall_combo.addItem(f"{name} — {capacity} seats · {money(price)}/hr", hall_id)
        self._hall_combo.blockSignals(False)
        if preselect_id is not None and preselect_id in self._halls:
            self._hall_combo.setCurrentIndex(self._hall_combo.findData(preselect_id))
        self._on_change()

    def preselect_hall(self, hall_id):
        index = self._hall_combo.findData(hall_id)
        if index >= 0:
            self._hall_combo.setCurrentIndex(index)
            self._on_change()

    def _current_hall(self):
        hall_id = self._hall_combo.currentData()
        return self._halls.get(hall_id)

    def _on_change(self):
        hall = self._current_hall()
        if hall:
            self.slotsRequested.emit(hall[0], self._date_edit.date().toString("yyyy-MM-dd"))
        self._update_summary()

    def set_booked_slots(self, slots):
        self._slots_list.clear()
        if not slots:
            self._slots_list.addItem("Nothing booked yet — the day is yours.")
            return
        for start, duration in slots:
            self._slots_list.addItem(f"{start} – {end_time(start, duration)}  ({duration} h)")

    def show_error(self, message):
        self._error.setText(message)

    # -- summary / submit -------------------------------------------------
    def _update_summary(self):
        hall = self._current_hall()
        self._error.setText("")
        if not hall:
            self._sum_hall.setText("No halls available yet.")
            self._sum_when.setText("Ask an admin to add a hall first.")
            self._sum_rate.setText("")
            self._sum_total.setText(money(0))
            self._reserve_button.setEnabled(False)
            return
        self._reserve_button.setEnabled(True)
        _id, name, _cap, price, *_ = hall
        duration = self._duration_spin.value()
        start = self._start_combo.currentText()
        self._sum_hall.setText(name)
        self._sum_when.setText(
            f"{self._date_edit.date().toString('ddd d MMM yyyy')} · {start} – {end_time(start, duration)}"
        )
        self._sum_rate.setText(f"{money(price)} × {duration} h")
        self._sum_total.setText(money(price * duration))

    def _submit(self):
        hall = self._current_hall()
        if not hall:
            self.show_error("No hall is available to book yet.")
            return
        date_str = self._date_edit.date().toString("yyyy-MM-dd")
        if date_str < today_date.today().isoformat():
            self.show_error("That date has already passed — choose today or later.")
            return
        start = self._start_combo.currentText()
        duration = self._duration_spin.value()
        if end_time(start, duration) > f"{CLOSE_HOUR:02d}:00":
            self.show_error(
                f"This booking would end at {end_time(start, duration)}, after closing "
                f"({CLOSE_HOUR:02d}:00). Start earlier or shorten it."
            )
            return
        self.bookingRequested.emit(
            {
                "hall_id": hall[0],
                "hall_name": hall[1],
                "date": date_str,
                "start_time": start,
                "duration": duration,
                "total_price": hall[3] * duration,
            }
        )
