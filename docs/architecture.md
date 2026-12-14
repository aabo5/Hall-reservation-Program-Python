# Architecture Overview

## System Flow

```mermaid
flowchart TD
    A[src/main.py] --> B[src/app_window.py\nAppWindow]
    B --> C[src/pages/*.py\nAuth · Dashboard · Booking\nPayment · Reservations · Admin]
    B --> D[db_manager.DatabaseManager]
    D --> E[(SQLite src/database.db)]
    C --> F[src/theme.py\nshared stylesheet]
```

The app is one `QMainWindow`. Before login it shows the auth screen
(user login, admin login, sign-up — one page with a mode toggle).
After login the same window shows a sidebar shell with a stacked set
of pages. There is no `.ui` XML anymore: every screen is built with
Qt layouts in code and styled from `theme.py`.

## Booking Rules

Enforced in `db_manager.py` (`_validate_slot` + `_conflict`) and again
in the UI:

- Date must be today or later; bookings must fit inside 08:00–22:00.
- Two `Confirmed` reservations for the same hall and date may not
  overlap in `[start, start + duration)`.
- Rescheduling excludes the reservation being moved from the check.
- A hall with upcoming confirmed bookings cannot be deleted.

## Database Schema

```mermaid
erDiagram
    accounts {
        int id PK
        string username UK
        string password "PBKDF2 hash"
        boolean is_admin
    }
    halls {
        int id PK
        string name
        int capacity
        float price_per_hour
        string location
        string description
    }
    reservations {
        int id PK
        int user_id FK
        int hall_id FK
        string date
        string start_time
        int duration
        string status
    }
    transactions {
        int id PK
        int user_id FK
        int reservation_id FK
        float amount
        string date
    }
    accounts ||--o{ reservations : "makes"
    halls ||--o{ reservations : "booked in"
    accounts ||--o{ transactions : "pays"
    reservations ||--o{ transactions : "recorded in"
```

Older databases (created by the original version) are migrated in
`DatabaseManager._migrate()`: missing `location`, `description` and
`start_time` columns are added, and plaintext passwords are re-hashed
with PBKDF2 on the next successful login.

## File Roles

| File | Purpose |
|---|---|
| `src/main.py` | Entry point: QApplication, Fusion style, theme, shows `AppWindow`. |
| `src/app_window.py` | Main window: auth stack + sidebar shell, navigation, login/signup/logout, booking→payment flow, admin actions. |
| `src/db_manager.py` | All SQL: accounts (hashed passwords), halls, reservations (overlap checks), transactions, stats, seeding, migrations. |
| `src/theme.py` | Palette tokens and the shared QSS stylesheet (limestone / walnut / brass). |
| `src/pages/auth_page.py` | Sign-in screen: venue panel + form card (user / admin / sign-up modes). |
| `src/pages/dashboard_page.py` | Greeting, stats cards, hall catalogue with Book buttons. |
| `src/pages/booking_page.py` | Hall/date/start/duration form, live total, booked-slots list. |
| `src/pages/payment_page.py` | Summary, card validation/formatting, processing + confirmation views. |
| `src/pages/my_reservations_page.py` | Own bookings table with search, reschedule, cancel. |
| `src/pages/admin_page.py` | Tabs: halls CRUD, all reservations, transactions + CSV export. |
| `src/pages/dialogs.py` | Hall form dialog and reschedule dialog. |
| `scripts/capture_screenshots.py` | Drives the real app with demo data and regenerates `docs/screenshots/`. |
