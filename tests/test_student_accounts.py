import re
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as kanteen


def csrf_from(response):
    match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
    assert match, "CSRF token should be present in the form"
    return match.group(1).decode()


def configure_test_app(tmp_path):
    database = str(tmp_path / "kanteen-test.db")
    kanteen.app.config.update(
        TESTING=True,
        SECRET_KEY="test-secret-key",
        DATABASE=database,
        DATABASE_URL="",
        SESSION_COOKIE_SECURE=False,
    )
    kanteen._initialized_databases.discard(database)
    return database


def register_student(client, phone="8 777 123 45 67"):
    page = client.get("/student/register")
    response = client.post(
        "/student/register",
        data={
            "csrf_token": csrf_from(page),
            "phone": phone,
            "password": "safe-password-123",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    return response


def test_phone_registration_creates_account_without_paid_sms(tmp_path):
    database = configure_test_app(tmp_path)
    client = kanteen.app.test_client()
    response = register_student(client)

    assert b"Account created" in response.data
    with client.session_transaction() as session:
        assert session["student_phone"] == "+77771234567"
        student_id = session["student_id"]

    with kanteen.app.app_context():
        conn = kanteen.connect_db(database)
        account = conn.execute(
            "SELECT phone, password_hash, phone_verified_at FROM student_accounts WHERE id = ?",
            (student_id,),
        ).fetchone()
        assert account["phone"] == "+77771234567"
        assert account["password_hash"] != "safe-password-123"
        assert account["phone_verified_at"] is None
        conn.close()


def test_phone_login_accepts_normalized_number(tmp_path):
    database = configure_test_app(tmp_path)
    client = kanteen.app.test_client()
    register_student(client, "+7 (777) 123-45-67")

    logout_token = csrf_from(client.get("/"))
    client.post("/student/logout", data={"csrf_token": logout_token})
    page = client.get("/student/login")
    response = client.post(
        "/student/login",
        data={
            "csrf_token": csrf_from(page),
            "phone": "87771234567",
            "password": "safe-password-123",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    with client.session_transaction() as session:
        assert session["student_phone"] == "+77771234567"


def test_checkout_does_not_create_unpaid_order(tmp_path):
    database = configure_test_app(tmp_path)
    client = kanteen.app.test_client()
    register_student(client)
    with client.session_transaction() as session:
        session["cart"] = {"1": 1}
        token = session["csrf_token"]

    response = client.post("/checkout", data={"csrf_token": token})
    assert response.status_code == 405
    with kanteen.app.app_context():
        conn = kanteen.connect_db(database)
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
        conn.close()


def test_staff_status_change_creates_student_notification(tmp_path):
    database = configure_test_app(tmp_path)
    client = kanteen.app.test_client()
    register_student(client)
    with client.session_transaction() as session:
        student_id = session["student_id"]
        session["staff_id"] = 1
        session["csrf_token"] = "test-csrf"

    with kanteen.app.app_context():
        conn = kanteen.connect_db(database)
        conn.execute(
            "INSERT INTO orders (student_token, student_id, student_name, pickup_slot_id, "
            "pickup_date, pickup_code, status, total, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("test-token", student_id, "Student", 1, "2026-12-09", "ABCD",
             "Order placed", 700, datetime.now(timezone.utc).isoformat()),
        )
        conn.close()

    response = client.post(
        "/staff/orders/1/status",
        data={"csrf_token": "test-csrf", "status": "Preparing"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    notices = client.get("/notifications/unread").get_json()["notifications"]
    assert len(notices) == 1
    assert "ABCD" in notices[0]["message"]
    assert "Preparing" in notices[0]["message"]

def test_checkout_displays_signed_in_phone_number(tmp_path):
    configure_test_app(tmp_path)
    client = kanteen.app.test_client()
    register_student(client, "+7 777 123 45 67")
    with client.session_transaction() as session:
        session["cart"] = {"1": 1}

    response = client.get("/checkout")
    assert response.status_code == 200
    assert b"+77771234567" in response.data
    assert b"payment provider" in response.data

def test_database_initialization_is_idempotent(tmp_path):
    database = configure_test_app(tmp_path)
    client = kanteen.app.test_client()
    client.get("/")
    with kanteen.app.app_context():
        conn = kanteen.connect_db(database)
        before_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        before_slots = conn.execute("SELECT COUNT(*) FROM pickup_slots").fetchone()[0]
        kanteen._initialized_databases.discard(database)
        kanteen.initialize_database(conn, database)
        after_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        after_slots = conn.execute("SELECT COUNT(*) FROM pickup_slots").fetchone()[0]
        conn.close()

    assert before_products == 4
    assert before_slots == len(kanteen.PICKUP_SLOTS)
    assert after_products == before_products
    assert after_slots == before_slots


def test_postgres_initialization_uses_advisory_lock_and_releases_it(monkeypatch):
    statements = []

    class Cursor:
        rowcount = 0

        def fetchone(self):
            return None

        def fetchall(self):
            return []

    class RawConnection:
        def execute(self, sql, params=()):
            statements.append((sql, params))
            return Cursor()

        def close(self):
            pass

    database = "postgresql://test-db/initialization-lock-test"
    kanteen._initialized_databases.discard(database)
    monkeypatch.setattr(kanteen, "init_db", lambda conn: statements.append(("INIT", ())))
    conn = kanteen.PostgresConnection(RawConnection())

    kanteen.initialize_database(conn, database)

    assert statements[0] == ("SELECT pg_advisory_lock(%s)", (724116203,))
    assert statements[1] == ("INIT", ())
    assert statements[2] == ("SELECT pg_advisory_unlock(%s)", (724116203,))
    assert database in kanteen._initialized_databases


def test_postgres_initialization_releases_lock_after_error(monkeypatch):
    statements = []

    class Cursor:
        rowcount = 0

        def fetchone(self):
            return None

        def fetchall(self):
            return []

    class RawConnection:
        def execute(self, sql, params=()):
            statements.append((sql, params))
            return Cursor()

    database = "postgresql://test-db/initialization-lock-error"
    kanteen._initialized_databases.discard(database)

    def fail_initialization(conn):
        raise RuntimeError("schema setup failed")

    monkeypatch.setattr(kanteen, "init_db", fail_initialization)
    conn = kanteen.PostgresConnection(RawConnection())

    try:
        kanteen.initialize_database(conn, database)
    except RuntimeError as error:
        assert str(error) == "schema setup failed"
    else:
        raise AssertionError("Initialization failure should be raised")

    assert statements[-1] == ("SELECT pg_advisory_unlock(%s)", (724116203,))
    assert database not in kanteen._initialized_databases
