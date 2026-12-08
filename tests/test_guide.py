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
    assert b"For students" in response.data
    assert b"For canteen staff" in response.data
    assert b"DATABASE_URL" in response.data
    assert b"Kaspi" in response.data
    assert b"SMS" in response.data
