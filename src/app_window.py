"""Application shell: auth screen, then a sidebar window with pages.

Replaces the original multi-QDialog design (``window_manager.py``) with
one QMainWindow: sign-in first, then Dashboard / New booking /
My reservations / Admin console in a sidebar + stacked-pages layout.
"""

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from db_manager import DatabaseManager
from pages.admin_page import AdminPage
from pages.auth_page import AuthPage
from pages.booking_page import BookingPage
from pages.dashboard_page import DashboardPage
from pages.my_reservations_page import MyReservationsPage
from pages.payment_page import PaymentPage
from theme import SERIF, end_time

DB_PATH = Path(__file__).resolve().parent / "database.db"

PAGE_DASHBOARD, PAGE_BOOKING, PAGE_PAYMENT, PAGE_MY_RESERVATIONS, PAGE_ADMIN = range(5)


class AppWindow(QMainWindow):
    def __init__(self, db_path=None):
        super().__init__()
        self.db = DatabaseManager(str(db_path or DB_PATH))
        self.current_user_id = None
        self.current_username = None
        self.is_admin = False
        self._pending_booking = None

        self.setWindowTitle("Grand Hall — Conference Hall Reservations")
        self.resize(1240, 800)
        self.setMinimumSize(1020, 640)

        self._root = QStackedWidget()
        self.setCentralWidget(self._root)

        self.auth_page = AuthPage()
        self.auth_page.loginRequested.connect(self._handle_login)
        self.auth_page.signupRequested.connect(self._handle_signup)
        self._root.addWidget(self.auth_page)

        self._root.addWidget(self._build_shell())
        self._root.setCurrentWidget(self.auth_page)
        self.refresh_all(logged_out=True)

    # -- shell --------------------------------------------------------------
    def _build_shell(self):
        shell = QWidget()
        shell.setObjectName("page")
        layout = QHBoxLayout(shell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._build_sidebar())

        self._pages = QStackedWidget()
        self.dashboard_page = DashboardPage()
        self.dashboard_page.bookRequested.connect(self._on_book_hall)
        self.booking_page = BookingPage()
        self.booking_page.bookingRequested.connect(self._on_booking_requested)
        self.booking_page.slotsRequested.connect(self._on_slots_requested)
        self.payment_page = PaymentPage()
        self.payment_page.paymentRequested.connect(self._on_payment_requested)
        self.payment_page.doneRequested.connect(lambda: self._show_page(PAGE_DASHBOARD))
        self.payment_page.backRequested.connect(lambda: self._show_page(PAGE_BOOKING))
        self.my_reservations_page = MyReservationsPage()
        self.my_reservations_page.rescheduleRequested.connect(self._on_reschedule)
        self.my_reservations_page.cancelRequested.connect(self._on_cancel_reservation)
        self.admin_page = AdminPage()
        self.admin_page.saveHallRequested.connect(self._on_save_hall)
        self.admin_page.deleteHallRequested.connect(self._on_delete_hall)
        self.admin_page.cancelReservationRequested.connect(self._on_cancel_reservation)
        self.admin_page.rescheduleReservationRequested.connect(self._on_reschedule)
        for page in [
            self.dashboard_page, self.booking_page, self.payment_page,
            self.my_reservations_page, self.admin_page,
        ]:
            self._pages.addWidget(page)
        layout.addWidget(self._pages, 1)
        return shell

    def _build_sidebar(self):
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(232)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 22, 16, 18)
        layout.setSpacing(8)

        logo = QLabel("Grand Hall")
        logo.setStyleSheet(
            f'font-family: "{SERIF}"; font-size: 24px; font-weight: 700; color: #F3E9D2;'
        )
        layout.addWidget(logo)
        sub = QLabel("RESERVATIONS")
        sub.setObjectName("sidebarMuted")
        layout.addWidget(sub)
        layout.addSpacing(22)

        self._nav_group = QButtonGroup(self)
        self._nav_buttons = {}
        for page, text in [
            (PAGE_DASHBOARD, "Dashboard"),
            (PAGE_BOOKING, "New booking"),
            (PAGE_MY_RESERVATIONS, "My reservations"),
            (PAGE_ADMIN, "Admin console"),
        ]:
            btn = QPushButton(text)
            btn.setObjectName("navButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, p=page: self._show_page(p))
            self._nav_group.addButton(btn)
            self._nav_buttons[page] = btn
            layout.addWidget(btn)

        layout.addStretch()
        self._sidebar_user = QLabel("")
        self._sidebar_user.setObjectName("sidebarMuted")
        self._sidebar_user.setWordWrap(True)
        layout.addWidget(self._sidebar_user)
        layout.addSpacing(8)
        logout = QPushButton("Log out")
        logout.setObjectName("navLogout")
        logout.setCursor(Qt.PointingHandCursor)
        logout.clicked.connect(self._logout)
        layout.addWidget(logout)
        return sidebar

    # -- navigation ---------------------------------------------------------
    def _show_page(self, page):
        self._pages.setCurrentIndex(page)
        if page in self._nav_buttons:
            self._nav_buttons[page].setChecked(True)
        if page == PAGE_DASHBOARD:
            self.refresh_all()

    def _on_book_hall(self, hall_id):
        self.booking_page.preselect_hall(hall_id)
        self._show_page(PAGE_BOOKING)

    # -- auth ---------------------------------------------------------------
    def handle_login_for(self, username, password, admin_only=False) -> bool:
        """Programmatic login (used by the screenshot script and tests)."""
        account = self.db.verify_login(username, password, admin_only=admin_only)
        if not account:
            return False
        self._enter_app(account)
        return True

    def _handle_login(self, username, password, admin_only):
        if not username or not password:
            self.auth_page.show_error("Enter your username and password.")
            return
        account = self.db.verify_login(username, password, admin_only=admin_only)
        if not account:
            self.auth_page.show_error(
                "This account isn't an admin account. Use the User login tab."
                if admin_only and self.db.get_account(username)
                else "Invalid username or password."
            )
            return
        self._enter_app(account)

    def _enter_app(self, account):
        self.current_user_id, self.current_username = account[0], account[1]
        self.is_admin = bool(account[3])
        self._nav_buttons[PAGE_ADMIN].setVisible(self.is_admin)
        self._sidebar_user.setText(
            f"{self.current_username}\n{'Administrator' if self.is_admin else 'Member'}"
        )
        self.auth_page.clear_passwords()
        self._root.setCurrentIndex(1)
        self.refresh_all()
        self._show_page(PAGE_ADMIN if self.is_admin else PAGE_DASHBOARD)

    def _handle_signup(self, username, password, confirm, is_admin):
        if len(username) < 3:
            self.auth_page.set_signup_error("Username needs at least 3 characters.")
            return
        if len(password) < 6:
            self.auth_page.set_signup_error("Password needs at least 6 characters.")
            return
        if password != confirm:
            self.auth_page.set_signup_error("Passwords don't match — check the confirmation field.")
            return
        if not self.db.add_account(username, password, is_admin=is_admin):
            self.auth_page.set_signup_error("That username is already taken. Try another one.")
            return
        QMessageBox.information(
            self, "Account created",
            "Admin account created — you can now log in with the Admin tab."
            if is_admin else "Account created — welcome to Grand Hall.",
        )
        self.auth_page.show_mode("admin" if is_admin else "user")
        self.auth_page.prefill_username(username)

    def _logout(self):
        self.current_user_id = self.current_username = None
        self.is_admin = False
        self._pending_booking = None
        self.auth_page.clear_passwords()
        self._root.setCurrentIndex(0)

    # -- data refresh ---------------------------------------------------------
    def refresh_all(self, logged_out=False):
        halls = self.db.get_halls()
        self.auth_page.set_halls_preview(halls)
        if logged_out or self.current_user_id is None:
            return
        stats = self.db.get_stats(self.current_user_id)
        upcoming = [
            r for r in self.db.get_reservations_by_user(self.current_user_id)
            if r[5] == "Confirmed"
        ]
        self.dashboard_page.set_data(
            self.current_username, self.is_admin, stats, halls, upcoming
        )
        self.booking_page.set_halls(halls)
        self.my_reservations_page.set_reservations(
            self.db.get_reservations_by_user(self.current_user_id)
        )
        if self.is_admin:
            self.admin_page.set_halls(halls)
            self.admin_page.set_reservations(self.db.get_all_reservations())
            self.admin_page.set_transactions(self.db.get_transactions())

    # -- booking + payment ----------------------------------------------------
    def _on_slots_requested(self, hall_id, date_str):
        self.booking_page.set_booked_slots(self.db.get_booked_slots(hall_id, date_str))

    def _on_booking_requested(self, details):
        self.booking_page.show_error("")
        self._pending_booking = details
        summary = dict(details, username=self.current_username)
        self.payment_page.set_summary(summary)
        self._show_page(PAGE_PAYMENT)

    def _on_payment_requested(self, _method):
        if not self._pending_booking:
            return
        self.payment_page.set_processing(True)
        QTimer.singleShot(900, self._finish_payment)

    def _finish_payment(self):
        pending = self._pending_booking
        res_id, error = self.db.add_reservation(
            self.current_user_id, pending["hall_id"], pending["date"],
            pending["start_time"], pending["duration"],
        )
        self.payment_page.set_processing(False)
        if error:
            self.payment_page.show_error(
                "This slot was just taken. Go back and choose another time — you haven't been charged."
            )
            return
        txn_id = self.db.add_transaction(
            self.current_user_id, res_id, pending["total_price"]
        )
        when = (
            f"{pending['date']} · {pending['start_time']} – "
            f"{end_time(pending['start_time'], pending['duration'])} · {pending['duration']} h"
        )
        self.payment_page.show_confirmation(
            f"GH-{txn_id:06d}", pending["hall_name"], when, pending["total_price"]
        )
        self._pending_booking = None
        self.refresh_all()

    # -- reservation actions --------------------------------------------------
    def _on_reschedule(self, res_id, date_str, start_time, duration):
        ok, error = self.db.update_reservation(res_id, date_str, start_time, duration)
        if not ok:
            QMessageBox.warning(self, "Can't reschedule", error)
            return
        QMessageBox.information(self, "Rescheduled", "The booking has been moved.")
        self.refresh_all()

    def _on_cancel_reservation(self, res_id):
        answer = QMessageBox.question(
            self, "Cancel booking",
            "Cancel this booking? The hall and time will be released for others.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.db.cancel_reservation(res_id)
            self.refresh_all()

    # -- admin actions ----------------------------------------------------------
    def _on_save_hall(self, hall_id, values):
        name, capacity, price, location, description = values
        if hall_id is None:
            self.db.add_hall(name, capacity, price, location, description)
            QMessageBox.information(self, "Hall added", f"{name} is now bookable.")
        else:
            self.db.update_hall(hall_id, name, capacity, price, location, description)
            QMessageBox.information(self, "Hall updated", f"{name} has been updated.")
        self.refresh_all()

    def _on_delete_hall(self, hall_id):
        hall = self.db.get_hall(hall_id)
        name = hall[1] if hall else "this hall"
        answer = QMessageBox.question(
            self, "Delete hall",
            f"Delete {name}? Its past booking history will be removed too.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        ok, message = self.db.delete_hall(hall_id)
        if ok:
            QMessageBox.information(self, "Hall deleted", message)
        else:
            QMessageBox.warning(self, "Can't delete hall", message)
        self.refresh_all()
