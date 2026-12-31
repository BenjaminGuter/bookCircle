import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.circles.infrastructure.sql_circle_repository import SqlReadingCircleRepository
from app.identity.setup_dev_accounts import ACCOUNTS, configure_accounts
from app.main import app
from app.shared.database import get_session
from app.shared.migrate import migrate

JANA = {"X-User-Id": "11111111-1111-1111-1111-111111111111"}
BEN = {"X-User-Id": "22222222-2222-2222-2222-222222222222"}
BOOK = "b0000000-0000-0000-0000-000000000001"
HARDCOVER = "f1000000-0000-0000-0000-000000000002"
OTHER_BOOK_EDITION = "f1000000-0000-0000-0000-000000000003"


@pytest.fixture
def postgres_engine():
    database_url = os.environ.get("BOOKCIRCLE_TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("Benötigt eine PostgreSQL-Testdatenbank mit BookCircle-Seed-Daten")
    engine = create_engine(database_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def postgres_client(monkeypatch, postgres_engine):
    with postgres_engine.connect() as connection, connection.begin() as transaction:
        def test_session():
            with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                yield session
                session.commit()

        monkeypatch.setitem(app.dependency_overrides, get_session, test_session)
        with TestClient(app) as client:
            yield client, connection
        transaction.rollback()


def test_migration_runs_once_and_preserves_existing_accounts(postgres_client, tmp_path):
    _, db = postgres_client
    users_before = db.execute(text("SELECT count(*) FROM identity.users")).scalar_one()
    migration = tmp_path / "9999_test_probe.sql"
    migration.write_text("CREATE TEMP TABLE migration_test_probe (id int);", encoding="utf-8")
    assert migrate(db, tmp_path) == [migration.name]
    assert migrate(db, tmp_path) == []
    assert db.execute(text("SELECT count(*) FROM migration_test_probe")).scalar_one() == 0
    assert db.execute(text("SELECT count(*) FROM identity.users")).scalar_one() == users_before


def test_concurrent_circle_joins_keep_both_memberships(monkeypatch, postgres_engine):
    circle_id = uuid4()
    user_ids = [uuid4(), uuid4()]
    with postgres_engine.begin() as db:
        db.execute(
            text("""INSERT INTO identity.users (id, email, display_name, password_hash)
                    VALUES (:id, :email, 'Paralleltest', 'dummy-hash')"""),
            [{"id": user_id, "email": f"{user_id}@example.test"} for user_id in user_ids],
        )
        db.execute(
            text("""INSERT INTO circles.reading_circles (id, name, owner_id, book_id)
                    VALUES (:id, 'Paralleltest', :owner, :book)"""),
            {"id": circle_id, "owner": JANA["X-User-Id"], "book": BOOK},
        )

    def test_session():
        with Session(postgres_engine) as session:
            yield session
            session.commit()

    rendezvous = Barrier(2, timeout=10)
    original_get = SqlReadingCircleRepository.get

    def synchronized_get(repository, requested_id):
        if requested_id == circle_id:
            rendezvous.wait()
        return original_get(repository, requested_id)

    def join(user_id):
        with TestClient(app) as client:
            return client.post(
                f"/circles/{circle_id}/memberships",
                headers={"X-User-Id": str(user_id)}, json={"edition_id": HARDCOVER},
            ).status_code

    monkeypatch.setitem(app.dependency_overrides, get_session, test_session)
    monkeypatch.setattr(SqlReadingCircleRepository, "get", synchronized_get)
    try:
        with ThreadPoolExecutor(max_workers=2) as workers:
            assert list(workers.map(join, user_ids)) == [204, 204]
        with postgres_engine.connect() as db:
            members = db.execute(
                text("SELECT user_id FROM circles.memberships WHERE circle_id = :id"), {"id": circle_id}
            ).scalars()
            assert set(members) == set(user_ids)
    finally:
        with postgres_engine.begin() as db:
            db.execute(text("DELETE FROM circles.reading_circles WHERE id = :id"), {"id": circle_id})
            db.execute(text("DELETE FROM reading.progress WHERE user_id = ANY(:ids)"), {"ids": user_ids})
            db.execute(text("DELETE FROM identity.users WHERE id = ANY(:ids)"), {"ids": user_ids})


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
    assert detail["member_names"] == {JANA["X-User-Id"]: "Jana", BEN["X-User-Id"]: "Ben"}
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


def test_circle_discovery_join_and_moderation(postgres_client):
    api, db = postgres_client
    created = api.post("/circles", headers=JANA, json={
        "name": "Moderationsprobe", "book_id": BOOK, "edition_id": HARDCOVER,
    })
    assert created.status_code == 201
    circle_id = created.json()["id"]
    circle = f"/circles/{circle_id}"
    for query in ("moderationsprobe", "baskerville"):
        matches = api.get("/circles/discover", headers=BEN, params={"q": query}).json()
        assert circle_id in {match["id"] for match in matches}
    visibility = f"{circle}/visibility"
    assert api.put(visibility, headers=BEN, json={"is_open": False}).status_code == 403
    assert api.put(visibility, headers=JANA, json={"is_open": False}).json() == {"is_open": False}
    assert api.get("/circles/discover", headers=BEN, params={"q": "Moderationsprobe"}).json() == []
    options = api.get(f"{circle}/join-options", headers=BEN).json()
    edition_ids = {edition["id"] for edition in options["editions"]}
    assert len(edition_ids) == 2
    assert HARDCOVER in edition_ids
    assert OTHER_BOOK_EDITION not in edition_ids
    assert api.post(f"{circle}/memberships", headers=BEN, json={"edition_id": OTHER_BOOK_EDITION}).status_code == 422
    assert api.post(f"{circle}/memberships", headers=BEN, json={"edition_id": HARDCOVER}).status_code == 204
    assert api.get(f"{circle}/join-options", headers=BEN).json()["already_member"] is True

    created_thread = api.post(f"{circle}/threads", headers=BEN, json={"title": "Besprechung", "page": 40})
    assert created_thread.status_code == 201
    thread_id = created_thread.json()["id"]
    thread = f"{circle}/threads/{thread_id}"
    assert api.post(f"{thread}/posts", headers=BEN, json={"text": "Mein Beitrag"}).status_code == 201
    assert api.put(f"{thread}/closure", headers=JANA).status_code == 404
    assert api.put(f"{thread}/closure", headers=BEN).status_code == 204
    detail = api.get(thread, headers=BEN).json()
    assert detail["is_closed"] is True
    assert len(detail["posts"]) == 1
    assert api.post(f"{thread}/posts", headers=BEN, json={"text": "Zu spät"}).status_code == 409
    assert api.delete(thread, headers=BEN).status_code == 403
    assert api.delete(thread, headers=JANA).status_code == 204
    assert api.get(thread, headers=BEN).status_code == 404
    assert db.execute(text("SELECT count(*) FROM discussion.posts WHERE thread_id = :id"), {"id": thread_id}).scalar_one() == 0

    assert api.delete(f"{circle}/memberships/{JANA['X-User-Id']}", headers=BEN).status_code == 403
    assert api.delete(f"{circle}/memberships/{BEN['X-User-Id']}", headers=JANA).status_code == 204
    assert api.get(circle, headers=BEN).status_code == 403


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
    assert first["author_name"] is None
    detail = api.get(f"{threads}/{first['id']}", headers=BEN)
    assert len(detail.json()["posts"]) == 2
    assert {post["author_name"] for post in detail.json()["posts"]} == {"Jana", "Ben"}
    assert api.get(hidden, headers=BEN).status_code == 404
    assert api.post(f"{hidden}/posts", headers=BEN, json={"text": "Test"}).status_code == 404
    assert api.post(threads, headers=BEN, json={"title": "Zu früh", "page": 61}).status_code == 422

    created = api.post(threads, headers=BEN, json={"title": "  Bei Seite 60  ", "page": 60})
    assert created.status_code == 201
    assert created.json()["title"] == "Bei Seite 60"
    assert created.json()["author_name"] == "Ben"
    thread = f"{threads}/{created.json()['id']}"
    assert api.post(f"{thread}/posts", headers=JANA, json={"text": "  "}).status_code == 422
    reply = api.post(f"{thread}/posts", headers=JANA, json={"text": "  Ein Beitrag  "})
    assert reply.status_code == 201
    assert reply.json()["text"] == "Ein Beitrag"
    assert reply.json()["author_name"] == "Jana"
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


@pytest.mark.parametrize("email", ["reader.example.test", "reader@example", "read er@example.test"])
def test_registration_rejects_malformed_email(postgres_client, email):
    api, _ = postgres_client
    response = api.post("/auth/register", json={
        "email": email, "display_name": "Testleser", "password": "Local test password 42",
    })
    assert response.status_code == 422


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


def test_catalog_and_private_shelves(postgres_client):
    api, db = postgres_client
    title = "Prüfbuch Katalog"
    edition = {"page_count": 120, "format": "paperback", "isbn": "9780000000000"}
    data = {"title": title, "authors": ["Prüfautorin"], "edition": edition}
    db.execute(text("UPDATE identity.users SET role = 'reader' WHERE id = :id"), {"id": BEN["X-User-Id"]})
    assert api.post("/books", headers=BEN, json=data).status_code == 403
    created = api.post("/books", headers=JANA, json=data)
    assert created.status_code == 201
    book_id, edition_id = created.json()["id"], created.json()["edition_id"]
    assert api.post("/books", headers=JANA, json=data).status_code == 409
    assert api.put(f"/books/{book_id}", headers=JANA, json={**data, "title": title + " neu"}).status_code == 200
    assert api.post(f"/books/{book_id}/editions", headers=JANA,
                    json={"page_count": 180, "format": "hardcover"}).status_code == 201
    assert api.put(f"/books/{book_id}/editions/{edition_id}", headers=JANA,
                   json={**edition, "publisher": "Prüfverlag"}).status_code == 200
    [book] = api.get("/books", params={"q": "PRÜFAUTORIN", "format": "hardcover"}).json()
    assert book["title"] == title + " neu"
    assert book["editions"][0]["publisher"] == "Prüfverlag"
    assert api.get("/books", params={"q": "Prüfautorin", "format": "ebook"}).json() == []

    created = api.post("/shelves", headers=BEN, json={"name": "  Testregal  "})
    assert created.status_code == 201
    shelf = created.json()
    assert shelf["name"] == "Testregal"
    assert api.post("/shelves", headers=BEN, json={"name": "Testregal"}).status_code == 409
    assert shelf in api.get("/shelves", headers=BEN).json()
    path = f"/shelves/{shelf['id']}"
    entry = f"{path}/books/{book_id}"
    assert api.get(path, headers=JANA).status_code == 404
    assert api.put(entry, headers=JANA, json={"status": "reading"}).status_code == 404
    assert api.put(entry, headers=BEN, json={}).status_code == 204
    assert api.put(entry, headers=BEN, json={"status": "reading"}).status_code == 204
    [book_entry] = api.get(path, headers=BEN).json()["entries"]
    assert book_entry["status"] == "reading"
    finished = api.put(f"/editions/{edition_id}/progress", headers=BEN, json={"page": 120})
    assert finished.json()["just_finished"] is True
    assert api.get(path, headers=BEN).json()["entries"][0]["status"] == "read"
    assert api.delete(entry, headers=JANA).status_code == 404
    assert api.delete(entry, headers=BEN).status_code == 204
    assert api.get(path, headers=BEN).json()["entries"] == []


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
