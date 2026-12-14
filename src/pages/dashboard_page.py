"""Home page: greeting, personal/admin stats, and the hall catalogue."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from theme import SERIF, money


def _stat_card(value, label):
    card = QFrame()
    card.setObjectName("statCard")
    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 14, 18, 14)
    layout.setSpacing(2)
    v = QLabel(str(value))
    v.setObjectName("statValue")
    l = QLabel(label)
    l.setObjectName("statLabel")
    layout.addWidget(v)
    layout.addWidget(l)
    return card, v


class DashboardPage(QWidget):
    bookRequested = Signal(int)  # hall id

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("page")
        self._hall_widgets = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(20)

        self._greeting = QLabel("Welcome")
        self._greeting.setObjectName("pageTitle")
        self._sub = QLabel("Pick a hall and a time — the desk handles the rest.")
        self._sub.setObjectName("muted")
        root.addWidget(self._greeting)
        root.addWidget(self._sub)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)
        self._stat_values = {}
        for key, label in [
            ("halls", "HALLS AVAILABLE"),
            ("upcoming", "YOUR UPCOMING BOOKINGS"),
            ("spent", "TOTAL SPENT"),
            ("next", "NEXT BOOKING"),
        ]:
            card, value_label = _stat_card("—", label)
            self._stat_values[key] = value_label
            stats_row.addWidget(card, 1)
        root.addLayout(stats_row)

        section = QLabel("Halls you can book")
        section.setStyleSheet(f'font-family: "{SERIF}"; font-size: 19px; font-weight: 700;')
        root.addWidget(section)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.NoFrame)
        self._scroll.setStyleSheet("border: none;")
        self._grid_host = QWidget()
        self._grid_host.setObjectName("gridHost")
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(16)
        self._scroll.setWidget(self._grid_host)
        root.addWidget(self._scroll, 1)

    # -- data -------------------------------------------------------------
    def set_data(self, username, is_admin, stats, halls, upcoming):
        self._greeting.setText(f"Welcome{', admin' if is_admin else ''}, {username}")
        self._sub.setText(
            "Manage halls, bookings and payments from the desk."
            if is_admin
            else "Pick a hall and a time — the desk handles the rest."
        )
        self._stat_values["halls"].setText(str(stats.get("halls", 0)))
        self._stat_values["upcoming"].setText(str(stats.get("my_upcoming", 0)))
        self._stat_values["spent"].setText(money(stats.get("my_spent", 0)))
        nxt = stats.get("next_booking")
        self._stat_values["next"].setText(
            f"{nxt[0]} · {nxt[1]} {nxt[2]}" if nxt else "Nothing yet"
        )
        self._stat_values["next"].setStyleSheet(
            f'font-family: "{SERIF}"; font-size: 17px; font-weight: 700;'
            if nxt else ""
        )
        self._fill_halls(halls)

    def _fill_halls(self, halls):
        while self._grid.count():
            item = self._grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setVisible(False)
                widget.deleteLater()
        self._hall_widgets.clear()
        if not halls:
            empty = QLabel("No halls have been added yet. An admin can add the first hall from the Admin Console.")
            empty.setObjectName("muted")
            self._grid.addWidget(empty, 0, 0)
            return
        for index, (hall_id, name, capacity, price, location, description) in enumerate(halls):
            card = self._hall_card(hall_id, name, capacity, price, location, description)
            self._grid.addWidget(card, index // 2, index % 2)
            self._hall_widgets[hall_id] = card
        self._grid.setColumnStretch(0, 1)
        self._grid.setColumnStretch(1, 1)

    def _hall_card(self, hall_id, name, capacity, price, location, description):
        card = QFrame()
        card.setObjectName("card")
        card.setMinimumHeight(196)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)

        name_label = QLabel(name)
        name_label.setStyleSheet(f'font-family: "{SERIF}"; font-size: 20px; font-weight: 700;')
        layout.addWidget(name_label)
        if location:
            loc = QLabel(location)
            loc.setObjectName("muted")
            layout.addWidget(loc)
        if description:
            desc = QLabel(description)
            desc.setWordWrap(True)
            desc.setStyleSheet("color: #4F4A40;")
            layout.addWidget(desc)

        meta = QHBoxLayout()
        meta.addWidget(QLabel(f"{capacity} seats"))
        meta.addStretch()
        rate = QLabel(f"{money(price)} / hour")
        rate.setStyleSheet("font-weight: 700; color: #8A5F20;")
        meta.addWidget(rate)
        layout.addLayout(meta)

        button = QPushButton("Book this hall")
        button.setObjectName("bookButton")
        button.setCursor(Qt.PointingHandCursor)
        button.clicked.connect(lambda _=False, h=hall_id: self.bookRequested.emit(h))
        layout.addWidget(button)
        return card
