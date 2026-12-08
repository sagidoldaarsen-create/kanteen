"""
KANTEEN - a school canteen pre-order web app.

Students choose food, put it in a cart, pick a break time and get a short
pickup code. Canteen staff log in to see orders, change their status and
manage the menu.

Main ideas used in this file:
  * Flask      - handles web pages (routes) and forms
  * SQLite     - a small database stored in one file (kanteen.db)
  * lists      - sample menu, pickup slots, cart lines, order statuses
  * loops      - building the cart, checking stock, filtering the menu

Run locally with:  python app.py   then open http://127.0.0.1:5000
"""

import os
import re
import secrets
import sqlite3

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    psycopg = None
    dict_row = None
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import (
    Flask,
    abort,
    jsonify,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

# ---------------------------------------------------------------------------
# 1. App setup
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Templates live in "templates/". Static files (CSS, JS, images) live in
# "public/" because Vercel serves the public/ folder automatically.
# static_url_path="" means public/css/style.css is available at /css/style.css
# both locally and on Vercel.
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "public"),
    static_url_path="",
)


def default_database_path():
    """Local SQLite fallback; production should configure DATABASE_URL."""
    if os.environ.get("DATABASE_PATH"):
        return os.environ["DATABASE_PATH"]
    if os.environ.get("VERCEL"):
        return "/tmp/kanteen.db"
    return os.path.join(BASE_DIR, "kanteen.db")


secret_key = os.environ.get("SECRET_KEY")
if not secret_key:
    # Fine for a quick local demo. For a real deployment always set SECRET_KEY,
    # otherwise everyone is logged out each time the server restarts.
    secret_key = secrets.token_hex(32)
    print("WARNING: SECRET_KEY is not set. Using a random temporary key.")

app.config.update(
    SECRET_KEY=secret_key,
    DATABASE=default_database_path(),
    DATABASE_URL=os.environ.get("DATABASE_URL", "").strip(),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=bool(os.environ.get("VERCEL")),
)

# Kazakhstan uses UTC+5. Change with SCHOOL_UTC_OFFSET_HOURS if needed.
SCHOOL_TIMEZONE = timezone(timedelta(hours=int(os.environ.get("SCHOOL_UTC_OFFSET_HOURS", "5"))))

# ---------------------------------------------------------------------------
# 2. Fixed lists used by the app
# ---------------------------------------------------------------------------

CATEGORIES = ["Meals", "Snacks", "Drinks"]

# The five order statuses, in the order an order normally moves through them.
STATUSES = ["Order placed", "Preparing", "Ready for pickup", "Picked up", "Cancelled"]
FINAL_STATUSES = ["Picked up", "Cancelled"]  # these cannot be changed again

MAX_QUANTITY_PER_ITEM = 10  # nobody needs 50 pancakes in one break
MAX_NAME_LENGTH = 30

# Customer menu agreed for the feedback update. Prices are temporary.
SAMPLE_PRODUCTS = [
    {"name": "Toast Plus", "description": "Toasted bread with a delicious filling.",
     "price": 700, "category": "Snacks", "stock": 25, "image": "toast-plus.svg"},
    {"name": "Pizza", "description": "A warm, cheesy slice of pizza.",
     "price": 1000, "category": "Meals", "stock": 20, "image": "pizza.svg"},
    {"name": "Drink", "description": "A refreshing cold drink.",
     "price": 300, "category": "Drinks", "stock": 30, "image": "drink.svg"},
    {"name": "Ice Cream", "description": "A sweet, cool treat.",
     "price": 500, "category": "Snacks", "stock": 20, "image": "ice-cream.svg"},
]

# The ONLY pickup windows: school breaks (start, end, label, capacity).
# Capacity = how many orders can be collected in that break.
PICKUP_SLOTS = [
    ("10:05", "10:15", "Morning break", 8),
    ("10:15", "10:25", "Morning break", 8),
    ("10:25", "10:35", "Morning break", 8),
    ("11:15", "11:20", "Short break", 5),
    ("12:00", "12:15", "Lunch", 15),
    ("12:15", "12:30", "Lunch", 15),
    ("12:30", "12:45", "Lunch", 15),
    ("13:25", "13:30", "Short break", 5),
    ("14:10", "14:15", "Short break", 5),
    ("14:55", "15:00", "Short break", 5),
]

# Letters and digits that are hard to confuse (no O/0, I/1, S/5, B/8...)
CODE_ALPHABET = "ACDEFGHJKMNPQRTUVWXY34679"


class OrderError(Exception):
    """Raised when an order cannot be placed (for example, sold out)."""


# ---------------------------------------------------------------------------
# 3. Database helpers
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    price INTEGER NOT NULL CHECK (price >= 0),
    category TEXT NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    is_available INTEGER NOT NULL DEFAULT 1,
    image TEXT NOT NULL DEFAULT 'placeholder.svg'
);

CREATE TABLE IF NOT EXISTS pickup_slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    label TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity >= 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_token TEXT NOT NULL,
    student_name TEXT NOT NULL DEFAULT '',
    pickup_slot_id INTEGER NOT NULL REFERENCES pickup_slots(id),
    pickup_date TEXT NOT NULL,
    pickup_code TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'Order placed',
    total INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    product_name TEXT NOT NULL,
    unit_price INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0)
);

CREATE TABLE IF NOT EXISTS staff_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student_accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phone TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    phone_verified_at TEXT,
    username TEXT,
    class_name TEXT
);

