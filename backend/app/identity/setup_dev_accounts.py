"""Passwörter und Admin-Rolle der vorhandenen lokalen Seed-Konten einrichten."""

from getpass import getpass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.identity.passwords import hash_password
from app.shared.database import SessionLocal

ACCOUNTS = {
    UUID("11111111-1111-1111-1111-111111111111"): "jana@example.com",
    UUID("22222222-2222-2222-2222-222222222222"): "benjamin@example.com",
    UUID("33333333-3333-3333-3333-333333333333"): "maximilian@example.com",
}


def configure_accounts(session: Session, passwords: dict[UUID, str]) -> None:
    if passwords.keys() != ACCOUNTS.keys() or any(
        not 12 <= len(password) <= 128 for password in passwords.values()
    ):
        raise ValueError("Für alle drei Konten ist ein Passwort mit 12 bis 128 Zeichen erforderlich.")
    for user_id, email in ACCOUNTS.items():
        result = session.execute(
            text("""UPDATE identity.users SET role = 'admin', password_hash = :password_hash
                    WHERE id = :id AND lower(email) = :email RETURNING id"""),
            {"id": user_id, "email": email, "password_hash": hash_password(passwords[user_id])},
        ).scalar_one_or_none()
        if result is None:
            raise ValueError(f"Seed-Konto {email} fehlt oder hat eine andere E-Mail-Adresse.")
        session.execute(text("DELETE FROM identity.sessions WHERE user_id = :id"), {"id": user_id})


def main() -> None:
    passwords = {}
    for user_id, email in ACCOUNTS.items():
        password = getpass(f"Neues Passwort für {email}: ")
        if not 12 <= len(password) <= 128:
            raise SystemExit("Passwörter müssen 12 bis 128 Zeichen lang sein.")
        if password != getpass("Passwort wiederholen: "):
            raise SystemExit("Die Passwörter stimmen nicht überein.")
        passwords[user_id] = password

    try:
        with SessionLocal.begin() as session:
            configure_accounts(session, passwords)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print("Alle drei Admin-Konten sind für den Login eingerichtet.")


if __name__ == "__main__":
    main()
