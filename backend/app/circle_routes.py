from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.circles.application.join_circle import JoinCircle
from app.circles.domain.circle import ReadingCircle, ReadingPlan
from app.circles.domain.service import CircleProgressService
from app.circles.infrastructure.sql_circle_repository import SqlReadingCircleRepository
from app.discussion.infrastructure.sql_reader_progress import SqlReaderProgress
from app.reading.domain.progress import ReadingProgressChanged
from app.reading.infrastructure.sql_edition_lookup import SqlEditionLookup
from app.reading.infrastructure.sql_progress_repository import SqlReadingProgressRepository
from app.shared.auth import require_reader
from app.shared.database import get_session
from app.shared.errors import NotFoundError

router = APIRouter(prefix="/circles", tags=["circles"])
DevUser = Annotated[UUID, Depends(require_reader)]
DatabaseSession = Annotated[Session, Depends(get_session, scope="function")]


class CircleCreate(BaseModel):
    name: str
    book_id: UUID


class CircleJoin(BaseModel):
    edition_id: UUID


class PlanInput(BaseModel):
    start: date
    percent_per_week: int


def _summary(circle: ReadingCircle) -> dict:
    return {
        "id": circle.id,
        "name": circle.name,
        "book_id": circle.book_id,
        "owner_id": circle.owner_id,
    }


def _load_circle(repository: SqlReadingCircleRepository, circle_id: UUID) -> ReadingCircle:
    circle = repository.get(circle_id)
    if circle is None:
        raise NotFoundError("Lesekreis nicht gefunden")
    return circle


@router.post("", status_code=201)
def create_circle(data: CircleCreate, user_id: DevUser, session: DatabaseSession):
    exists = session.execute(
        text("SELECT id FROM catalog.books WHERE id = :id"), {"id": data.book_id}
    ).scalar_one_or_none()
    if exists is None:
        raise NotFoundError("Buch nicht gefunden")
    circle = ReadingCircle.found(data.name.strip(), user_id, data.book_id)
    SqlReadingCircleRepository(session).add(circle)
    return _summary(circle)


@router.get("")
def list_circles(user_id: DevUser, session: DatabaseSession):
    return [_summary(circle) for circle in SqlReadingCircleRepository(session).list_by_member(user_id)]


@router.get("/{circle_id}")
def get_circle(circle_id: UUID, user_id: DevUser, session: DatabaseSession):
    repository = SqlReadingCircleRepository(session)
    circle = _load_circle(repository, circle_id)
    if user_id not in circle.memberships:
        raise HTTPException(403, "Nur Mitglieder können den Lesekreis einsehen")

    snapshots = repository.progress_snapshots(circle)
    members = session.execute(
        text("SELECT id, display_name FROM identity.users WHERE id = ANY(:ids)"),
        {"ids": list(circle.memberships)},
    )
    service = CircleProgressService()
    today = date.today()
    return {
        **_summary(circle),
        "reading_plan": circle.reading_plan,
        "target_percent": circle.reading_plan.target_percent(today) if circle.reading_plan else None,
        "member_progress": service.group_progress(circle, snapshots),
        "member_names": {member.id: member.display_name for member in members},
        "members_behind": service.members_behind(circle, snapshots, today),
    }


@router.post("/{circle_id}/memberships", status_code=204)
def join_circle(circle_id: UUID, data: CircleJoin, user_id: DevUser, session: DatabaseSession):
    use_case = JoinCircle(
        SqlReadingCircleRepository(session, lock=True),
        SqlEditionLookup(session),
        SqlReadingProgressRepository(session),
    )
    projection = SqlReaderProgress(session)
    for event in use_case.execute(circle_id, user_id, data.edition_id):
        if isinstance(event, ReadingProgressChanged):
            projection.save(event.user_id, event.book_id, event.page, event.total_pages)
    return Response(status_code=204)


@router.delete("/{circle_id}/memberships/me", status_code=204)
def leave_circle(circle_id: UUID, user_id: DevUser, session: DatabaseSession):
    repository = SqlReadingCircleRepository(session, lock=True)
    circle = _load_circle(repository, circle_id)
    circle.leave(user_id)
    repository.save(circle)
    return Response(status_code=204)


@router.put("/{circle_id}/reading-plan")
def set_reading_plan(circle_id: UUID, data: PlanInput, user_id: DevUser, session: DatabaseSession):
    repository = SqlReadingCircleRepository(session, lock=True)
    circle = _load_circle(repository, circle_id)
    if user_id != circle.owner_id or user_id not in circle.memberships:
        raise HTTPException(403, "Nur der Gründer darf den Leseplan setzen")
    plan = ReadingPlan(data.start, data.percent_per_week)
    circle.set_reading_plan(plan, user_id)
    repository.save(circle)
    return plan
