# KANTEEN — school canteen pre-orders

KANTEEN is a Flask website where students choose canteen food before a break, select a pickup time, and receive a pickup code. Canteen staff manage orders, food availability and order statuses.

## Current features

### Students
- Menu, search, category filters and cart.
- Student accounts using a unique username, school class, Kazakhstan phone number and password.
- Personal student dashboard at `/account` with profile details, total/active order counts, unread notification count and recent orders.
- Student navigation links to the personal dashboard; successful registration opens it automatically.
- Existing student databases are migrated to add username and class fields without deleting existing accounts.
- Phone normalization supports formats such as `+7 777 123 45 67`, `8 777 123 45 67` and `7771234567`.
- Order history is linked to the signed-in account across devices when a persistent database is configured.
- In-site notifications are created when staff changes an account-linked order status. The My Orders page checks for new notifications every 15 seconds.
- Online checkout remains disabled until a school-approved payment provider is connected and its payment confirmation is verified server-side.

### Canteen staff
- Protected staff dashboard with orders, pickup codes, time slots and statuses.
- Search orders, manage products, stock and availability.
- Cancelling an order restores its stock.
- Staff passwords are stored as hashes and configured through environment variables.

## Database and persistent storage

KANTEEN supports two database modes:

- **Local development:** SQLite, stored in `kanteen.db`.
- **Deployment:** PostgreSQL through `DATABASE_URL` (for example, a school-approved Neon PostgreSQL database).

On Vercel, `/tmp` is temporary. Do not use the SQLite fallback for real orders: data may disappear when a function restarts or another instance handles the next request. Set `DATABASE_URL` in the Vercel project's Environment Variables before using the persistent database mode.

The app uses PostgreSQL via `psycopg`. The database schema is initialized automatically on first request. The first staff account is created from `STAFF_USERNAME` and `STAFF_PASSWORD` if those values are set.

### Free database option

Neon's Free plan currently includes PostgreSQL storage and compute allowances, with compute scaling to zero after inactivity. It is suitable for an early prototype, not a production uptime or backup guarantee. Review current limits and backup/restore options before school deployment:
- [Neon pricing](https://neon.com/pricing)
- [Neon documentation](https://neon.com/docs)

A parent, school administrator or other authorized adult should own and approve any cloud account if the provider's terms require an adult account holder. Do not put database passwords or connection strings in GitHub.

## Environment variables

Copy `.env.example` for local reference. Configure secrets in the hosting provider's environment-variable settings, not in source code.

Required for a persistent deployment:
- `SECRET_KEY` — long random Flask session secret.
- `DATABASE_URL` — PostgreSQL connection string.

Staff access:
- `STAFF_USERNAME`
- `STAFF_PASSWORD`

Other settings:
- `DATABASE_PATH` — local SQLite path only.
- `SCHOOL_UTC_OFFSET_HOURS` — defaults to Kazakhstan UTC+5.
- `PAYMENT_PROVIDER` — intentionally blank until the school approves a merchant/payment integration.

## Phone number and notification limitations

The free version does **not** send SMS or WhatsApp messages. It stores the phone number on the student account and shows status notifications inside KANTEEN. Phone ownership is not verified by an SMS code in this version, so the phone field must not be treated as proof of identity. Before real school use, the school should approve the account process and decide whether it needs a verified school identity or a paid/approved phone verification provider.

Notifications are stored in PostgreSQL, so they remain available after a site restart when `DATABASE_URL` is configured. They are not delivered while the student is offline as SMS/push messages; the student sees them after opening KANTEEN.

## Local setup

Python 3.10+ is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pytest
python app.py
```

Open http://127.0.0.1:5000. Without `DATABASE_URL`, local SQLite is used.

## Tests

```bash
python -m pytest
```

Tests cover phone registration/login, the unpaid-checkout guard and creation of in-site notifications when staff changes an order status. PostgreSQL should also be tested against a separate non-production database before deployment.

## Deployment checklist

1. Connect a PostgreSQL database and set `DATABASE_URL` in Vercel Environment Variables.
2. Set `SECRET_KEY`, `STAFF_USERNAME` and `STAFF_PASSWORD`.
3. Redeploy after setting the variables.
4. Check student registration, sign-in, order history, staff status changes and notification visibility.
5. Arrange a backup/export procedure before using real student data.
6. Keep Kaspi/payment disabled until the school has an approved merchant account and a provider-supported server-side payment confirmation flow.

## Privacy and school approval

Phone numbers and order history are personal information. Collect only what the school approves, restrict access to staff who need it, and do not test with real student data in a public repository. The school should approve the privacy notice, retention period, account verification method, database owner and backup process before a real launch.


## Quick user guide

The website includes a bilingual **Guide** page at `/guide` for students and canteen staff. It explains account creation, ordering, pickup codes, order-status notifications, staff order/menu management, persistent database requirements and the current payment limitations.

