# Grand Hall — Conference Hall Reservation System

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![PySide6](https://img.shields.io/badge/PySide6-Qt%206-green) ![Database](https://img.shields.io/badge/SQLite-local-lightgrey) ![License](https://img.shields.io/badge/License-MIT-yellow)

A desktop app for booking conference halls: browse halls with capacity and hourly rates, pick a date and time, see the total instantly, pay, and manage everything from one window. Built with **Python + PySide6 + SQLite** — no server, the database is a single local file created on first run.

![Dashboard with hall catalogue](docs/screenshots/02-dashboard.png)

## Features

**For members**
- Sign up / log in (separate admin sign-in tab)
- Dashboard with your upcoming bookings, total spent, next booking, and a hall catalogue you can book from in one click
- Booking flow with live price (`rate × hours`), already-booked slots for the day shown before you commit, and opening-hours checks (08:00–22:00)
- Payment by card (validated: 16-digit number, future expiry, CVV) or cash at desk, with a confirmation screen and booking reference
- My Reservations: search, reschedule (date / start / duration), or cancel — with double-booking protection on every change

**For admins**
- Admin console with three tabs: **Halls** (add / edit / delete with location and description), **All reservations** (search, filter by status, cancel or reschedule anyone's booking), **Transactions** (all payments, total revenue, CSV export)
- A hall can't be deleted while it still has upcoming bookings

**Under the hood**
- Passwords stored as salted PBKDF2 hashes (older plaintext databases are migrated and upgraded automatically)
- Overlap detection: the same hall can't be double-booked on the same day
- SQLite schema migrations and first-run demo data, so the app is explorable the moment it launches

## Screenshots

| Login | New booking |
|---|---|
| ![Login screen](docs/screenshots/01-login.png) | ![New booking](docs/screenshots/03-booking.png) |

| Payment | Confirmation |
|---|---|
| ![Payment](docs/screenshots/04-payment.png) | ![Payment confirmation](docs/screenshots/05-confirmation.png) |

| My reservations | Admin console |
|---|---|
| ![My reservations](docs/screenshots/06-my-reservations.png) | ![Admin console — halls](docs/screenshots/07-admin-halls.png) |

| Admin transactions |
|---|
| ![Admin transactions](docs/screenshots/08-admin-transactions.png) |

> Screenshots are generated from the real app with demo data — re-run `python scripts/capture_screenshots.py` after UI changes.

## Quick start

```bash
pip install -r requirements.txt
python src/main.py
```

Requires Python 3.10+. On first run the app creates `src/database.db`, seeds three sample halls, and creates two demo accounts:

| Username | Password | Role |
|---|---|---|
| `demo` | `Demo@123` | Member |
| `admin` | `Admin@123` | Administrator |

Change or delete these before sharing a real database. Anybody can also self-register from the Sign up tab (optionally as admin, for this coursework setup).

### Try the payment flow

Use the demo card `4242 4242 4242 4242`, any future expiry (e.g. `12/28`), and any 3-digit CVV — or choose **Cash at desk**.

## How booking rules work

- Halls are open **08:00–22:00**; a booking must start and end inside those hours and can't be in the past.
- Two **Confirmed** bookings for the same hall and date can't overlap in time. The booking page lists the day's booked slots, and the same check runs again at payment and on reschedule.
- Cancelling sets status to `Canceled` (the record stays for history) and frees the slot.
- Total = hall price per hour × duration. Payment creates a transaction row and a reference like `GH-000003`.

## Project structure

```
.
├── src/
│   ├── main.py               # Entry point
│   ├── app_window.py         # Main window: auth screen + sidebar shell, all handlers
│   ├── db_manager.py         # SQLite layer: accounts, halls, reservations, transactions
│   ├── theme.py              # Design tokens + shared stylesheet
│   └── pages/
│       ├── auth_page.py      # Login / admin login / sign-up
│       ├── dashboard_page.py # Stats + hall catalogue
│       ├── booking_page.py   # New booking with live price and booked slots
│       ├── payment_page.py   # Card validation + confirmation
│       ├── my_reservations_page.py
│       ├── admin_page.py     # Halls / reservations / transactions tabs
│       └── dialogs.py        # Hall form + reschedule dialogs
├── docs/
│   ├── architecture.md       # Diagrams and schema
│   └── screenshots/          # README images (generated)
├── scripts/
│   └── capture_screenshots.py
├── requirements.txt
└── README.md
```

The UI is defined in code with Qt layouts (no `.ui` files), styled from the single theme in `src/theme.py`. See [docs/architecture.md](docs/architecture.md) for the system flow and database schema.

## Database schema

| Table | Columns |
|---|---|
| `accounts` | `id`, `username` (unique), `password` (PBKDF2 hash), `is_admin` |
| `halls` | `id`, `name`, `capacity`, `price_per_hour`, `location`, `description` |
| `reservations` | `id`, `user_id` → accounts, `hall_id` → halls, `date`, `start_time`, `duration`, `status` |
| `transactions` | `id`, `user_id` → accounts, `reservation_id` → reservations, `amount`, `date` |

Databases created by the original version are upgraded in place (new columns added, plaintext passwords re-hashed on next login).

## Development

```bash
python src/main.py                        # run the app
python scripts/capture_screenshots.py     # regenerate docs/screenshots/*.png
pip install -r requirements.txt           # PySide6
```

## Roadmap

- [ ] Start-time editing and duration in My Reservations detail view
- [ ] Calendar view of a hall's month availability
- [ ] Email/order summary export for a booking
- [ ] Stronger admin provisioning (invites instead of self-signup as admin)

## License

MIT — see [LICENSE](LICENSE).
