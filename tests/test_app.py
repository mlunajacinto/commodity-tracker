import os
import tempfile
import pytest


@pytest.fixture
def client():
    # Use a temp DB so the test never touches the production database
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.environ["DB_PATH"] = db_path

    # Import app AFTER setting DB_PATH so db.init_db() seeds the temp db
    import importlib
    import app as app_module
    importlib.reload(app_module)  # re-run module-level init with new DB_PATH

    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as client:
        yield client

    os.close(db_fd)
    os.unlink(db_path)
    # Remove env var so it doesn't bleed into other tests
    os.environ.pop("DB_PATH", None)


def test_dashboard_returns_200(client):
    resp = client.get("/")
    assert resp.status_code == 200


def test_dashboard_contains_title(client):
    resp = client.get("/")
    assert b"Commodity Procurement Tracker" in resp.data


def test_dashboard_has_all_three_metals(client):
    resp = client.get("/")
    body = resp.data.decode().lower()
    assert "steel" in body
    assert "aluminum" in body
    assert "copper" in body


def test_dashboard_has_recommendation_badge(client):
    resp = client.get("/")
    assert b"badge-" in resp.data