CREATE TABLE IF NOT EXISTS student_notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL REFERENCES student_accounts(id),
    order_id INTEGER REFERENCES orders(id),
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    read_at TEXT
);
"""

_initialized_databases = set()  # connection targets whose schema has been initialized


class HybridRow(dict):
    def __getitem__(self, key):
        return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


class PostgresCursor:
    def __init__(self, cursor):
        self.cursor = cursor
        self.rowcount = cursor.rowcount

    def fetchone(self):
        row = self.cursor.fetchone()
        return HybridRow(row) if row is not None else None

    def fetchall(self):
        return [HybridRow(row) for row in self.cursor.fetchall()]


class PostgresConnection:
    """Compatibility layer for parameterized SQL shared with SQLite."""
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, params=()):
        sql = sql.replace("BEGIN IMMEDIATE", "BEGIN").replace("?", "%s")
        return PostgresCursor(self.connection.execute(sql, params))

    def executescript(self, script):
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def close(self):
        self.connection.close()


def connect_db(path):
    if str(path).startswith(("postgres://", "postgresql://")):
        if psycopg is None:
            raise RuntimeError("Install psycopg to use DATABASE_URL.")
        return PostgresConnection(psycopg.connect(path, autocommit=True, row_factory=dict_row))
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


DB_ERRORS = (sqlite3.Error,) + ((psycopg.Error,) if psycopg else ())
DB_INTEGRITY_ERRORS = (sqlite3.IntegrityError,) + ((psycopg.IntegrityError,) if psycopg else ())


def init_db(conn):
    """Create the tables and add sample data when the database is empty."""
    if isinstance(conn, PostgresConnection):
        pg_schema = SCHEMA.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY")
        conn.executescript(pg_schema)
        order_columns = {row["column_name"] for row in conn.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'orders'"
        ).fetchall()}
        if "student_id" not in order_columns:
            conn.execute("ALTER TABLE orders ADD COLUMN IF NOT EXISTS student_id BIGINT REFERENCES student_accounts(id)")
        student_columns = {row["column_name"] for row in conn.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'student_accounts'"
        ).fetchall()}
        if "username" not in student_columns:
            conn.execute("ALTER TABLE student_accounts ADD COLUMN IF NOT EXISTS username TEXT")
        if "class_name" not in student_columns:
            conn.execute("ALTER TABLE student_accounts ADD COLUMN IF NOT EXISTS class_name TEXT")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS student_accounts_username_lower_idx ON student_accounts (LOWER(username)) WHERE username IS NOT NULL")
    else:
        # Execute statements individually: sqlite3.executescript() implicitly
        # commits an open transaction, defeating the initialization lock below.
        for statement in SCHEMA.split(";"):
            if statement.strip():
                conn.execute(statement)
        order_columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders)").fetchall()}
        if "student_id" not in order_columns:
            conn.execute("ALTER TABLE orders ADD COLUMN student_id INTEGER REFERENCES student_accounts(id)")
        student_columns = {row["name"] for row in conn.execute("PRAGMA table_info(student_accounts)").fetchall()}
        if "username" not in student_columns:
            conn.execute("ALTER TABLE student_accounts ADD COLUMN username TEXT")
        if "class_name" not in student_columns:
            conn.execute("ALTER TABLE student_accounts ADD COLUMN class_name TEXT")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS student_accounts_username_lower_idx ON student_accounts (LOWER(username)) WHERE username IS NOT NULL")

    if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        for item in SAMPLE_PRODUCTS:  # loop over the sample menu list
            conn.execute(
                "INSERT INTO products (name, description, price, category, stock, image) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (item["name"], item["description"], item["price"],
                 item["category"], item["stock"], item["image"]),
            )

    sync_feedback_menu(conn)

    if conn.execute("SELECT COUNT(*) FROM pickup_slots").fetchone()[0] == 0:
        for start, end, label, capacity in PICKUP_SLOTS:
            conn.execute(
                "INSERT INTO pickup_slots (start_time, end_time, label, capacity) "
                "VALUES (?, ?, ?, ?)",
                (start, end, label, capacity),
            )

    # First staff account comes from environment variables (never hardcoded).
    username = os.environ.get("STAFF_USERNAME", "").strip()
    password = os.environ.get("STAFF_PASSWORD", "")
    if username and password:
        existing = conn.execute(
            "SELECT id FROM staff_users WHERE username = ?", (username,)
        ).fetchone()
        if existing is None:
            create_staff_user(conn, username, password)


def sync_feedback_menu(conn):
    """Apply the agreed four-item menu once, preserving order history and later staff edits."""
    applied = conn.execute(
        "SELECT value FROM app_settings WHERE key = 'feedback_menu_v1'"
    ).fetchone()
    if applied:
        return

    names = {item["name"] for item in SAMPLE_PRODUCTS}
    for item in SAMPLE_PRODUCTS:
        existing = conn.execute(
            "SELECT id FROM products WHERE name = ? ORDER BY id LIMIT 1",
            (item["name"],),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE products SET description = ?, price = ?, category = ?, "
                "is_available = 1, image = ? WHERE id = ?",
                (item["description"], item["price"], item["category"],
                 item["image"], existing["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO products (name, description, price, category, stock, image) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (item["name"], item["description"], item["price"],
                 item["category"], item["stock"], item["image"]),
            )

    # Keep old rows for order history, but hide them from customers.
    placeholders = ",".join("?" for _ in names)
    conn.execute(
        f"UPDATE products SET is_available = 0 WHERE name NOT IN ({placeholders})",
        tuple(names),
    )
    conn.execute(
        "INSERT INTO app_settings (key, value) VALUES ('feedback_menu_v1', '1')"
    )


def create_staff_user(conn, username, password):
    """Save a staff user with a HASHED password (the real password is never stored)."""
    conn.execute(
        "INSERT INTO staff_users (username, password_hash, created_at) VALUES (?, ?, ?)",
        (username, generate_password_hash(password), get_now().isoformat(timespec="seconds")),
    )


def initialize_database(conn, path):
    """Initialize each database once, safely across concurrent server instances."""
    if path in _initialized_databases:
        return

    if isinstance(conn, PostgresConnection):
        # The process-local set avoids repeated checks, while this session lock
        # serializes cold starts across separate Vercel/server worker instances.
        lock_id = 724116203
        conn.execute("SELECT pg_advisory_lock(?)", (lock_id,))
        try:
            # Another worker may have initialized the schema while we waited.
            if path not in _initialized_databases:
                init_db(conn)
                _initialized_databases.add(path)
        finally:
            conn.execute("SELECT pg_advisory_unlock(?)", (lock_id,))
        return

    # Keep SQLite schema creation and seed data atomic as well.
    conn.execute("BEGIN IMMEDIATE")
    try:
        if path not in _initialized_databases:
            init_db(conn)
        conn.execute("COMMIT")
        _initialized_databases.add(path)
    except Exception:
        conn.execute("ROLLBACK")
        raise


def get_db():
    """Return the database connection for the current request."""
    if "db" not in g:
        path = app.config.get("DATABASE_URL") or app.config["DATABASE"]
        g.db = connect_db(path)
        initialize_database(g.db, path)
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# ---------------------------------------------------------------------------
# 4. Small helper functions
# ---------------------------------------------------------------------------

def get_now():
    """Current date and time at school. (Tests replace this function.)"""
    return datetime.now(SCHOOL_TIMEZONE)


@app.template_filter("tenge")
def format_tenge(amount):
    """1400 -> '1 400 ₸'"""
    return f"{int(amount):,}".replace(",", " ") + " ₸"


def is_sold_out(product):
    return product["stock"] <= 0 or not product["is_available"]


def parse_int(value, default=None):
    """Turn form text into a whole number, or return default if it is not one."""
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def safe_next_url(value, fallback):
    """Only allow redirects to pages on this site (stops tricky links)."""
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return fallback


def get_student_token():
    """A random ID saved in the browser's session cookie.

    This is how the demo knows which orders belong to "you" without asking
    for any personal information. See README for its limitations.
    """
    if "student_token" not in session:
        session["student_token"] = secrets.token_urlsafe(16)
    return session["student_token"]


def get_cart():
    """The cart is a dictionary in the session: {"product_id": quantity}."""
    return session.get("cart", {})


def save_cart(cart):
    session["cart"] = cart
    session.modified = True


def build_cart_lines(db, cart):
    """Turn the cart dictionary into a list of lines with prices from the DATABASE.

    We never trust prices or totals sent by the browser.
    """
    lines = []
    total = 0
    item_count = 0
    for product_id, quantity in cart.items():
        product = db.execute(
            "SELECT * FROM products WHERE id = ?", (int(product_id),)
        ).fetchone()
        if product is None:
            continue  # product was deleted - skip it
        subtotal = product["price"] * quantity
        problem = ""
        if is_sold_out(product):
            problem = "Sold out"
        elif quantity > product["stock"]:
            problem = f"Only {product['stock']} left"
        lines.append({
            "product": product,
            "quantity": quantity,
            "subtotal": subtotal,
            "problem": problem,
        })
        total += subtotal
        item_count += quantity
    return lines, total, item_count


def make_pickup_code(db):
    """Create a short random code like 'K7HQ' that is not used yet."""
    for _ in range(50):
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(4))
        used = db.execute("SELECT 1 FROM orders WHERE pickup_code = ?", (code,)).fetchone()
        if used is None:
            return code
    raise OrderError("Could not create a pickup code. Please try again.")


def count_booked(db, slot_id, pickup_date):
    """How many active (not cancelled) orders a slot already has on a date."""
    return db.execute(
        "SELECT COUNT(*) FROM orders WHERE pickup_slot_id = ? AND pickup_date = ? "
        "AND status != 'Cancelled'",
        (slot_id, pickup_date),
    ).fetchone()[0]


def pickup_days():
    """Students can order for today or tomorrow."""
    today = get_now().date()
    tomorrow = today + timedelta(days=1)
    return [
        {"date": today.isoformat(), "label": "Today, " + today.strftime("%d %b")},
        {"date": tomorrow.isoformat(), "label": "Tomorrow, " + tomorrow.strftime("%d %b")},
    ]


def slot_has_started(slot, pickup_date):
    """True if the break has already started (you can't order for the past)."""
    now = get_now()
    if pickup_date != now.date().isoformat():
        return pickup_date < now.date().isoformat()
    return slot["start_time"] <= now.strftime("%H:%M")


def slot_choices(db):
    """List of days, each with its slots and how many places are left."""
    slots = db.execute("SELECT * FROM pickup_slots ORDER BY start_time").fetchall()
    days = []
    for day in pickup_days():
        choices = []
        for slot in slots:
            booked = count_booked(db, slot["id"], day["date"])
            places_left = max(slot["capacity"] - booked, 0)
            started = slot_has_started(slot, day["date"])
            choices.append({
                "slot": slot,
                "value": f"{day['date']}|{slot['id']}",
                "places_left": places_left,
                "disabled": started or places_left == 0,
                "reason": "Started" if started else ("Full" if places_left == 0 else ""),
            })
        days.append({"day": day, "choices": choices})
    return days


def next_pickup_slot(db):
    """The next break today that has not started yet (shown on the home page)."""
    now_hm = get_now().strftime("%H:%M")
    return db.execute(
        "SELECT * FROM pickup_slots WHERE start_time > ? ORDER BY start_time LIMIT 1",
        (now_hm,),
    ).fetchone()


def restore_stock(db, order_id):
    """Put the items of a cancelled order back into stock."""
    items = db.execute(
        "SELECT product_id, quantity FROM order_items WHERE order_id = ?", (order_id,)
    ).fetchall()
    for item in items:
        db.execute(
            "UPDATE products SET stock = stock + ? WHERE id = ?",
            (item["quantity"], item["product_id"]),
        )


def place_order(db, student_token, student_name, cart, pickup_date, slot_id, student_id=None):
    """Save an order and reduce stock in ONE database transaction.

    Either everything is saved, or (if anything goes wrong) nothing is.
    Returns the new order id.
    """
    if not cart:
        raise OrderError("Your cart is empty.")

    # BEGIN IMMEDIATE locks the database for writing, so two students
    # cannot grab the last sandwich or the last slot place at the same moment.
    db.execute("BEGIN IMMEDIATE")
    try:
        lock_suffix = " FOR UPDATE" if isinstance(db, PostgresConnection) else ""
        slot = db.execute("SELECT * FROM pickup_slots WHERE id = ?" + lock_suffix, (slot_id,)).fetchone()
        if slot is None:
            raise OrderError("Please choose a valid pickup time.")
        if pickup_date not in [day["date"] for day in pickup_days()]:
            raise OrderError("Please choose today or tomorrow.")
        if slot_has_started(slot, pickup_date):
            raise OrderError("That break has already started. Please choose a later one.")
        if count_booked(db, slot_id, pickup_date) >= slot["capacity"]:
            raise OrderError("Sorry, that pickup time is full. Please choose another.")

        # Check every cart line against the database (price, stock, availability).
        checked_lines = []
        total = 0
        for product_id, quantity in cart.items():
            product = db.execute(
                "SELECT * FROM products WHERE id = ?" + lock_suffix, (int(product_id),)
            ).fetchone()
            if product is None:
                raise OrderError("An item in your cart no longer exists.")
            if quantity < 1 or quantity > MAX_QUANTITY_PER_ITEM:
                raise OrderError(f"Invalid quantity for {product['name']}.")
            if is_sold_out(product):
                raise OrderError(f"{product['name']} is sold out.")
            if quantity > product["stock"]:
                raise OrderError(f"Only {product['stock']} {product['name']} left.")
            checked_lines.append((product, quantity))
            total += product["price"] * quantity

        code = make_pickup_code(db)
        cursor = db.execute(
            "INSERT INTO orders (student_token, student_id, student_name, pickup_slot_id, pickup_date, "
            "pickup_code, status, total, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id",
            (student_token, student_id, student_name, slot_id, pickup_date, code, "Order placed",
             total, get_now().isoformat(timespec="seconds")),
        )
        order_id = cursor.fetchone()["id"]

        for product, quantity in checked_lines:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity) "
                "VALUES (?, ?, ?, ?, ?)",
                (order_id, product["id"], product["name"], product["price"], quantity),
            )
            # "AND stock >= ?" is a safety check: stock can never go below zero.
            result = db.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                (quantity, product["id"], quantity),
            )
            if result.rowcount != 1:
                raise OrderError(f"{product['name']} just sold out.")

        db.execute("COMMIT")
        return order_id
    except Exception:
        db.execute("ROLLBACK")  # undo everything from this order
        raise


