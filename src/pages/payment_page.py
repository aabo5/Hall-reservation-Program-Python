"""Payment: booking summary, card details with validation, confirmation."""

import re
from datetime import date

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QFrame, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from theme import SERIF, money


class PaymentPage(QWidget):
    paymentRequested = Signal(str)  # "Card" or "Cash at desk"
    doneRequested = Signal()
    backRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("page")
        self._build()
        self._stack.setCurrentIndex(0)

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 28, 32, 28)
        root.setSpacing(18)

        title = QLabel("Payment")
        title.setObjectName("pageTitle")
        root.addWidget(title)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._form_view())
        self._stack.addWidget(self._confirmation_view())
        root.addWidget(self._stack, 1)

    # -- form view --------------------------------------------------------
    def _form_view(self):
        host = QWidget()
        columns = QHBoxLayout(host)
        columns.setSpacing(20)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.addWidget(self._details_card(), 2)
        columns.addWidget(self._card_card(), 3)
        return host

    def _details_card(self):
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(10)

        head = QLabel("Booking summary")
        head.setStyleSheet(f'font-family: "{SERIF}"; font-size: 19px; font-weight: 700;')
        layout.addWidget(head)
        self._sum_lines = [QLabel("—") for _ in range(3)]
        for line in self._sum_lines:
            line.setWordWrap(True)
            layout.addWidget(line)
        layout.addSpacing(10)
        total_label = QLabel("AMOUNT TO PAY")
        total_label.setObjectName("statLabel")
        self._sum_total = QLabel(money(0))
        self._sum_total.setObjectName("totalValue")
        layout.addWidget(total_label)
        layout.addWidget(self._sum_total)
        layout.addStretch()

        back = QPushButton("Back to booking")
        back.setObjectName("secondaryButton")
        back.clicked.connect(self.backRequested.emit)
        layout.addWidget(back)
        return card

    def _card_card(self):
        card = QFrame()
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(14)
        form.setLabelAlignment(Qt.AlignRight)

        self._method_combo = QComboBox()
        self._method_combo.addItems(["Card", "Cash at desk"])
        self._method_combo.currentTextChanged.connect(self._on_method_changed)

        self._card_edit = QLineEdit()
        self._card_edit.setPlaceholderText("1234 5678 9012 3456")
        self._card_edit.setMaxLength(19)
        self._card_edit.textChanged.connect(self._format_card)

        self._expiry_edit = QLineEdit()
        self._expiry_edit.setPlaceholderText("MM/YY")
        self._expiry_edit.setMaxLength(5)
        self._expiry_edit.textChanged.connect(self._format_expiry)

        self._cvv_edit = QLineEdit()
        self._cvv_edit.setPlaceholderText("123")
        self._cvv_edit.setMaxLength(4)
        self._cvv_edit.setEchoMode(QLineEdit.Password)

        self._card_widgets = [self._card_edit, self._expiry_edit, self._cvv_edit]
        for label_text, widget in [
            ("Method", self._method_combo),
            ("Card number", self._card_edit),
            ("Expiry", self._expiry_edit),
            ("CVV", self._cvv_edit),
        ]:
            lbl = QLabel(label_text)
            lbl.setObjectName("fieldLabel")
            form.addRow(lbl, widget)
            widget.setMinimumHeight(38) if hasattr(widget, "setMinimumHeight") else None
        layout.addLayout(form)

        self._error = QLabel("")
        self._error.setObjectName("errorLabel")
        self._error.setWordWrap(True)
        layout.addWidget(self._error)

        self._pay_button = QPushButton("Pay now")
        self._pay_button.setObjectName("primaryButton")
        self._pay_button.setMinimumHeight(46)
        self._pay_button.clicked.connect(self._submit)
        layout.addWidget(self._pay_button)
        hint = QLabel("Demo card: 4242 4242 4242 4242 · any future expiry · any 3-digit CVV.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        layout.addStretch()
        return card

    # -- confirmation view --------------------------------------------------
    def _confirmation_view(self):
        host = QWidget()
        layout = QVBoxLayout(host)
        layout.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setObjectName("card")
        card.setMaximumWidth(460)
        inner = QVBoxLayout(card)
        inner.setContentsMargins(36, 32, 36, 32)
        inner.setSpacing(12)
        inner.setAlignment(Qt.AlignCenter)

        check = QLabel("✓")
        check.setAlignment(Qt.AlignCenter)
        check.setStyleSheet(
            "background-color: #2E7D52; color: #FFFFFF; border-radius: 34px;"
            f'font-family: "{SERIF}"; font-size: 34px; font-weight: 700;'
        )
        check.setFixedSize(68, 68)
        inner.addWidget(check, 0, Qt.AlignCenter)

        done_title = QLabel("Payment successful")
        done_title.setAlignment(Qt.AlignCenter)
        done_title.setStyleSheet(f'font-family: "{SERIF}"; font-size: 24px; font-weight: 700;')
        inner.addWidget(done_title)

        self._confirmation_details = QLabel("—")
        self._confirmation_details.setAlignment(Qt.AlignCenter)
        self._confirmation_details.setWordWrap(True)
        self._confirmation_details.setStyleSheet("color: #4F4A40;")
        inner.addWidget(self._confirmation_details)

        done_btn = QPushButton("Done — back to dashboard")
        done_btn.setObjectName("primaryButton")
        done_btn.setMinimumHeight(44)
        done_btn.clicked.connect(self.doneRequested.emit)
        inner.addWidget(done_btn)
        layout.addWidget(card, 0, Qt.AlignCenter)
        return host

    # -- public API ---------------------------------------------------------
    def set_summary(self, details):
        self.reset()
        self._sum_lines[0].setText(details["hall_name"])
        self._sum_lines[1].setText(
            f"{details['date']} · {details['start_time']} · {details['duration']} h"
        )
        self._sum_lines[2].setText(details.get("username", ""))
        self._sum_total.setText(money(details["total_price"]))
        self._pay_button.setText(f"Pay {money(details['total_price'])}")

    def reset(self):
        self._stack.setCurrentIndex(0)
        self._error.setText("")
        self._pay_button.setEnabled(True)
        self._pay_button.setText("Pay now")
        for edit in self._card_widgets:
            edit.clear()
        self._method_combo.setCurrentText("Card")
        self._on_method_changed("Card")

    def set_processing(self, on):
        self._pay_button.setEnabled(not on)
        self._pay_button.setText("Processing…" if on else "Pay now")

    def show_confirmation(self, reference, hall_name, when, amount):
        self._confirmation_details.setText(
            f"{hall_name}\n{when}\nReference {reference} · {money(amount)}"
        )
        self._stack.setCurrentIndex(1)

    # -- validation ---------------------------------------------------------
    def _on_method_changed(self, method):
        enabled = method == "Card"
        for edit in self._card_widgets:
            edit.setEnabled(enabled)
            edit.setPlaceholderText(
                "4242 4242 4242 4242" if edit is self._card_edit and enabled else
                "MM/YY" if edit is self._expiry_edit and enabled else
                "123" if edit is self._cvv_edit and enabled else "Not needed for cash"
            )

    def _format_card(self, text):
        digits = re.sub(r"\D", "", text)[:16]
        grouped = " ".join(digits[i:i + 4] for i in range(0, len(digits), 4))
        if text != grouped:
            self._card_edit.blockSignals(True)
            self._card_edit.setText(grouped)
            self._card_edit.setCursorPosition(len(grouped))
            self._card_edit.blockSignals(False)

    def _format_expiry(self, text):
        digits = re.sub(r"\D", "", text)[:4]
        formatted = f"{digits[:2]}/{digits[2:]}" if len(digits) > 2 else digits
        if text != formatted:
            self._expiry_edit.blockSignals(True)
            self._expiry_edit.setText(formatted)
            self._expiry_edit.setCursorPosition(len(formatted))
            self._expiry_edit.blockSignals(False)

    def validate(self):
        """Return an error string, or None when payment can proceed."""
        if self._method_combo.currentText() != "Card":
            return None
        digits = re.sub(r"\D", "", self._card_edit.text())
        if len(digits) != 16:
            return "Enter the 16-digit card number (demo: 4242 4242 4242 4242)."
        match = re.fullmatch(r"(\d{2})/(\d{2})", self._expiry_edit.text())
        if not match:
            return "Enter the expiry as MM/YY."
        month, year = int(match.group(1)), 2000 + int(match.group(2))
        if not 1 <= month <= 12:
            return "That expiry month doesn't exist."
        today = date.today()
        if (year, month) < (today.year, today.month):
            return "This card has expired — use a future expiry date."
        if not re.fullmatch(r"\d{3,4}", self._cvv_edit.text()):
            return "Enter the 3-digit CVV on the back of the card."
        return None

    def show_error(self, message):
        self._error.setText(message)

    def _submit(self):
        error = self.validate()
        if error:
            self.show_error(error)
            return
        self._error.setText("")
        self.paymentRequested.emit(self._method_combo.currentText())
