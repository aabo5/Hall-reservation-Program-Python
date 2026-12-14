"""The signed-in user's own bookings: reschedule or cancel."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from theme import end_time, money


class MyReservationsPage(QWidget):
    rescheduleRequested = Signal(int, str, str, int)  # id, date, start, duration
    cancelRequested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("page")
        self._rows = []
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(16)

        title = QLabel("My reservations")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        bar = QHBoxLayout()
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search by hall name…")
        self._search.setMaximumWidth(320)
        self._search.textChanged.connect(self._apply_filter)
        bar.addWidget(self._search)
        bar.addStretch()
        root.addLayout(bar)

        self._table = QTableWidget(0, 7)
        self._table.setHorizontalHeaderLabels(
            ["Hall", "Date", "Starts", "Ends", "Duration", "Status", "Total"]
        )
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setAlternatingRowColors(False)
        self._table.verticalHeader().setVisible(False)
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        root.addWidget(self._table, 1)

        self._empty = QLabel("No reservations yet — book a hall from the dashboard and it will appear here.")
        self._empty.setObjectName("muted")
        root.addWidget(self._empty)

        actions = QHBoxLayout()
        self._reschedule_btn = QPushButton("Reschedule…")
        self._reschedule_btn.setObjectName("secondaryButton")
        self._reschedule_btn.clicked.connect(
            lambda: self._emit_reschedule(self._selected())
        )
        self._cancel_btn = QPushButton("Cancel booking")
        self._cancel_btn.setObjectName("dangerButton")
        self._cancel_btn.clicked.connect(lambda: self._emit_cancel(self._selected()))
        actions.addWidget(self._reschedule_btn)
        actions.addWidget(self._cancel_btn)
        actions.addStretch()
        root.addLayout(actions)

    # -- data ---------------------------------------------------------------
    def set_reservations(self, rows):
        """rows: (id, hall_name, date, start_time, duration, status, total)"""
        self._rows = rows
        self._table.setRowCount(0)
        for rid, hall, date_s, start, duration, status, total in rows:
            row = self._table.rowCount()
            self._table.insertRow(row)
            values = [hall, date_s, start, end_time(start, duration),
                      f"{duration} h", status, money(total)]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                if col == 0:
                    item.setData(Qt.UserRole, rid)
                if col == 5:
                    item.setForeground(
                        __import__("PySide6.QtGui", fromlist=["QColor"]).QColor(
                            "#2E7D52" if status == "Confirmed" else "#B3402E"
                        )
                    )
                self._table.setItem(row, col, item)
        self._apply_filter()
        self._empty.setVisible(not rows)

    def _apply_filter(self):
        needle = self._search.text().strip().lower()
        for row in range(self._table.rowCount()):
            hall_item = self._table.item(row, 0)
            visible = not needle or (hall_item and needle in hall_item.text().lower())
            self._table.setRowHidden(row, not visible)

    def _selected(self):
        row = self._table.currentRow()
        if row < 0:
            return None
        rid = self._table.item(row, 0).data(Qt.UserRole)
        return next((r for r in self._rows if r[0] == rid), None)

    def _emit_reschedule(self, selected):
        if selected:
            rid, _hall, date_s, start, duration, _status, _total = selected
            self.rescheduleRequested.emit(rid, date_s, start, duration)

    def _emit_cancel(self, selected):
        if selected:
            self.cancelRequested.emit(selected[0])
