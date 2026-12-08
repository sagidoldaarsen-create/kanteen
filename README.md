# KANTEEN – school canteen pre-orders

KANTEEN is a small website where students in Grades 7–10 order canteen food **before** a break, choose a
pickup time, and get a short **pickup code**. At the break they show the code at the counter and collect
their food instead of waiting in a long queue. Canteen staff log in to see the orders, change their status,
and manage the menu and stock.

This is a school demo project, built with Python, Flask and SQLite.

---

## Features

**Students**
- Customer menu with exactly four items: Toast Plus (700 ₸), Pizza (1,000 ₸), Drink (300 ₸) and Ice Cream (500 ₸). These prices are temporary and are managed by staff.
- Each menu item has its own illustration, description, stock and an **Add** button.
- Category filters (All / Meals / Snacks / Drinks) and a search box. They work instantly with JavaScript and
  also without it, because the server filters too.
- Sold-out items are greyed out with a disabled button. The server also refuses them.
- Cart: add items, change quantities (− / + buttons or by typing), remove items, see subtotals and the total
- Checkout: optional first name or nickname, plus a pickup break for **today or tomorrow**
  - Breaks that have already started or are full are disabled
- Confirmation page with a 4-character pickup code, the pickup time, the status and the total
- **My Orders** page currently shows orders made in this browser session. This is not yet a cross-device customer account.
- Clear note that **online payment is not connected**. Students pay at the counter. No card details are
  ever asked for.

**Staff** (login required)
- Orders for today or tomorrow (or any date), filtered by status, with the items, pickup code, pickup time and name
- Change status: Order placed → Preparing → Ready for pickup → Picked up
- Cancel an order. Its items go back into stock. "Picked up" and "Cancelled" orders cannot be changed again.
- Products: change price and stock, mark an item available or sold out, and add new products. Older menu products are hidden rather than deleted so historical order records remain intact.
- Daily dashboard summary: orders placed, revenue from orders marked Picked up, and orders handed over.
- Search visible orders by pickup code, customer name or product name.

**Reliability and security**
- Prices, stock and totals are always rechecked on the server. Totals sent by the browser are ignored.
- Creating an order and reducing stock happen in **one database transaction** (`BEGIN IMMEDIATE … COMMIT`),
  so the app can't sell more than it has or overbook a break
- Pickup breaks are stored in the database with a **capacity** (5, 8 or 15 orders)
- Staff passwords are stored as **hashes** (Werkzeug `scrypt`), never as plain text
- **CSRF protection** on every form (a secret token in each form, checked on every POST)
- Secrets come from **environment variables**, so no real passwords are written in the code
- Friendly error pages for 400, 404 and 500 errors

## Pickup breaks

Only these break windows are used (lessons are never pickup times):

| Break | Capacity (orders) |
|---|---|
| 10:05–10:15, 10:15–10:25, 10:25–10:35 | 8 each |
| 11:15–11:20 | 5 |
| 12:00–12:15, 12:15–12:30, 12:30–12:45 (lunch) | 15 each |
| 13:25–13:30, 14:10–14:15, 14:55–15:00 | 5 each |

You can change the capacities in the `PICKUP_SLOTS` list in `app.py`. That list is only used when the
database is first created. To use new numbers, delete `kanteen.db`.

---

## Setup (on your computer)

You need **Python 3.10 or newer**.

```bash
cd KANTEEN_Project
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements-dev.txt      # Flask + pytest
```

## Staff account (do this once)

There is **no built-in admin password**. Choose one of these two ways.

**Option A – environment variables.** The first staff account is created automatically on start-up:

```bash
# macOS/Linux
export SECRET_KEY="any-long-random-text"
export STAFF_USERNAME="canteen"
export STAFF_PASSWORD="choose-a-strong-password"

# Windows PowerShell
$env:SECRET_KEY="any-long-random-text"
$env:STAFF_USERNAME="canteen"
$env:STAFF_PASSWORD="choose-a-strong-password"
```

**Option B – the helper script.** It asks for a username and password (at least 8 characters):

```bash
python create_admin.py
```

Running it again with an existing username **resets that user's password**.

To make a long random `SECRET_KEY`, run `python -c "import secrets; print(secrets.token_hex(32))"`.

## Run the app

```bash
python app.py
```

Open <http://127.0.0.1:5000>. The staff area is at **Staff** in the menu (`/staff`).
The database file `kanteen.db` is created automatically in the project folder, with the sample menu and
pickup breaks. To start fresh, stop the app and delete `kanteen.db`.

Optional settings: `DATABASE_PATH` (where to store the database), `SCHOOL_UTC_OFFSET_HOURS`
(default `5`, Kazakhstan time), and `FLASK_DEBUG=1` (detailed errors while developing).

## Run the tests

```bash
python -m pytest
```

The repository currently does not include the test suite described in the earlier project report. Run a local smoke test before deployment and add/restore automated tests before using this for real orders.

---

## How "My Orders" knows which orders are yours (and its limits)

KANTEEN does not ask students to log in. The first time someone uses the site, the app creates a
**random ID** (`student_token`) and stores it in the browser's **signed session cookie**. Every order saves
that ID. "My Orders" shows only the orders with your browser's ID, and the confirmation page returns
"not found" for someone else's order.

Limitations:
- If you **clear cookies**, use **private/incognito mode**, or switch to **another phone or browser**, you won't
  see your earlier orders there. The pickup code still works at the counter.
- If two students share one browser, they share one "My Orders" list.
- The ID is not a real login. A real school version should use the school's own student login (for example
  Google or Microsoft school accounts).