def load_order_items(db, orders):
    """Return a dictionary {order_id: [items]} for a list of orders."""
    items_by_order = {}
    for order in orders:
        items_by_order[order["id"]] = db.execute(
            "SELECT * FROM order_items WHERE order_id = ?", (order["id"],)
        ).fetchall()
    return items_by_order


# ---------------------------------------------------------------------------
# 5. Security: CSRF protection and staff login
# ---------------------------------------------------------------------------

def get_csrf_token():
    """A secret random value put in every form, so other websites can't
    submit forms to KANTEEN on a user's behalf (CSRF attack)."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


@app.before_request
def check_csrf():
    if request.method == "POST":
        sent = request.form.get("csrf_token", "")
        expected = session.get("csrf_token", "")
        if not expected or not secrets.compare_digest(sent, expected):
            abort(400, description="This form expired. Please go back, refresh the page and try again.")


def staff_required(view):
    """Decorator: only logged-in staff may open this page."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("staff_id"):
            flash("Please log in as staff first.", "error")
            return redirect(url_for("staff_login"))
        return view(*args, **kwargs)
    return wrapper


@app.context_processor
def template_helpers():
    """Values every template can use."""
    cart = get_cart()
    return {
        "csrf_token": get_csrf_token,
        "cart_count": sum(cart.values()),
        "is_staff": bool(session.get("staff_id")),
        "is_student": bool(session.get("student_id")),
        "student_phone": session.get("student_phone", ""),
        "categories": CATEGORIES,
        "statuses": STATUSES,
        "final_statuses": FINAL_STATUSES,
    }


