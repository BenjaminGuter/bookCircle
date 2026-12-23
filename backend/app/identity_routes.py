import re
import secrets
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.identity.passwords import hash_password, verify_password
from app.shared.auth import (
    SESSION_COOKIE,
    SESSION_DEPENDENCY,
    check_session_request,
    dev_auth_enabled,
    resolve_user_id,
    token_digest,
)

router = APIRouter(prefix="/auth", tags=["identity"])
DatabaseSession = Annotated[Session, SESSION_DEPENDENCY]
SessionToken = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]
SESSION_SECONDS = 12 * 60 * 60
DUMMY_HASH = hash_password(secrets.token_urlsafe(32))


class Credentials(BaseModel):
    email: str = Field(max_length=254)
    password: SecretStr


class Registration(Credentials):
    display_name: str = Field(max_length=100)


@router.post("/register", status_code=201)
def register(data: Registration, session: DatabaseSession):
    email = data.email.strip().lower()
    display_name = data.display_name.strip()
    password = data.password.get_secret_value()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise HTTPException(422, "Bitte eine gültige E-Mail-Adresse eingeben")
    if not display_name or not 12 <= len(password) <= 128:
        raise HTTPException(422, "Name und ein Passwort mit 12 bis 128 Zeichen sind erforderlich")
    user = session.execute(
        text("""INSERT INTO identity.users (id, email, display_name, password_hash)
                VALUES (:id, :email, :name, :password)
                ON CONFLICT (lower(email)) DO NOTHING
                RETURNING id, email, display_name, role"""),
        {"id": uuid4(), "email": email, "name": display_name, "password": hash_password(password)},
    ).mappings().one_or_none()
    if user is None:
        raise HTTPException(409, "Diese E-Mail-Adresse ist bereits registriert")
    return dict(user)


@router.post("/login")
def login(data: Credentials, request: Request, response: Response, session: DatabaseSession,
          previous_token: SessionToken = None):
    password = data.password.get_secret_value()
    if not 1 <= len(password) <= 128:
        raise HTTPException(401, "E-Mail-Adresse oder Passwort ist falsch")
    user = session.execute(
        text("""SELECT id, email, display_name, role, password_hash FROM identity.users
                WHERE lower(email) = :email"""),
        {"email": data.email.strip().lower()},
    ).mappings().one_or_none()
    usable_hash = user and user["password_hash"].startswith("pbkdf2-sha256$")
    valid = verify_password(password, user["password_hash"] if usable_hash else DUMMY_HASH)
    if not usable_hash or not valid:
        raise HTTPException(401, "E-Mail-Adresse oder Passwort ist falsch")

    token = secrets.token_urlsafe(32)
    session.execute(
        text("""DELETE FROM identity.sessions WHERE expires_at <= now()
                OR (token_digest = :previous AND user_id = :user_id)"""),
        {"previous": token_digest(previous_token) if previous_token else None, "user_id": user["id"]},
    )
    session.execute(
        text("""INSERT INTO identity.sessions (token_digest, user_id, expires_at)
                VALUES (:digest, :user_id, now() + :seconds * interval '1 second')"""),
        {"digest": token_digest(token), "user_id": user["id"], "seconds": SESSION_SECONDS},
    )
    secure = request.url.scheme == "https" or request.url.hostname not in {"127.0.0.1", "localhost", "::1"}
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
                        samesite="strict", secure=secure)
    return {key: user[key] for key in ("id", "email", "display_name", "role")}


@router.get("/me")
def current_user(session: DatabaseSession, token: SessionToken = None):
    user = None
    if token:
        try:
            user_id = resolve_user_id(session, token, None)
        except HTTPException as error:
            if error.status_code != 401:
                raise
        else:
            row = session.execute(
                text("SELECT id, email, display_name, role FROM identity.users WHERE id = :id"),
                {"id": user_id},
            ).mappings().one()
            user = dict(row)
    return {"user": user, "dev_auth": dev_auth_enabled()}


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, session: DatabaseSession, token: SessionToken = None):
    check_session_request(request, token)
    if token:
        session.execute(
            text("DELETE FROM identity.sessions WHERE token_digest = :digest"),
            {"digest": token_digest(token)},
        )
    response.delete_cookie(SESSION_COOKIE)
