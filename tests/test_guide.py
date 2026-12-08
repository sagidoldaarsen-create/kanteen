import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app as kanteen


def test_bilingual_guide_explains_student_staff_and_data_flow(tmp_path):
    database = str(tmp_path / "guide-test.db")
    kanteen.app.config.update(
        TESTING=True,
        SECRET_KEY="guide-test-secret",
        DATABASE=database,
        DATABASE_URL="",
        SESSION_COOKIE_SECURE=False,
    )
    kanteen._initialized_databases.discard(database)

    response = kanteen.app.test_client().get("/guide")

    assert response.status_code == 200
    assert "Для учеников".encode() in response.data
    assert "Оқушыларға арналған нұсқаулық".encode() in response.data
    assert "Для сотрудников столовой".encode() in response.data
    assert "Асхана қызметкерлеріне арналған нұсқаулық".encode() in response.data
    assert b"DATABASE_URL" in response.data
    assert b"Kaspi" in response.data


def test_student_login_page_has_visible_registration_link(tmp_path):
    database = str(tmp_path / "student-auth-test.db")
    kanteen.app.config.update(
        TESTING=True,
        SECRET_KEY="student-auth-test-secret",
        DATABASE=database,
        DATABASE_URL="",
        SESSION_COOKIE_SECURE=False,
    )
    kanteen._initialized_databases.discard(database)

    client = kanteen.app.test_client()
    response = client.get("/student/login")

    assert response.status_code == 200
    assert b"Create an account" in response.data
    assert b"/student/register" in response.data

    register_response = client.get("/student/register")
    assert register_response.status_code == 200
    assert b"Create account" in register_response.data
