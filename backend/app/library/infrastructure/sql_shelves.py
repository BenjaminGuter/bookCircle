from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.library.domain.shelf import ReadingStatus, Shelf
from app.shared.errors import NotFoundError


class SqlShelves:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list(self, owner_id: UUID):
        return self._session.execute(
            text("SELECT id, name FROM library.shelves WHERE owner_id = :owner ORDER BY lower(name), id"),
            {"owner": owner_id},
        ).mappings()

    def add(self, shelf: Shelf) -> bool:
        return self._session.execute(
            text("""INSERT INTO library.shelves (id, owner_id, name) VALUES (:id, :owner, :name)
                    ON CONFLICT (owner_id, name) DO NOTHING RETURNING id"""),
            {"id": shelf.id, "owner": shelf.owner_id, "name": shelf.name},
        ).scalar_one_or_none() is not None

    def get(self, shelf_id: UUID, owner_id: UUID, *, lock: bool = False) -> Shelf:
        row = self._session.execute(
            text("SELECT id, owner_id, name FROM library.shelves WHERE id = :id AND owner_id = :owner"
                 + (" FOR UPDATE" if lock else "")),
            {"id": shelf_id, "owner": owner_id},
        ).one_or_none()
        if row is None:
            raise NotFoundError("Regal nicht gefunden")
        return Shelf(row.id, row.owner_id, row.name)

    def entries(self, shelf_id: UUID):
        return self._session.execute(
            text("""SELECT book_id, status, added_at FROM library.shelf_entries
                    WHERE shelf_id = :id ORDER BY added_at, book_id"""),
            {"id": shelf_id},
        ).mappings()

    def put_book(self, shelf_id: UUID, book_id: UUID, status: ReadingStatus) -> None:
        self._session.execute(
            text("""INSERT INTO library.shelf_entries (shelf_id, book_id, status)
                    VALUES (:shelf, :book, :status)
                    ON CONFLICT (shelf_id, book_id) DO UPDATE SET status = EXCLUDED.status"""),
            {"shelf": shelf_id, "book": book_id, "status": status.value},
        )

    def remove_book(self, shelf_id: UUID, book_id: UUID) -> None:
        self._session.execute(
            text("DELETE FROM library.shelf_entries WHERE shelf_id = :shelf AND book_id = :book"),
            {"shelf": shelf_id, "book": book_id},
        )

    def mark_finished(self, user_id: UUID, book_id: UUID) -> None:
        self._session.execute(
            text("""UPDATE library.shelf_entries AS entry SET status = 'read'
                    FROM library.shelves AS shelf
                    WHERE shelf.id = entry.shelf_id AND shelf.owner_id = :user_id
                      AND entry.book_id = :book_id"""),
            {"user_id": user_id, "book_id": book_id},
        )
