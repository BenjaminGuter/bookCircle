import logging
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.shared.database import get_session
from app.shared.request_timing import logger
from tests.fakes import InMemoryBookRepository


def test_timing_logs_success_and_authentication_error(caplog, monkeypatch):
    client = TestClient(app)
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: None)
    monkeypatch.setattr("app.catalog.api.router.SqlBookRepository", lambda _: InMemoryBookRepository())
    edition_id = uuid4()

    with caplog.at_level(logging.INFO, logger=logger.name):
        assert client.get("/books").status_code == 200
        response = client.put(f"/editions/{edition_id}/progress", json={"page": 1})
        assert response.status_code == 401

    assert caplog.messages[0].startswith("GET /books status=200 duration_ms=")
    assert caplog.messages[1].startswith("PUT /editions/{edition_id}/progress status=401 duration_ms=")
    assert str(edition_id) not in caplog.text


def test_timing_skips_health_and_omits_unknown_paths(caplog):
    client = TestClient(app)
    with caplog.at_level(logging.INFO, logger=logger.name):
        assert client.get("/health").status_code == 200
        assert client.get("/unknown?token=example").status_code == 404

    assert len(caplog.messages) == 1
    assert caplog.messages[0].startswith("GET <unmatched> status=404 duration_ms=")
