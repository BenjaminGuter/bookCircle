from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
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
    save_progress, save_projection, mark_shelves = session.execute.call_args_list[-3:]
    assert "INSERT INTO reading.progress" in str(save_progress.args[0])
    assert "INSERT INTO discussion.reader_progress" in str(save_projection.args[0])
    assert save_projection.args[1] == {
        "user_id": user_id, "book_id": book_id, "page": 300, "total_pages": 300
    }
    assert "UPDATE library.shelf_entries" in str(mark_shelves.args[0])


def test_progress_update_requires_dev_user(monkeypatch):
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: Mock())
    response = TestClient(app).put(f"/editions/{uuid4()}/progress", json={"page": 1})
    assert response.status_code == 401


@pytest.mark.parametrize("saved_page", [None, 90])
def test_reading_progress_loads_new_or_saved_position(monkeypatch, saved_page):
    user_id, edition_id, book_id = uuid4(), uuid4(), uuid4()
    session = Mock()
    edition = SimpleNamespace(id=edition_id, book_id=book_id, page_count=300)
    saved = None if saved_page is None else SimpleNamespace(
        user_id=user_id, book_id=book_id, edition_id=edition_id,
        last_read_page=saved_page, total_pages=330,
    )
    session.execute.side_effect = [
        Mock(**{"scalar_one_or_none.return_value": user_id}),
        Mock(**{"one_or_none.return_value": edition}),
        Mock(**{"one_or_none.return_value": saved}),
    ]
    monkeypatch.setitem(app.dependency_overrides, get_session, lambda: session)

    response = TestClient(app).get(
        f"/editions/{edition_id}/progress", headers={"X-User-Id": str(user_id)}
    )

    assert response.status_code == 200
    expected = {"page": 0, "total_pages": 300, "percentage": 0} if saved is None else {
        "page": 90, "total_pages": 330, "percentage": 27
    }
    assert response.json() == expected
