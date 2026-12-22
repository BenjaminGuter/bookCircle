import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.main import app
from app.shared.database import get_session

JANA = {"X-User-Id": "11111111-1111-1111-1111-111111111111"}
BEN = {"X-User-Id": "22222222-2222-2222-2222-222222222222"}
BOOK = "b0000000-0000-0000-0000-000000000001"
HARDCOVER = "f1000000-0000-0000-0000-000000000002"
OTHER_BOOK_EDITION = "f1000000-0000-0000-0000-000000000003"


@pytest.fixture
def postgres_client(monkeypatch):
    database_url = os.environ.get("BOOKCIRCLE_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Benötigt eine PostgreSQL-Testdatenbank mit BookCircle-Seed-Daten")
    engine = create_engine(database_url)
    try:
        with engine.connect() as connection, connection.begin() as transaction:
            def test_session():
                with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                    yield session
                    session.commit()

            monkeypatch.setitem(app.dependency_overrides, get_session, test_session)
            with TestClient(app) as client:
                yield client, connection
            transaction.rollback()
    finally:
        engine.dispose()


def test_circle_lifecycle_and_progress_projection(postgres_client):
    api, db = postgres_client
    data = {"name": "  Test-Lesekreis  ", "book_id": BOOK}
    assert api.post("/circles", json=data).status_code == 401
    assert api.post("/circles", headers=JANA, json={**data, "book_id": str(uuid4())}).status_code == 404
    created = api.post("/circles", headers=JANA, json=data)
    assert created.status_code == 201
    circle = created.json()
    assert circle["name"] == "Test-Lesekreis"
    path = f"/circles/{circle['id']}"
    assert circle in api.get("/circles", headers=JANA).json()
    assert api.get(path, headers=BEN).status_code == 403
    assert api.get(f"/circles/{uuid4()}", headers=JANA).status_code == 404

    plan = {"start": "2020-01-01", "percent_per_week": 20}
    assert api.put(f"{path}/reading-plan", headers=JANA, json=plan).json() == plan
    assert api.post(f"{path}/memberships", headers=BEN, json={"edition_id": OTHER_BOOK_EDITION}).status_code == 422
    assert circle not in api.get("/circles", headers=BEN).json()
    join = {"edition_id": HARDCOVER}
    assert api.post(f"{path}/memberships", headers=BEN, json=join).status_code == 204
    assert api.post(f"{path}/memberships", headers=BEN, json=join).status_code == 422

    detail = api.get(path, headers=BEN).json()
    assert detail["member_progress"][BEN["X-User-Id"]] == 23
    assert detail["target_percent"] == 100
    assert BEN["X-User-Id"] in detail["members_behind"]
    row = db.execute(
        text("""SELECT p.last_read_page, p.total_pages, d.page, d.total_pages
                FROM reading.progress p JOIN discussion.reader_progress d USING (user_id, book_id)
                WHERE p.user_id = :user_id AND p.book_id = :book_id"""),
        {"user_id": BEN["X-User-Id"], "book_id": BOOK},
    ).one()
    assert tuple(row) == (74, 310, 74, 310)

    assert api.put(f"{path}/reading-plan", headers=BEN, json=plan).status_code == 403
    assert api.delete(f"{path}/memberships/me", headers=JANA).status_code == 422
    assert api.delete(f"{path}/memberships/me", headers=BEN).status_code == 204
    assert circle not in api.get("/circles", headers=BEN).json()
    assert api.get(path, headers=BEN).status_code == 403
