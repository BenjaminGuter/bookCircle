from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.shared.database import get_session


def test_progress_update_projects_position_and_reports_completion(monkeypatch):
    user_id, edition_id, book_id = uuid4(), uuid4(), uuid4()
    session = Mock()
    session.execute.side_effect = [
        Mock(**{"scalar_one_or_none.return_value": user_id}),
        Mock(**{"one_or_none.return_value": SimpleNamespace(
            id=edition_id, book_id=book_id, page_count=300
        )}),
        Mock(**{"one_or_none.return_value": None}),
        None,
        None,
    ]
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)

    response = TestClient(app).put(
        f"/editions/{edition_id}/progress",
        headers={"X-User-Id": str(user_id)},
        json={"page": 300},
    )

    assert response.status_code == 200
    assert response.json() == {
        "page": 300, "total_pages": 300, "percentage": 100, "just_finished": True
    }
    save_progress, save_projection = session.execute.call_args_list[-2:]
    assert "INSERT INTO reading.progress" in str(save_progress.args[0])
    assert "INSERT INTO discussion.reader_progress" in str(save_projection.args[0])
    assert save_projection.args[1] == {
        "user_id": user_id, "book_id": book_id, "page": 300, "total_pages": 300
    }


def test_progress_update_requires_dev_user(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: Mock())
    response = TestClient(app).put(f"/editions/{uuid4()}/progress", json={"page": 1})
    assert response.status_code == 401