# ---------------------------------------------------------------------------
# 6. Student pages
# ---------------------------------------------------------------------------

@app.route("/guide")
def guide():
    """Show bilingual student and canteen-staff instructions."""
    return render_template("guide.html")


@app.route("/")
def index():
    db = get_db()
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "All")
    if category not in CATEGORIES:
        category = "All"

    all_products = db.execute(
        "SELECT * FROM products WHERE is_available = 1 ORDER BY category, name"
    ).fetchall()

    # Filter with a loop: keep a product only if it matches the category and search.
    products = []
    for product in all_products:
        if category != "All" and product["category"] != category:
            continue
        text = (product["name"] + " " + product["description"]).lower()
        if search and search.lower() not in text:
            continue
        products.append(product)

    return render_template(
        "index.html",
        products=products,
        search=search,
        category=category,
        next_slot=next_pickup_slot(db),
        is_sold_out=is_sold_out,
    )


@app.route("/cart")
def cart_page():
    lines, total, item_count = build_cart_lines(get_db(), get_cart())
    return render_template("cart.html", lines=lines, total=total, item_count=item_count,
                           max_qty=MAX_QUANTITY_PER_ITEM)


@app.route("/cart/add", methods=["POST"])
def cart_add():
    db = get_db()
    next_url = safe_next_url(request.form.get("next"), url_for("index"))
    product_id = parse_int(request.form.get("product_id"))
    quantity = parse_int(request.form.get("quantity", 1))

    if product_id is None or quantity is None or quantity < 1:
        flash("Please choose a valid item and quantity.", "error")
        return redirect(next_url)

    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        flash("That item does not exist.", "error")
        return redirect(next_url)
    if is_sold_out(product):
        flash(f"Sorry, {product['name']} is sold out.", "error")
        return redirect(next_url)

    cart = get_cart()
    key = str(product_id)
    new_quantity = cart.get(key, 0) + quantity
    limit = min(product["stock"], MAX_QUANTITY_PER_ITEM)
    if new_quantity > limit:
        new_quantity = limit
        flash(f"You can order at most {limit} × {product['name']}.", "error")
    else:
        flash(f"Added {product['name']} to your cart.", "success")
    cart[key] = new_quantity
    save_cart(cart)
    return redirect(next_url)


