import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.identity.setup_dev_accounts import ACCOUNTS, configure_accounts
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


def test_discussion_visibility_and_creation(postgres_client):
    api, db = postgres_client
    circle = "/circles/d0000000-0000-0000-0000-000000000001"
    threads = f"{circle}/threads"
    hidden = f"{threads}/e0000000-0000-0000-0000-000000000002"
    assert api.get(threads).status_code == 401
    visible = api.get(threads, headers=BEN)
    assert visible.status_code == 200
    [first] = visible.json()
    assert first["title"] == "Der Fluch der Baskervilles"
    detail = api.get(f"{threads}/{first['id']}", headers=BEN)
    assert len(detail.json()["posts"]) == 2
    assert api.get(hidden, headers=BEN).status_code == 404
    assert api.post(f"{hidden}/posts", headers=BEN, json={"text": "Test"}).status_code == 404
    assert api.post(threads, headers=BEN, json={"title": "Zu früh", "page": 61}).status_code == 422

    created = api.post(threads, headers=BEN, json={"title": "  Bei Seite 60  ", "page": 60})
    assert created.status_code == 201
    assert created.json()["title"] == "Bei Seite 60"
    thread = f"{threads}/{created.json()['id']}"
    assert api.post(f"{thread}/posts", headers=JANA, json={"text": "  "}).status_code == 422
    reply = api.post(f"{thread}/posts", headers=JANA, json={"text": "  Ein Beitrag  "})
    assert reply.status_code == 201
    assert reply.json()["text"] == "Ein Beitrag"
    assert api.get(thread, headers=BEN).json()["posts"] == [reply.json()]

    # Beide Anteile liegen in derselben Promille-Stufe. Der frühere bleibt gesperrt.
    db.execute(
        text("""UPDATE discussion.reader_progress SET page = 99, total_pages = 2000
                WHERE user_id = :user_id AND book_id = :book_id"""),
        {"user_id": BEN["X-User-Id"], "book_id": BOOK},
    )
    db.execute(
        text("UPDATE discussion.threads SET page = 100, total_pages = 2001 WHERE id = :id"),
        {"id": created.json()["id"]},
    )
    assert api.get(threads, headers=BEN).json() == []
    assert api.get(thread, headers=BEN).status_code == 404
    assert api.post(f"{thread}/posts", headers=BEN, json={"text": "Zu früh"}).status_code == 404

    assert api.delete(f"{circle}/memberships/me", headers=BEN).status_code == 204
    assert api.get(threads, headers=BEN).status_code == 403
    assert api.get(thread, headers=BEN).status_code == 403
    assert api.post(threads, headers=BEN, json={"title": "Kein Mitglied", "page": 1}).status_code == 403
    assert api.post(f"{thread}/posts", headers=BEN, json={"text": "Kein Mitglied"}).status_code == 403


def test_registration_session_role_and_logout(postgres_client, monkeypatch):
    api, db = postgres_client
    api.base_url = "https://testserver"
    monkeypatch.delenv("BOOKCIRCLE_DEV_AUTH", raising=False)
    password = "Local test password 42"
    email = f"auth-{uuid4()}@example.test"
    account = {"email": email.upper(), "display_name": "Testleser", "password": password, "role": "admin"}
    credentials = {"email": email, "password": password}
    action = {"X-BookCircle-Request": "1"}

    assert api.get("/circles", headers=JANA).status_code == 401
    registered = api.post("/auth/register", json=account)
    assert registered.status_code == 201
    user = registered.json()
    assert user["email"] == email
    assert user["role"] == "reader"
    assert "password_hash" not in user
    assert api.post("/auth/register", json=account).status_code == 409
    assert api.post("/auth/login", json={**credentials, "password": "falsch"}).status_code == 401

    login = api.post("/auth/login", json=credentials)
    assert login.status_code == 200
    cookie = login.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Secure" in cookie
    assert api.get("/auth/me").json() == {"user": user, "dev_auth": False}
    assert api.get("/circles").json() == []
    circle = {"name": "Kreis mit Login", "book_id": BOOK}
    assert api.post("/circles", json=circle).status_code == 403
    assert api.post("/circles", headers=action, json=circle).status_code == 201
    upload = api.put(f"/editions/{HARDCOVER}/cover", headers={**action, **JANA},
                     files={"file": ("cover.png", b"test")})
    assert upload.status_code == 403

    digest, stored = db.execute(
        text("""SELECT s.token_digest, u.password_hash
                FROM identity.sessions s JOIN identity.users u ON u.id = s.user_id
                WHERE u.email = :email"""),
        {"email": email},
    ).one()
    token = api.cookies.get("bookcircle_session")
    assert len(digest) == 64 and digest != token
    assert stored.startswith("pbkdf2-sha256$") and password not in stored
    assert api.post("/auth/logout", headers=action).status_code == 204
    assert api.get("/auth/me").json()["user"] is None
    api.cookies.set("bookcircle_session", token)
    assert api.get("/circles").status_code == 401


def test_seed_accounts_can_log_in_as_admins(postgres_client, monkeypatch):
    api, db = postgres_client
    api.base_url = "https://testserver"
    monkeypatch.delenv("BOOKCIRCLE_DEV_AUTH", raising=False)
    passwords = {user_id: f"Test password for {email}" for user_id, email in ACCOUNTS.items()}

    for user_id, email in ACCOUNTS.items():
        response = api.post("/auth/login", json={"email": email, "password": "adminTest123!"})
        assert response.status_code == 200
        assert response.json()["id"] == str(user_id)
        assert response.json()["role"] == "admin"
        assert api.post("/auth/logout", headers={"X-BookCircle-Request": "1"}).status_code == 204

    with Session(bind=db, join_transaction_mode="create_savepoint") as session:
        configure_accounts(session, passwords)
        session.commit()

    for user_id, email in ACCOUNTS.items():
        response = api.post("/auth/login", json={"email": email, "password": passwords[user_id]})
        assert response.status_code == 200
        assert response.json()["id"] == str(user_id)
        assert response.json()["role"] == "admin"
        assert api.post("/auth/logout", headers={"X-BookCircle-Request": "1"}).status_code == 204
