from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.circles.domain.circle import Membership, ReadingCircle, ReadingPlan
from app.circles.domain.service import ProgressSnapshot


class SqlReadingCircleRepository:
    """Implementiert das ReadingCircleRepository-Protocol aus der Domain (Fortschritt liegt im Context Reading, nicht mehr hier)."""

    def __init__(self, session: Session, *, lock: bool = False) -> None:
        self._s = session
        self._lock = lock

    def add(self, circle: ReadingCircle) -> None:
        self._s.execute(
            text("""INSERT INTO circles.reading_circles
                        (id, name, owner_id, book_id, plan_start, plan_percent_per_week, is_open)
                    VALUES (:id, :name, :owner, :book, :ps, :pp, :open)"""),
            {"id": circle.id, "name": circle.name, "owner": circle.owner_id,
             "book": circle.book_id, "open": circle.is_open, **self._plan(circle)},
        )
        self._sync_memberships(circle)

    def save(self, circle: ReadingCircle) -> None:
        self._s.execute(
            text("""UPDATE circles.reading_circles
                    SET name = :name, plan_start = :ps, plan_percent_per_week = :pp, is_open = :open
                    WHERE id = :id"""),
            {"id": circle.id, "name": circle.name, "open": circle.is_open, **self._plan(circle)},
        )
        self._sync_memberships(circle)

    def get(self, circle_id: UUID) -> ReadingCircle | None:
        query = """SELECT id, name, owner_id, book_id, plan_start, plan_percent_per_week, is_open
                   FROM circles.reading_circles WHERE id = :id"""
        if self._lock:
            query += " FOR UPDATE"
        row = self._s.execute(
            text(query),
            {"id": circle_id},
        ).one_or_none()
        if row is None:
            return None
        members = self._s.execute(
            text("SELECT user_id FROM circles.memberships WHERE circle_id = :id ORDER BY joined_at, user_id"),
            {"id": circle_id},
        ).all()
        plan = ReadingPlan(row.plan_start, row.plan_percent_per_week) if row.plan_start else None
        return ReadingCircle(
            id=row.id, name=row.name, owner_id=row.owner_id, book_id=row.book_id, reading_plan=plan,
            memberships={m.user_id: Membership(m.user_id) for m in members},
            is_open=row.is_open,
        )

    def discover(self, query: str):
        return self._s.execute(
            text("""SELECT c.id, c.name, b.title AS book_title
                    FROM circles.reading_circles c JOIN catalog.books b ON b.id = c.book_id
                    WHERE c.is_open AND (strpos(lower(c.name), lower(:query)) > 0
                        OR strpos(lower(b.title), lower(:query)) > 0)
                    ORDER BY lower(b.title), lower(c.name), c.id LIMIT 50"""),
            {"query": query},
        ).mappings()

    def list_by_member(self, user_id: UUID) -> list[ReadingCircle]:
        ids = self._s.execute(
            text("SELECT circle_id FROM circles.memberships WHERE user_id = :u ORDER BY joined_at, circle_id"),
            {"u": user_id},
        ).scalars().all()
        return [c for i in ids if (c := self.get(i)) is not None]

    def progress_snapshots(self, circle: ReadingCircle) -> list[ProgressSnapshot]:
        rows = self._s.execute(
            text("""SELECT p.user_id, p.last_read_page, p.total_pages
                    FROM reading.progress p
                    JOIN circles.memberships m ON m.user_id = p.user_id
                    WHERE m.circle_id = :circle_id AND p.book_id = :book_id"""),
            {"circle_id": circle.id, "book_id": circle.book_id},
        )
        return [ProgressSnapshot(row.user_id, row.last_read_page, row.total_pages) for row in rows]

    @staticmethod
    def _plan(circle: ReadingCircle) -> dict:
        p = circle.reading_plan
        return {"ps": p.start if p else None, "pp": p.percent_per_week if p else None}

    def _sync_memberships(self, circle: ReadingCircle) -> None:
        # entfernte Mitglieder löschen, vorhandene upserten
        self._s.execute(
            text("""DELETE FROM circles.memberships
                    WHERE circle_id = :c AND user_id <> ALL(CAST(:keep AS uuid[]))"""),
            {"c": circle.id, "keep": list(circle.memberships)},
        )
        for m in circle.memberships.values():
            self._s.execute(
                text("""INSERT INTO circles.memberships (circle_id, user_id)
                        VALUES (:c, :u) ON CONFLICT DO NOTHING"""),
                {"c": circle.id, "u": m.user_id},
            )