@app.route("/cart/update", methods=["POST"])
def cart_update():
    db = get_db()
    product_id = parse_int(request.form.get("product_id"))
    quantity = parse_int(request.form.get("quantity"))
    cart = get_cart()
    key = str(product_id)

    if key not in cart:
        flash("That item is not in your cart.", "error")
    elif quantity is None or quantity < 0:
        flash("Quantity must be 0 or more.", "error")
    elif quantity == 0:
        cart.pop(key)
        flash("Item removed.", "success")
    else:
        product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        limit = min(product["stock"], MAX_QUANTITY_PER_ITEM) if product else 0
        if quantity > limit:
            flash(f"Sorry, you can order at most {limit} × {product['name']}.", "error")
        else:
            cart[key] = quantity
            flash("Cart updated.", "success")
    save_cart(cart)
    return redirect(url_for("cart_page"))


@app.route("/cart/remove", methods=["POST"])
def cart_remove():
    cart = get_cart()
    cart.pop(str(parse_int(request.form.get("product_id"))), None)
    save_cart(cart)
    flash("Item removed.", "success")
    return redirect(url_for("cart_page"))


@app.route("/checkout", methods=["GET"])
def checkout():
    db = get_db()
    if not session.get("student_id"):
        flash("Create a student account or sign in before checkout.", "error")
        return redirect(url_for("student_login", next=url_for("checkout")))
    cart = get_cart()
    if not cart:
        flash("Your cart is empty. Add something from the menu first.", "error")
        return redirect(url_for("index"))

    # There is intentionally no POST order action until a real payment
    # provider and its server-side payment confirmation have been integrated.
    lines, total, item_count = build_cart_lines(db, cart)
    has_problem = any(line["problem"] for line in lines)
    return render_template("checkout.html", lines=lines, total=total, item_count=item_count,
                           days=slot_choices(db), has_problem=has_problem,
                           max_name=MAX_NAME_LENGTH)


def get_own_order(db, order_id, for_update=False):
    """Load an order only if it belongs to the signed-in account or legacy browser token."""
    lock_suffix = " FOR UPDATE" if for_update and isinstance(db, PostgresConnection) else ""
    if session.get("student_id"):
        order = db.execute(
            "SELECT orders.*, pickup_slots.start_time, pickup_slots.end_time, pickup_slots.label "
            "FROM orders JOIN pickup_slots ON pickup_slots.id = orders.pickup_slot_id "
            "WHERE orders.id = ? AND orders.student_id = ?" + lock_suffix,
            (order_id, session["student_id"]),
        ).fetchone()
    else:
        order = db.execute(
            "SELECT orders.*, pickup_slots.start_time, pickup_slots.end_time, pickup_slots.label "
            "FROM orders JOIN pickup_slots ON pickup_slots.id = orders.pickup_slot_id "
            "WHERE orders.id = ? AND orders.student_token = ? AND orders.student_id IS NULL" + lock_suffix,
            (order_id, session.get("student_token", "")),
        ).fetchone()
    if order is None:
        abort(404)
    return order


