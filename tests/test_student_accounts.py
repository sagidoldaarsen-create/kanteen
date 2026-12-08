import re
import sys
from pathlib import Path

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
        SESSION_COOKIE_SECURE=False,
    )
    kanteen._initialized_databases.discard(database)
    return database


def test_student_registration_requires_email_verification(monkeypatch, tmp_path):
    database = configure_test_app(tmp_path)
    sent = []
    monkeypatch.setattr(
        kanteen,
        "send_email",
        lambda to_address, subject, body: sent.append((to_address, subject, body)),
    )
    client = kanteen.app.test_client()

    page = client.get("/student/register")
    token = csrf_from(page)
    response = client.post(
        "/student/register",
        data={"csrf_token": token, "email": "student@example.com", "password": "safe-password-123"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert sent and sent[0][0] == "student@example.com"
    code = re.search(r"code is (\d{6})", sent[0][2]).group(1)

    verify_token = csrf_from(response)
    verified = client.post(
        "/student/verify",
        data={"csrf_token": verify_token, "code": code},
        follow_redirects=True,
    )
    assert verified.status_code == 200
    assert b"Welcome to KANTEEN" in verified.data

    with kanteen.app.app_context():
        conn = kanteen.connect_db(database)
        account = conn.execute(
            "SELECT email, password_hash, email_verified_at FROM student_accounts"
        ).fetchone()
        assert account["email"] == "student@example.com"
        assert account["password_hash"] != "safe-password-123"
        assert account["email_verified_at"]
        conn.close()


def test_checkout_does_not_create_unpaid_order(monkeypatch, tmp_path):
    database = configure_test_app(tmp_path)
    monkeypatch.setattr(
        kanteen,
        "send_email",
        lambda to_address, subject, body: None,
    )
    client = kanteen.app.test_client()
    page = client.get("/student/register")
    token = csrf_from(page)
    client.post(
        "/student/register",
        data={"csrf_token": token, "email": "buyer@example.com", "password": "safe-password-123"},
    )
    verify_page = client.get("/student/verify")
    verify_token = csrf_from(verify_page)
    # The code is intentionally captured by a replacement sender in this test.
    # Registration's actual mail is mocked below in the dedicated verification test;
    # this test focuses on the checkout guard using an explicitly created session.
    with client.session_transaction() as session:
        session["student_id"] = 1
        session["student_email"] = "buyer@example.com"
        session["csrf_token"] = "test-csrf"
        session["cart"] = {"1": 1}
    response = client.post("/checkout", data={"csrf_token": "test-csrf"})
    assert response.status_code == 405  # checkout is read-only until payment confirmation exists
    with kanteen.app.app_context():
        conn = kanteen.connect_db(database)
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0
        conn.close()
