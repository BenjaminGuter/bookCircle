from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.discussion.domain.thread import DiscussionThread, Post


class SqlThreads:
    def __init__(self, session: Session) -> None:
        self._session = session

    def progress(self, user_id: UUID, book_id: UUID) -> tuple[int, int] | None:
        row = self._session.execute(
            text("""SELECT page, total_pages FROM discussion.reader_progress
                    WHERE user_id = :user_id AND book_id = :book_id"""),
            {"user_id": user_id, "book_id": book_id},
        ).one_or_none()
        return (row.page, row.total_pages) if row else None

    def visible(
        self, circle_id: UUID, user_id: UUID, thread_id: UUID | None = None
    ):
        # Kreuzprodukt vergleicht Seitenanteile ohne Rundung. bigint vermeidet int-Überläufe.
        query = """
            SELECT t.id, t.book_id, t.title, t.page, t.total_pages, t.author_id, t.is_closed,
                   author.display_name AS author_name,
                   p.page AS reader_page, p.total_pages AS reader_total
            FROM discussion.threads t
            JOIN discussion.reader_progress p ON p.book_id = t.book_id AND p.user_id = :user_id
            LEFT JOIN identity.users author ON author.id = t.author_id
            WHERE t.circle_id = :circle_id
              AND p.page::bigint * t.total_pages >= t.page::bigint * p.total_pages
        """
        params = {"circle_id": circle_id, "user_id": user_id}
        if thread_id is not None:
            query += " AND t.id = :thread_id"
            params["thread_id"] = thread_id
        return self._session.execute(text(query + " ORDER BY t.created_at, t.id"), params)

    def posts(self, thread_id: UUID) -> list[dict]:
        rows = self._session.execute(
            text("""SELECT p.id, p.author_id, p.text, p.created_at, author.display_name AS author_name
                    FROM discussion.posts p LEFT JOIN identity.users author ON author.id = p.author_id
                    WHERE p.thread_id = :id ORDER BY p.created_at, p.id"""),
            {"id": thread_id},
        )
        return [dict(row) for row in rows.mappings()]

    def author_name(self, user_id: UUID) -> str | None:
        return self._session.execute(
            text("SELECT display_name FROM identity.users WHERE id = :id"), {"id": user_id}
        ).scalar_one_or_none()

    def add_thread(self, thread: DiscussionThread, page: int, total_pages: int, author_id: UUID) -> None:
        self._session.execute(
            text("""INSERT INTO discussion.threads (id, circle_id, book_id, title, page, total_pages, author_id)
                    VALUES (:id, :circle, :book, :title, :page, :total, :author)"""),
            {"id": thread.id, "circle": thread.circle_id, "book": thread.book_id,
             "title": thread.title, "page": page, "total": total_pages, "author": author_id},
        )

    def add_post(self, thread_id: UUID, post: Post) -> None:
        self._session.execute(
            text("""INSERT INTO discussion.posts (id, thread_id, author_id, text, created_at)
                    VALUES (:id, :thread, :author, :text, :created)"""),
            {"id": post.id, "thread": thread_id, "author": post.author_id,
             "text": post.text, "created": post.created_at},
        )

    def close(self, circle_id: UUID, thread_id: UUID, author_id: UUID) -> bool:
        return self._session.execute(
            text("""UPDATE discussion.threads SET is_closed = true
                    WHERE id = :id AND circle_id = :circle AND author_id = :author
                    RETURNING id"""),
            {"id": thread_id, "circle": circle_id, "author": author_id},
        ).scalar_one_or_none() is not None

    def delete(self, circle_id: UUID, thread_id: UUID) -> bool:
        return self._session.execute(
            text("DELETE FROM discussion.threads WHERE id = :id AND circle_id = :circle RETURNING id"),
            {"id": thread_id, "circle": circle_id},
        ).scalar_one_or_none() is not None