@app.route("/orders/<int:order_id>/confirmation")
def confirmation(order_id):
    db = get_db()
    order = get_own_order(db, order_id)
    items = load_order_items(db, [order])[order["id"]]
    return render_template("confirmation.html", order=order, items=items)


@app.route("/orders")
def my_orders():
    db = get_db()
    orders = []
    if session.get("student_id"):
        orders = db.execute(
            "SELECT orders.*, pickup_slots.start_time, pickup_slots.end_time "
            "FROM orders JOIN pickup_slots ON pickup_slots.id = orders.pickup_slot_id "
            "WHERE orders.student_id = ? ORDER BY orders.id DESC",
            (session["student_id"],),
        ).fetchall()
    else:
        token = session.get("student_token")
        if token:
            orders = db.execute(
                "SELECT orders.*, pickup_slots.start_time, pickup_slots.end_time "
                "FROM orders JOIN pickup_slots ON pickup_slots.id = orders.pickup_slot_id "
                "WHERE orders.student_token = ? AND orders.student_id IS NULL ORDER BY orders.id DESC",
                (token,),
            ).fetchall()
    notifications = []
    if session.get("student_id"):
        notifications = db.execute(
            "SELECT id, message, created_at, read_at FROM student_notifications "
            "WHERE student_id = ? ORDER BY id DESC LIMIT 20",
            (session["student_id"],),
        ).fetchall()
    return render_template("orders.html", orders=orders, items=load_order_items(db, orders),
                           notifications=notifications)


@app.route("/orders/<int:order_id>/cancel", methods=["POST"])
def student_cancel(order_id):
    """Students may cancel only while the kitchen has not started."""
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    try:
        # Read and validate the order under the same lock as the status update.
        order = get_own_order(db, order_id, for_update=True)
        if order["status"] != "Order placed":
            db.execute("ROLLBACK")
            flash("This order can no longer be cancelled. Please talk to canteen staff.", "error")
            return redirect(url_for("my_orders"))

        result = db.execute(
            "UPDATE orders SET status = 'Cancelled' WHERE id = ? AND status = 'Order placed'",
            (order_id,),
        )
        if result.rowcount != 1:
            raise OrderError("This order has already changed. Refresh your orders and try again.")

        restore_stock(db, order_id)
        if order["student_id"]:
            db.execute(
                "INSERT INTO student_notifications (student_id, order_id, message, created_at) "
                "VALUES (?, ?, ?, ?)",
                (order["student_id"], order_id,
                 f"Order {order['pickup_code']} was cancelled.",
                 get_now().isoformat(timespec="seconds")),
            )
        db.execute("COMMIT")
    except OrderError as error:
        db.execute("ROLLBACK")
        flash(str(error), "error")
        return redirect(url_for("my_orders"))
    except DB_ERRORS:
        db.execute("ROLLBACK")
        flash("Could not cancel the order. Please try again.", "error")
        return redirect(url_for("my_orders"))
    flash(f"Order {order['pickup_code']} was cancelled.", "success")
    return redirect(url_for("my_orders"))



# ---------------------------------------------------------------------------
# 6a. Student phone accounts (free in-app notifications)
# ---------------------------------------------------------------------------

def normalize_kz_phone(raw_phone):
    digits = re.sub(r"\D", "", raw_phone or "")
    if len(digits) == 10:
        digits = "7" + digits
    elif len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    if len(digits) != 11 or not digits.startswith("7"):
        return None
    return "+" + digits


@app.route("/student/register", methods=["GET", "POST"])
def student_register():
    if session.get("student_id"):
        return redirect(url_for("student_account"))
    if request.method == "POST":
        phone = normalize_kz_phone(request.form.get("phone", ""))
        username = request.form.get("username", "").strip()
        class_name = request.form.get("class_name", "").strip()
        password = request.form.get("password", "")

        if not phone:
            flash("Enter a valid Kazakhstan phone number, for example +7 777 123 45 67.", "error")
        elif not re.fullmatch(r"[\w.-]{3,20}", username, flags=re.UNICODE):
            flash("Username must be 3–20 characters: letters, numbers, dot, dash or underscore.", "error")
        elif not re.fullmatch(r"[\w -]{1,12}", class_name, flags=re.UNICODE):
            flash("Enter your class, for example 8A or 8Ә.", "error")
        elif len(password) < 10:
            flash("Password must be at least 10 characters.", "error")
        elif get_db().execute("SELECT id FROM student_accounts WHERE phone = ?", (phone,)).fetchone():
            flash("An account with this phone number already exists. Please sign in.", "error")
        elif get_db().execute("SELECT id FROM student_accounts WHERE LOWER(username) = LOWER(?)", (username,)).fetchone():
            flash("This username is already taken. Choose another one.", "error")
        else:
            now = get_now().isoformat(timespec="seconds")
            try:
                get_db().execute(
                    "INSERT INTO student_accounts (phone, password_hash, created_at, phone_verified_at, username, class_name) "
                    "VALUES (?, ?, ?, NULL, ?, ?)",
                    (phone, generate_password_hash(password), now, username, class_name),
                )
            except DB_INTEGRITY_ERRORS:
                flash("This phone number or username is already registered. Please sign in or choose another username.", "error")
                return redirect(url_for("student_register"))
            account = get_db().execute(
                "SELECT id, phone, username, class_name FROM student_accounts WHERE phone = ?", (phone,)
            ).fetchone()
            session.clear()
            session["student_id"] = account["id"]
            session["student_phone"] = account["phone"]
            session["student_username"] = account["username"]
            session["student_class"] = account["class_name"]
            session["csrf_token"] = secrets.token_urlsafe(32)
            flash("Account created. Welcome to KANTEEN!", "success")
            return redirect(url_for("student_account"))
    return render_template("student_register.html")


