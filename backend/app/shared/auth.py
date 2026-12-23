import hashlib
import os
from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Header, HTTPException, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.shared.database import get_session


SESSION_COOKIE = "bookcircle_session"
SESSION_DEPENDENCY = Depends(get_session, scope="function")


def dev_auth_enabled() -> bool:
    return os.getenv("BOOKCIRCLE_DEV_AUTH") == "1"


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def resolve_user_id(session: Session, token: str | None, dev_id: UUID | None) -> UUID:
    if token is not None:
        user = session.execute(
            text("""SELECT user_id FROM identity.sessions
                    WHERE token_digest = :digest AND expires_at > now()"""),
            {"digest": token_digest(token)},
        ).scalar_one_or_none()
        if user is not None:
            return user
    elif dev_id is not None and dev_auth_enabled():
        return dev_id
    raise HTTPException(401, "Bitte anmelden")


def require_reader(
    request: Request,
    session: Annotated[Session, SESSION_DEPENDENCY],
    x_user_id: Annotated[UUID | None, Header()] = None,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> UUID:
    check_session_request(request, token)
    user_id = resolve_user_id(session, token, x_user_id)
    query = "SELECT id FROM identity.users WHERE id = :id"
    if request.method in {"POST", "PUT"}:
        query += " FOR UPDATE"
    found = session.execute(text(query), {"id": user_id}).scalar_one_or_none()
    if found is None:
        raise HTTPException(401, "Bitte anmelden")
    return found


def check_session_request(request: Request, token: str | None) -> None:
    if token and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        if request.headers.get("X-BookCircle-Request") != "1":
            raise HTTPException(403, "Anfrage konnte nicht bestätigt werden")


def require_admin(
    request: Request,
    session: Annotated[Session, SESSION_DEPENDENCY],
    x_user_id: Annotated[UUID | None, Header()] = None,
    token: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> UUID:
    check_session_request(request, token)
    user_id = resolve_user_id(session, token, x_user_id)
    role = session.execute(
        text("SELECT role FROM identity.users WHERE id = :id"), {"id": user_id}
    ).scalar_one_or_none()
    if role != "admin":
        raise HTTPException(403, "Nur für Admins")
    return user_id
