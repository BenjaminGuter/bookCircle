from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session


class SqlReaderProgress:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, user_id: UUID, book_id: UUID, page: int, total_pages: int) -> None:
        self._session.execute(
            text("""
                INSERT INTO discussion.reader_progress (user_id, book_id, page, total_pages)
                VALUES (:user_id, :book_id, :page, :total_pages)
                ON CONFLICT (user_id, book_id) DO UPDATE SET
                    page = EXCLUDED.page,
                    total_pages = EXCLUDED.total_pages
            """),
            {"user_id": user_id, "book_id": book_id, "page": page, "total_pages": total_pages},
        )