@app.route("/student/login", methods=["GET", "POST"])
def student_login():
    if session.get("student_id"):
        return redirect(url_for("student_account"))
    if request.method == "POST":
        phone = normalize_kz_phone(request.form.get("phone", ""))
        password = request.form.get("password", "")
        account = get_db().execute(
            "SELECT * FROM student_accounts WHERE phone = ?", (phone or "",)
        ).fetchone()
        if account and check_password_hash(account["password_hash"], password):
            session.clear()
            session["student_id"] = account["id"]
            session["student_phone"] = account["phone"]
            session["student_username"] = account["username"]
            session["student_class"] = account["class_name"]
            session["csrf_token"] = secrets.token_urlsafe(32)
            flash("You are signed in.", "success")
            return redirect(safe_next_url(request.form.get("next"), url_for("student_account")))
        flash("Phone number or password is incorrect.", "error")
    return render_template("student_login.html",
                           next_url=safe_next_url(request.args.get("next"), url_for("index")))


@app.route("/account")
def student_account():
    if not session.get("student_id"):
        return redirect(url_for("student_login", next=url_for("student_account")))
    db = get_db()
    account = db.execute(
        "SELECT id, phone, username, class_name, created_at FROM student_accounts WHERE id = ?",
        (session["student_id"],),
    ).fetchone()
    if account is None:
        session.clear()
        flash("Please sign in again.", "error")
        return redirect(url_for("student_login"))
    stats = {
        "orders": db.execute("SELECT COUNT(*) FROM orders WHERE student_id = ?", (account["id"],)).fetchone()[0],
        "active": db.execute(
            "SELECT COUNT(*) FROM orders WHERE student_id = ? AND status NOT IN ('Picked up', 'Cancelled')",
            (account["id"],),
        ).fetchone()[0],
        "unread": db.execute(
            "SELECT COUNT(*) FROM student_notifications WHERE student_id = ? AND read_at IS NULL",
            (account["id"],),
        ).fetchone()[0],
    }
    recent_orders = db.execute(
        "SELECT orders.*, pickup_slots.start_time, pickup_slots.end_time "
        "FROM orders JOIN pickup_slots ON pickup_slots.id = orders.pickup_slot_id "
        "WHERE orders.student_id = ? ORDER BY orders.id DESC LIMIT 3",
        (account["id"],),
    ).fetchall()
    return render_template("student_account.html", account=account, stats=stats, recent_orders=recent_orders)


@app.route("/student/logout", methods=["POST"])
def student_logout():
    session.pop("student_id", None)
    session.pop("student_phone", None)
    session.pop("student_username", None)
    session.pop("student_class", None)
    session["csrf_token"] = secrets.token_urlsafe(32)
    flash("You have signed out.", "success")
    return redirect(url_for("index"))


@app.route("/notifications/unread")
def unread_notifications():
    if not session.get("student_id"):
        return jsonify(notifications=[])
    rows = get_db().execute(
        "SELECT id, message, created_at FROM student_notifications "
        "WHERE student_id = ? AND read_at IS NULL ORDER BY id DESC LIMIT 20",
        (session["student_id"],),
    ).fetchall()
    return jsonify(notifications=[
        {"id": row["id"], "message": row["message"], "created_at": row["created_at"]}
        for row in rows
    ])


@app.route("/notifications/read", methods=["POST"])
def mark_notifications_read():
    if session.get("student_id"):
        get_db().execute(
            "UPDATE student_notifications SET read_at = ? "
            "WHERE student_id = ? AND read_at IS NULL",
            (get_now().isoformat(timespec="seconds"), session["student_id"]),
        )
        flash("Notifications marked as read.", "success")
    return redirect(url_for("my_orders"))


# ---------------------------------------------------------------------------
# 7. Staff pages
# ---------------------------------------------------------------------------

