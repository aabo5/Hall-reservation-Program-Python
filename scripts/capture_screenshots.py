"""Capture README screenshots by driving the real application.

Creates a throwaway database with demo data, walks through login ->
dashboard -> booking -> payment -> admin, and saves each screen to
docs/screenshots/. Re-run any time the UI changes:

    python scripts/capture_screenshots.py
"""

import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication  # noqa: E402

from app_window import PAGE_ADMIN, PAGE_BOOKING, PAGE_DASHBOARD, PAGE_MY_RESERVATIONS, AppWindow  # noqa: E402
from db_manager import DatabaseManager  # noqa: E402
from theme import STYLESHEET  # noqa: E402

OUT_DIR = ROOT / "docs" / "screenshots"


def pump(app, seconds=0.35):
    end = time.time() + seconds
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    db_path = tempfile.mktemp(suffix=".db")
    db = DatabaseManager(db_path)

    # Demo bookings so stats, slots and tables look lived-in.
    demo_id = db.get_account("demo")[0]
    halls = db.get_halls()
    today = date.today()
    bookings = [
        (halls[0][0], (today + timedelta(days=2)).isoformat(), "10:00", 3),
        (halls[1][0], (today + timedelta(days=5)).isoformat(), "14:00", 2),
        (halls[2][0], (today - timedelta(days=3)).isoformat(), "09:00", 4),
    ]
    for hall_id, day, start, hours in bookings:
        res_id, _ = db.add_reservation(demo_id, hall_id, day, start, hours)
        if res_id:
            price = next(h[3] for h in halls if h[0] == hall_id)
            db.add_transaction(demo_id, res_id, price * hours)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    window = AppWindow(db_path=db_path)
    window.resize(1240, 800)
    window.show()
    pump(app, 0.6)

    def snap(name):
        pump(app, 0.5)
        window.update()
        pump(app, 0.3)
        window.repaint()
        pump(app, 0.2)
        window.grab().save(str(OUT_DIR / name))
        print("saved", name)

    snap("01-login.png")

    assert window.handle_login_for("demo", "Demo@123"), "demo login failed"
    window._show_page(PAGE_DASHBOARD)
    snap("02-dashboard.png")

    window._sidebar_user.setText("demo\nMember")  # already set; harmless
    window._show_page(PAGE_BOOKING)
    window.booking_page.preselect_hall(halls[0][0])
    pump(app, 0.4)
    snap("03-booking.png")

    window._on_booking_requested({
        "hall_id": halls[0][0], "hall_name": halls[0][1],
        "date": (today + timedelta(days=9)).isoformat(),
        "start_time": "11:00", "duration": 3,
        "total_price": halls[0][3] * 3,
    })
    window.payment_page._card_edit.setText("4242 4242 4242 4242")
    window.payment_page._expiry_edit.setText("12/28")
    window.payment_page._cvv_edit.setText("123")
    snap("04-payment.png")

    window.payment_page._pay_button.click()
    pump(app, 1.6)  # processing timer (900 ms) + confirmation
    snap("05-confirmation.png")

    window._show_page(PAGE_MY_RESERVATIONS)
    snap("06-my-reservations.png")

    window._logout()
    assert window.handle_login_for("admin", "Admin@123", admin_only=True), "admin login failed"
    window._show_page(PAGE_ADMIN)
    snap("07-admin-halls.png")

    window.admin_page._tabs.setCurrentIndex(2)
    snap("08-admin-transactions.png")

    window.close()
    print("done:", OUT_DIR)


if __name__ == "__main__":
    main()
