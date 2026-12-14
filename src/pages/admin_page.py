"""Admin console: halls, every reservation, and payment transactions."""

import csv

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMessageBox, QPushButton, QTableWidget, QTableWidgetItem, QTabWidget,
    QVBoxLayout, QWidget,
)

from theme import money


def _table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setSelectionBehavior(QTableWidget.SelectRows)
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.doubleClicked.connect(lambda *_: None)  # keep focus stable
    return table


def _fill(table, rows, id_column=0, status_column=None, hide_id=False):
    """rows are (record_id, *display_values); hide_id drops the id column."""
    table.setRowCount(0)
    for row_data in rows:
        row = table.rowCount()
        table.insertRow(row)
        display = row_data[1:] if hide_id else row_data
        for col, value in enumerate(display):
            item = QTableWidgetItem(str(value))
            if col == id_column:
                item.setData(Qt.UserRole, row_data[0])
            if status_column is not None and col == status_column:
                item.setForeground(QColor(
                    "#2E7D52" if str(value) == "Confirmed" else "#B3402E"
                ))
            table.setItem(row, col, item)


class AdminPage(QWidget):
    saveHallRequested = Signal(object, tuple)     # hall id or None, dialog values
    deleteHallRequested = Signal(int)
    cancelReservationRequested = Signal(int)
    rescheduleReservationRequested = Signal(int, str, str, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("page")
        self._halls = []
        self._reservations = []
        self._transactions = []
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(14)

        title = QLabel("Admin console")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        self._tabs = QTabWidget()
        self._tabs.addTab(self._halls_tab(), "Halls")
        self._tabs.addTab(self._reservations_tab(), "All reservations")
        self._tabs.addTab(self._transactions_tab(), "Transactions")
        root.addWidget(self._tabs, 1)

    # -- halls tab ----------------------------------------------------------
    def _halls_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        bar = QHBoxLayout()
        self._hall_search = QLineEdit()
        self._hall_search.setPlaceholderText("Search halls…")
        self._hall_search.setMaximumWidth(300)
        self._hall_search.textChanged.connect(self._filter_halls)
        bar.addWidget(self._hall_search)
        bar.addStretch()
        for text, slot, danger in [
            ("Add hall", self._add_hall, False),
            ("Edit hall", self._edit_hall, False),
            ("Delete hall", self._delete_hall, True),
        ]:
            btn = QPushButton(text)
            btn.setObjectName("dangerButton" if danger else "secondaryButton")
            btn.clicked.connect(slot)
            bar.addWidget(btn)
        layout.addLayout(bar)

        self._hall_table = _table(["Name", "Location", "Capacity", "Price / hour"])
        layout.addWidget(self._hall_table, 1)
        return page

    def set_halls(self, halls):
        self._halls = halls
        _fill(self._hall_table, [
            (h[0], h[1], h[4], h[2], money(h[3])) for h in halls
        ], hide_id=True)
        # _fill stored the id in col 0 (name cell); keep raw rows for dialogs
        self._filter_halls()

    def _filter_halls(self):
        needle = self._hall_search.text().strip().lower() if hasattr(self, "_hall_search") else ""
        for row in range(self._hall_table.rowCount()):
            name = self._hall_table.item(row, 0).text().lower()
            self._hall_table.setRowHidden(row, needle not in name)

    def _selected_hall(self):
        row = self._hall_table.currentRow()
        if row < 0:
            return None
        hall_id = self._hall_table.item(row, 0).data(Qt.UserRole)
        return next((h for h in self._halls if h[0] == hall_id), None)

    def _add_hall(self):
        from pages.dialogs import HallDialog
        dialog = HallDialog(self)
        if dialog.exec():
            self.saveHallRequested.emit(None, dialog.values())

    def _edit_hall(self):
        from pages.dialogs import HallDialog
        hall = self._selected_hall()
        if not hall:
            QMessageBox.information(self, "No hall selected", "Select a hall row first, then Edit.")
            return
        dialog = HallDialog(self, hall=hall)
        if dialog.exec():
            self.saveHallRequested.emit(hall[0], dialog.values())

    def _delete_hall(self):
        hall = self._selected_hall()
        if not hall:
            QMessageBox.information(self, "No hall selected", "Select a hall row first, then Delete.")
            return
        self.deleteHallRequested.emit(hall[0])

    # -- reservations tab ---------------------------------------------------
    def _reservations_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        bar = QHBoxLayout()
        self._res_search = QLineEdit()
        self._res_search.setPlaceholderText("Search by user or hall…")
        self._res_search.setMaximumWidth(300)
        self._res_search.textChanged.connect(self._filter_reservations)
        self._res_status = QComboBox()
        self._res_status.addItems(["All bookings", "Confirmed", "Canceled"])
        self._res_status.currentTextChanged.connect(self._filter_reservations)
        bar.addWidget(self._res_search)
        bar.addWidget(self._res_status)
        bar.addStretch()
        reschedule = QPushButton("Reschedule…")
        reschedule.setObjectName("secondaryButton")
        reschedule.clicked.connect(self._reschedule_selected)
        cancel = QPushButton("Cancel booking")
        cancel.setObjectName("dangerButton")
        cancel.clicked.connect(self._cancel_selected)
        bar.addWidget(reschedule)
        bar.addWidget(cancel)
        layout.addLayout(bar)

        self._res_table = _table(
            ["ID", "User", "Hall", "Date", "Starts", "Duration", "Status", "Total"]
        )
        layout.addWidget(self._res_table, 1)
        return page

    def set_reservations(self, rows):
        """rows: (id, username, hall_name, date, start, duration, status, total)"""
        self._reservations = rows
        _fill(
            self._res_table,
            [(r[0], r[1], r[2], r[3], r[4], f"{r[5]} h", r[6], money(r[7])) for r in rows],
            status_column=6,
        )
        self._filter_reservations()

    def _filter_reservations(self):
        needle = self._res_search.text().strip().lower()
        status = self._res_status.currentText()
        for row in range(self._res_table.rowCount()):
            user = self._res_table.item(row, 1).text().lower()
            hall = self._res_table.item(row, 2).text().lower()
            row_status = self._res_table.item(row, 6).text()
            visible = (needle in user or needle in hall) and (
                status == "All bookings" or row_status == status
            )
            self._res_table.setRowHidden(row, not visible)

    def _selected_reservation(self):
        row = self._res_table.currentRow()
        if row < 0:
            return None
        res_id = self._res_table.item(row, 0).data(Qt.UserRole)
        return next((r for r in self._reservations if r[0] == res_id), None)

    def _reschedule_selected(self):
        from pages.dialogs import RescheduleDialog
        res = self._selected_reservation()
        if not res:
            QMessageBox.information(self, "No booking selected", "Select a booking row first.")
            return
        dialog = RescheduleDialog(self, date=res[3], start_time=res[4], duration=res[5])
        if dialog.exec():
            date_s, start, duration = dialog.values()
            self.rescheduleReservationRequested.emit(res[0], date_s, start, duration)

    def _cancel_selected(self):
        res = self._selected_reservation()
        if not res:
            QMessageBox.information(self, "No booking selected", "Select a booking row first.")
            return
        self.cancelReservationRequested.emit(res[0])

    # -- transactions tab ---------------------------------------------------
    def _transactions_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 12, 0, 0)
        layout.setSpacing(12)

        bar = QHBoxLayout()
        self._revenue_label = QLabel("Total revenue: $0.00")
        self._revenue_label.setStyleSheet("font-weight: 700; font-size: 15px;")
        bar.addWidget(self._revenue_label)
        bar.addStretch()
        export = QPushButton("Export CSV")
        export.setObjectName("secondaryButton")
        export.clicked.connect(self._export_csv)
        bar.addWidget(export)
        layout.addLayout(bar)

        self._txn_table = _table(
            ["Txn", "User", "Hall", "Reservation", "Amount", "Date"]
        )
        layout.addWidget(self._txn_table, 1)
        return page

    def set_transactions(self, rows):
        """rows: (id, username, hall_name, reservation_id, amount, date)"""
        self._transactions = rows
        _fill(self._txn_table, [
            (r[0], r[1], r[2], r[3], money(r[4]), r[5]) for r in rows
        ])
        self._revenue_label.setText(f"Total revenue: {money(sum(r[4] for r in rows))}")

    def _export_csv(self):
        if not self._transactions:
            QMessageBox.information(self, "Nothing to export", "There are no transactions yet.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export transactions", "transactions.csv", "CSV (*.csv)"
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["Transaction", "User", "Hall", "Reservation", "Amount", "Date"])
            writer.writerows(self._transactions)
        QMessageBox.information(self, "Exported", f"Transactions saved to:\n{path}")