@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    if session.get("staff_id"):
        return redirect(url_for("staff_dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM staff_users WHERE username = ?", (username,)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["staff_id"] = user["id"]
            session["staff_name"] = user["username"]
            session["csrf_token"] = secrets.token_urlsafe(32)  # fresh token after login
            flash(f"Welcome, {user['username']}!", "success")
            return redirect(url_for("staff_dashboard"))
        flash("Wrong username or password.", "error")
    has_staff = get_db().execute("SELECT COUNT(*) FROM staff_users").fetchone()[0] > 0
    return render_template("login.html", has_staff=has_staff)


@app.route("/staff/logout", methods=["POST"])
def staff_logout():
    session.pop("staff_id", None)
    session.pop("staff_name", None)
    flash("You have logged out.", "success")
    return redirect(url_for("index"))


@app.route("/staff")
@staff_required
def staff_dashboard():
    db = get_db()
    tab = request.args.get("tab", "orders")
    day = request.args.get("date") or get_now().date().isoformat()
    status_filter = request.args.get("status", "Active")

    orders = db.execute(
        "SELECT orders.*, pickup_slots.start_time, pickup_slots.end_time "
        "FROM orders JOIN pickup_slots ON pickup_slots.id = orders.pickup_slot_id "
        "WHERE orders.pickup_date = ? ORDER BY pickup_slots.start_time, orders.id",
        (day,),
    ).fetchall()

    # Filter by status with a loop. "Active" = not picked up and not cancelled.
    shown = []
    for order in orders:
        if status_filter == "Active" and order["status"] in FINAL_STATUSES:
            continue
        if status_filter in STATUSES and order["status"] != status_filter:
            continue
        shown.append(order)

    # Count orders per status for the small summary boxes.
    counts = {}
    for status in STATUSES:
        counts[status] = 0
    for order in orders:
        counts[order["status"]] += 1

    products = db.execute("SELECT * FROM products ORDER BY is_available DESC, category, name").fetchall()
    daily_revenue = sum(order["total"] for order in orders if order["status"] == "Picked up")
    daily_stats = {
        "orders": len(orders),
        "revenue": daily_revenue,
        "picked_up": sum(1 for order in orders if order["status"] == "Picked up"),
    }
    return render_template(
        "admin.html", tab=tab, day=day, status_filter=status_filter,
        orders=shown, items=load_order_items(db, shown), counts=counts,
        products=products, is_sold_out=is_sold_out, days=pickup_days(),
        daily_stats=daily_stats,
    )


@app.route("/staff/orders/<int:order_id>/status", methods=["POST"])
@staff_required
def staff_update_status(order_id):
    db = get_db()
    new_status = request.form.get("status", "")
    back = safe_next_url(request.form.get("next"), url_for("staff_dashboard"))

    if new_status not in STATUSES:
        flash("Unknown status.", "error")
        return redirect(back)

    db.execute("BEGIN IMMEDIATE")
    try:
        lock_suffix = " FOR UPDATE" if isinstance(db, PostgresConnection) else ""
        order = db.execute("SELECT * FROM orders WHERE id = ?" + lock_suffix, (order_id,)).fetchone()
        if order is None:
            raise OrderError("Order not found.")
        if order["status"] in FINAL_STATUSES:
            raise OrderError(f"Order {order['pickup_code']} is already {order['status'].lower()}.")
        if new_status != order["status"]:
            db.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
            if new_status == "Cancelled":
                restore_stock(db, order_id)  # cancelled food goes back on the menu
            if order["student_id"]:
                db.execute(
                    "INSERT INTO student_notifications (student_id, order_id, message, created_at) "
                    "VALUES (?, ?, ?, ?)",
                    (order["student_id"], order_id,
                     f"Order {order['pickup_code']} status changed: {new_status}.",
                     get_now().isoformat(timespec="seconds")),
                )
        db.execute("COMMIT")
    except OrderError as error:
        db.execute("ROLLBACK")
        flash(str(error), "error")
        return redirect(back)
    except DB_ERRORS:
        db.execute("ROLLBACK")
        flash("Database error. Please try again.", "error")
        return redirect(back)

    flash(f"Order {order['pickup_code']} → {new_status}.", "success")
    return redirect(back)


def read_product_form(form):
    """Check the product form. Returns (data, error_message)."""
    name = form.get("name", "").strip()
    description = form.get("description", "").strip()
    category = form.get("category", "")
    price = parse_int(form.get("price"))
    stock = parse_int(form.get("stock"))
    if not name or len(name) > 40:
        return None, "Name is required (max 40 characters)."
    if category not in CATEGORIES:
        return None, "Please choose a category."
    if price is None or price < 0 or price > 100000:
        return None, "Price must be a whole number of tenge between 0 and 100 000."
    if stock is None or stock < 0 or stock > 1000:
        return None, "Stock must be a whole number between 0 and 1000."
    return {"name": name, "description": description[:120], "category": category,
            "price": price, "stock": stock}, None


@app.route("/staff/products/<int:product_id>/update", methods=["POST"])
@staff_required
def staff_update_product(product_id):
    db = get_db()
    price = parse_int(request.form.get("price"))
    stock = parse_int(request.form.get("stock"))
    available = 1 if request.form.get("is_available") == "1" else 0
    if price is None or price < 0 or price > 100000:
        flash("Price must be a whole number of tenge between 0 and 100 000.", "error")
    elif stock is None or stock < 0 or stock > 1000:
        flash("Stock must be a whole number between 0 and 1000.", "error")
    else:
        result = db.execute(
            "UPDATE products SET price = ?, stock = ?, is_available = ? WHERE id = ?",
            (price, stock, available, product_id),
        )
        if result.rowcount:
            flash("Product saved.", "success")
        else:
            flash("Product not found.", "error")
    return redirect(url_for("staff_dashboard", tab="products"))


@app.route("/staff/products/add", methods=["POST"])
@staff_required
def staff_add_product():
    data, error = read_product_form(request.form)
    if error:
        flash(error, "error")
    else:
        get_db().execute(
            "INSERT INTO products (name, description, price, category, stock, image) "
            "VALUES (?, ?, ?, ?, ?, 'placeholder.svg')",
            (data["name"], data["description"], data["price"], data["category"], data["stock"]),
        )
        flash(f"{data['name']} was added to the menu.", "success")
    return redirect(url_for("staff_dashboard", tab="products"))


# ---------------------------------------------------------------------------
# 8. Friendly error pages
# ---------------------------------------------------------------------------

@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", code=400, title="Something was wrong with that form",
                           message=getattr(error, "description", "")), 400


@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, title="Page not found",
                           message="We couldn't find that page or order."), 404


@app.errorhandler(500)
def server_error(error):
    return render_template("error.html", code=500, title="Something went wrong",
                           message="Please try again in a moment."), 500


if __name__ == "__main__":
    # debug=True shows helpful errors while developing. Never use it online.
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
