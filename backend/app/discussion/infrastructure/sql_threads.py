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
            SELECT t.id, t.book_id, t.title, t.page, t.total_pages,
                   p.page AS reader_page, p.total_pages AS reader_total
            FROM discussion.threads t
            JOIN discussion.reader_progress p ON p.book_id = t.book_id AND p.user_id = :user_id
            WHERE t.circle_id = :circle_id
              AND p.page::bigint * t.total_pages >= t.page::bigint * p.total_pages
        """
        params = {"circle_id": circle_id, "user_id": user_id}
        if thread_id is not None:
            query += " AND t.id = :thread_id"
            params["thread_id"] = thread_id
        return self._session.execute(text(query + " ORDER BY t.created_at, t.id"), params)

    def posts(self, thread_id: UUID) -> list[Post]:
        rows = self._session.execute(
            text("""SELECT id, author_id, text, created_at FROM discussion.posts
                    WHERE thread_id = :id ORDER BY created_at, id"""),
            {"id": thread_id},
        )
        return [Post(row.id, row.author_id, row.text, row.created_at) for row in rows]

    def add_thread(self, thread: DiscussionThread, page: int, total_pages: int) -> None:
        self._session.execute(
            text("""INSERT INTO discussion.threads (id, circle_id, book_id, title, page, total_pages)
                    VALUES (:id, :circle, :book, :title, :page, :total)"""),
            {"id": thread.id, "circle": thread.circle_id, "book": thread.book_id,
             "title": thread.title, "page": page, "total": total_pages},
        )

    def add_post(self, thread_id: UUID, post: Post) -> None:
        self._session.execute(
            text("""INSERT INTO discussion.posts (id, thread_id, author_id, text, created_at)
                    VALUES (:id, :thread, :author, :text, :created)"""),
            {"id": post.id, "thread": thread_id, "author": post.author_id,
             "text": post.text, "created": post.created_at},
        )