- The cookie expires when the browser is closed (Flask's default).

## Project structure

```
KANTEEN_Project/
  app.py               all routes, database code and logic (one file)
  create_admin.py      creates or resets a staff account
  requirements.txt     packages needed to run (Flask)
  requirements-dev.txt packages needed for testing (adds pytest)
  pytest.ini           pytest settings
  README.md, DEVELOPMENT_LOG.md, MYP_EXPLANATION.md, TEST_REPORT.md
  templates/           HTML pages (Jinja): base, index, cart, checkout,
                       confirmation, orders, login, admin, error
  public/
    css/style.css      all styles (mobile-first)
    js/app.js          instant filters and staff order search
    images/            local SVG food illustrations
```

Flask is set up with `template_folder="templates"`, `static_folder="public"` and `static_url_path=""`, so
`public/css/style.css` is served at `/css/style.css`. That is the same address Vercel uses for files in `public/`.

---

## Deploying to Vercel

> **Important limitation, please read first.** On Vercel the app runs as a serverless function.
> Vercel's documentation says that functions have a **read-only filesystem**, with only a writable `/tmp`
> scratch space, and that **files in `/tmp` belong to a single function instance**. Vercel also says plainly
> that SQLite **can't be used** with Vercel for permanent storage. So on Vercel, KANTEEN stores its database
> at `/tmp/kanteen.db`, and:
> - orders, stock changes and staff accounts can **disappear** whenever the instance restarts or scales down
> - if Vercel runs **two instances at once**, each has its **own separate database**, so a student's order
>   might not appear in the staff dashboard
>
> A Vercel deployment is fine for **showing the design** to a teacher. It is **not** a reliable way to
> run a real canteen.

Steps (checked against Vercel's Flask documentation, November 2026):

1. Put the contents of `KANTEEN_Project` at the root of a GitHub repository. Vercel finds the Flask `app` in
   `app.py` automatically, so no `vercel.json` is needed. Files in `public/` are served from Vercel's CDN.
2. On vercel.com: **Add New → Project → Import** your repository. Alternatively, install the CLI with
   `npm i -g vercel` and run `vercel` in the folder.
3. In **Project → Settings → Environment Variables**, add `SECRET_KEY`, `STAFF_USERNAME` and
   `STAFF_PASSWORD`. `SECRET_KEY` is **required** on Vercel. Without it, each instance makes its own key, and
   carts and logins break.
4. Deploy. With the CLI, run `vercel --prod`.
5. Open the URL and check the menu, place an order and log in as staff.

Vercel sets the `VERCEL` environment variable itself. The app sees it and then uses `/tmp/kanteen.db` and
secure (HTTPS-only) cookies.

**This project has not been deployed by the AI assistant that built it.** No public URL exists until you deploy it.

### For permanent storage

A real deployment needs a **managed database server**, for example **PostgreSQL** from the Vercel Marketplace
(such as Neon or Supabase) or any school-approved hosted database. This would mean replacing the `sqlite3`
code in `app.py` with a PostgreSQL driver (for example `psycopg`) and setting a `DATABASE_URL` variable. The
tables and SQL would stay mostly the same. A simpler option is a normal server or a host with a persistent
disk (for example a school server or PythonAnywhere), where SQLite keeps working as it does now.

---

## Limitations and what would need a school-approved service

- **Payment:** online payment is **not connected**. Students pay at the counter. Real online payment would
  need a school-approved payment provider (for example a Kaspi or bank integration), with its own contract
  and security review.
- **Customer accounts:** individual registration/login and cross-device order history are not implemented yet. They must be built on a persistent shared database; adding account tables to the current Vercel `/tmp` SQLite database would make accounts disappear and would not meet the requirement. Set up a school-approved PostgreSQL database first, then migrate the app and implement customer authentication.
- **Storage on Vercel:** temporary only (see above).
- **School days:** the app lets students order for today or tomorrow. It does not know about weekends or
  holidays.
- **Staff login:** there is no limit on login attempts and no "forgot password". Use `create_admin.py` to
  reset a password.
- **Product photos:** the food pictures are simple drawings in `public/images`. New products added by staff
  get a plain placeholder picture.
- **Load:** SQLite and Flask's built-in server are fine for a demo. A whole school would need a proper
  hosting setup.


## Student email accounts (new development branch)

- Students can register with an email address and password.
- Email ownership is verified with a one-time 6-digit code that expires after 10 minutes and is limited to five attempts.
- Passwords and verification codes are stored as password hashes.
- Student order history is associated with the verified account ID, not just a browser cookie.
- SMTP must be configured by the school/project administrator using the environment variables below. Do not commit real credentials.

Required email environment variables:
- `SMTP_HOST`
- `SMTP_PORT` (587 for STARTTLS or 465 for SSL)
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_FROM`

## Online payment status

Online payment is deliberately disabled in this build. The payment-provider setting is intentionally blank until the school approves a merchant account and confirms the exact Kaspi/payment product and settlement process. KANTEEN must not create kitchen orders before a successful server-side payment confirmation. No card data is collected or stored by this app. Do not set a fake payment-success flag or accept screenshots as payment confirmation.

## Important deployment blocker

The current Vercel fallback database is `/tmp/kanteen.db`, which is temporary. Student accounts, verification requests, and orders are **not production-safe on Vercel until a persistent database is connected**. This branch is a development foundation and must not be merged for real school use until persistent storage, backup/restore, email delivery, and account access controls are tested. The existing app still uses SQLite; simply adding SMTP variables does not make the database persistent.
