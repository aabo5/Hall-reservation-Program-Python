"""Sign-in / sign-up screen: venue panel on the left, form card on the right."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QFrame, QLabel, QLineEdit, QPushButton,
    QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from theme import SERIF


def _field(label_text):
    label = QLabel(label_text)
    label.setObjectName("fieldLabel")
    edit = QLineEdit()
    edit.setMinimumHeight(40)
    return label, edit


class AuthPage(QWidget):
    loginRequested = Signal(str, str, bool)          # username, password, admin_only
    signupRequested = Signal(str, str, str, bool)    # username, password, confirm, is_admin

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("page")
        self._build()

    # -- construction -----------------------------------------------------
    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        body = QWidget()
        layout = __import__("PySide6.QtWidgets", fromlist=["QHBoxLayout"]).QHBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._venue_panel(), 5)
        layout.addWidget(self._form_panel(), 6)
        root.addWidget(body)
        self._show_mode("user")

    def _venue_panel(self):
        panel = QWidget()
        panel.setObjectName("venuePanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(48, 48, 48, 48)
        layout.setSpacing(14)

        mark = QLabel("GRAND HALL")
        mark.setStyleSheet(
            f'font-family: "{SERIF}"; font-size: 44px; font-weight: 700; color: #F3E9D2;'
        )
        tagline = QLabel("Conference & event reservations")
        tagline.setStyleSheet("font-size: 15px; color: #C9BFA3;")
        layout.addWidget(mark)
        layout.addWidget(tagline)
        layout.addSpacing(28)

        self._preview = QLabel("")
        self._preview.setStyleSheet("font-size: 13px; color: #A79E8C;")
        self._preview.setWordWrap(True)
        layout.addWidget(self._preview)
        layout.addStretch()
        foot = QLabel("Reserve a hall, pay once, and the room is yours — no phone calls, no paper forms.")
        foot.setStyleSheet("font-size: 13px; color: #A79E8C;")
        foot.setWordWrap(True)
        layout.addWidget(foot)
        return panel

    def set_halls_preview(self, halls):
        lines = ["Now booking"]
        for _id, name, _cap, price, *_ in halls[:3]:
            lines.append(f"·  {name} — ${price:,.0f}/hr")
        self._preview.setText("\n\n".join([lines[0]] + lines[1:]) if len(lines) > 1 else "")

    def _form_panel(self):
        panel = QWidget()
        panel.setObjectName("formPanel")
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(56, 48, 56, 48)
        outer.setAlignment(Qt.AlignVCenter)

        card = QFrame()
        card.setObjectName("card")
        card.setMaximumWidth(440)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        inner = QVBoxLayout(card)
        inner.setContentsMargins(32, 30, 32, 30)
        inner.setSpacing(16)

        heading = QLabel("Welcome")
        heading.setObjectName("pageTitle")
        heading.setStyleSheet(f'font-family: "{SERIF}"; font-size: 28px; font-weight: 700;')
        self._heading = heading
        inner.addWidget(heading)

        # mode toggle: User | Admin | Sign up
        self._toggle_group = QButtonGroup(self)
        toggle_row = QVBoxLayout()
        self._mode_buttons = {}
        row_widget = QWidget()
        from PySide6.QtWidgets import QHBoxLayout
        row = QHBoxLayout(row_widget)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        for key, text in [("user", "User login"), ("admin", "Admin login"), ("signup", "Sign up")]:
            btn = QPushButton(text)
            btn.setObjectName("secondaryButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=key: self._show_mode(k))
            self._toggle_group.addButton(btn)
            self._mode_buttons[key] = btn
            row.addWidget(btn)
        row.addStretch()
        toggle_row.addWidget(row_widget)
        inner.addLayout(toggle_row)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._login_form())
        self._stack.addWidget(self._signup_form())
        inner.addWidget(self._stack)
        inner.addWidget(self._error_label())
        outer.addWidget(card, 0, Qt.AlignCenter)
        return panel

    def _error_label(self):
        self._error = QLabel("")
        self._error.setObjectName("errorLabel")
        self._error.setWordWrap(True)
        return self._error

    def _login_form(self):
        form = QWidget()
        layout = QVBoxLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._u_label, self._username = _field("Username")
        self._p_label, self._password = _field("Password")
        self._password.setEchoMode(QLineEdit.Password)
        self._password.returnPressed.connect(self._submit_login)
        self._username.returnPressed.connect(self._submit_login)
        self._show_password = QCheckBox("Show password")
        self._show_password.toggled.connect(
            lambda on: self._password.setEchoMode(
                QLineEdit.Normal if on else QLineEdit.Password
            )
        )

        self._login_button = QPushButton("Log in")
        self._login_button.setObjectName("primaryButton")
        self._login_button.setMinimumHeight(46)
        self._login_button.clicked.connect(self._submit_login)

        hint = QLabel("Demo accounts on a fresh install:  demo / Demo@123   ·   admin / Admin@123")
        hint.setObjectName("muted")
        hint.setWordWrap(True)

        for w in (self._u_label, self._username, self._p_label, self._password,
                  self._show_password, self._login_button, hint):
            layout.addWidget(w)
        return form

    def _signup_form(self):
        form = QWidget()
        layout = QVBoxLayout(form)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        _, self._su_username = _field("Username")
        _, self._su_password = _field("Password")
        _, self._su_confirm = _field("Confirm password")
        for edit in (self._su_username, self._su_password, self._su_confirm):
            edit.setMinimumHeight(40)
        self._su_password.setEchoMode(QLineEdit.Password)
        self._su_confirm.setEchoMode(QLineEdit.Password)
        self._su_confirm.returnPressed.connect(self._submit_signup)

        self._su_admin = QCheckBox("Create an admin account (can manage halls and view payments)")

        self._signup_button = QPushButton("Create account")
        self._signup_button.setObjectName("primaryButton")
        self._signup_button.setMinimumHeight(46)
        self._signup_button.clicked.connect(self._submit_signup)

        for text in ("Username", "Password", "Confirm password"):
            lbl = QLabel(text)
            lbl.setObjectName("fieldLabel")
            layout.addWidget(lbl)
            layout.addWidget(
                {"Username": self._su_username, "Password": self._su_password,
                 "Confirm password": self._su_confirm}[text]
            )
        layout.addWidget(self._su_admin)
        layout.addWidget(self._signup_button)
        return form

    # -- behaviour --------------------------------------------------------
    def _show_mode(self, mode):
        self._mode = mode
        for key, btn in self._mode_buttons.items():
            btn.setChecked(key == mode)
            btn.setStyleSheet(
                "background-color: #A9762B; color: #FFFFFF; border: none;"
                if key == mode else ""
            )
            btn.setProperty("class", "primaryButton" if key == mode else "secondaryButton")
        if mode == "signup":
            self._stack.setCurrentIndex(1)
            self._heading.setText("Create your account")
            self._login_button.setText("Log in")
        else:
            self._stack.setCurrentIndex(0)
            self._heading.setText("Admin login" if mode == "admin" else "Welcome back")
            self._login_button.setText("Log in as admin" if mode == "admin" else "Log in")
        self._error_label_widget().setText("")

    def show_mode(self, mode):
        self._show_mode(mode)

    def prefill_username(self, username):
        self._username.setText(username)

    def _error_label_widget(self):
        return self._error

    def show_error(self, message):
        self._error.setText(message)

    def clear_passwords(self):
        self._password.clear()
        self._su_password.clear()
        self._su_confirm.clear()

    def _submit_login(self):
        self.loginRequested.emit(
            self._username.text().strip(),
            self._password.text(),
            self._mode == "admin",
        )

    def _submit_signup(self):
        self.signupRequested.emit(
            self._su_username.text().strip(),
            self._su_password.text(),
            self._su_confirm.text(),
            self._su_admin.isChecked(),
        )
        # confirm validated by the app; keep fields for correction on error

    def set_signup_error(self, message):
        self._error.setText(message)
