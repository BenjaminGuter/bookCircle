from dataclasses import asdict
from uuid import UUID

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from app.circle_routes import DatabaseSession, DevUser, _load_circle, _owner_circle
from app.circles.infrastructure.sql_circle_repository import SqlReadingCircleRepository
from app.discussion.domain.thread import DiscussionThread
from app.discussion.infrastructure.sql_threads import SqlThreads
from app.shared.book_position import to_position
from app.shared.errors import DomainError, NotFoundError

router = APIRouter(prefix="/circles/{circle_id}/threads", tags=["discussion"])


class ThreadInput(BaseModel):
    title: str
    page: int = Field(ge=1)


class PostInput(BaseModel):
    text: str


def _member_circle(session, circle_id, user_id, *, lock=False):
    circle = _load_circle(SqlReadingCircleRepository(session, lock=lock), circle_id)
    if user_id not in circle.memberships:
        raise HTTPException(403, "Nur Mitglieder können an Diskussionen teilnehmen")
    return circle


def _visible_thread(repository, circle_id, user_id, thread_id):
    row = repository.visible(circle_id, user_id, thread_id).one_or_none()
    if row is None:
        raise NotFoundError("Diskussion nicht gefunden")
    return row


def _thread_summary(thread_id, title, page, total_pages, author_id, author_name, is_closed=False):
    return {
        "id": thread_id, "title": title, "page": page, "total_pages": total_pages,
        "author_id": author_id, "author_name": author_name,
        "is_closed": is_closed,
    }


def _stored_thread_summary(row):
    return _thread_summary(row.id, row.title, row.page, row.total_pages, row.author_id, row.author_name, row.is_closed)


@router.get("")
def list_threads(circle_id: UUID, user_id: DevUser, session: DatabaseSession):
    _member_circle(session, circle_id, user_id)
    return [
        _stored_thread_summary(row)
        for row in SqlThreads(session).visible(circle_id, user_id)
    ]


@router.post("", status_code=201)
def create_thread(circle_id: UUID, data: ThreadInput, user_id: DevUser, session: DatabaseSession):
    circle = _member_circle(session, circle_id, user_id, lock=True)
    repository = SqlThreads(session)
    progress = repository.progress(user_id, circle.book_id)
    if progress is None or data.page > progress[0]:
        raise DomainError("Thread kann nur an einer bereits gelesenen Stelle eröffnet werden")
    reader_page, total_pages = progress
    thread = DiscussionThread.open(
        circle_id, circle.book_id, max(1, to_position(data.page, total_pages)),
        data.title, max(1, to_position(reader_page, total_pages)),
    )
    repository.add_thread(thread, data.page, total_pages, user_id)
    return _thread_summary(thread.id, thread.title, data.page, total_pages, user_id, repository.author_name(user_id))


@router.get("/{thread_id}")
def get_thread(circle_id: UUID, thread_id: UUID, user_id: DevUser, session: DatabaseSession):
    _member_circle(session, circle_id, user_id)
    repository = SqlThreads(session)
    row = _visible_thread(repository, circle_id, user_id, thread_id)
    return {**_stored_thread_summary(row), "posts": repository.posts(row.id)}


@router.post("/{thread_id}/posts", status_code=201)
def create_post(circle_id: UUID, thread_id: UUID, data: PostInput, user_id: DevUser, session: DatabaseSession):
    _member_circle(session, circle_id, user_id, lock=True)
    repository = SqlThreads(session)
    row = _visible_thread(repository, circle_id, user_id, thread_id)
    if row.is_closed:
        raise HTTPException(409, "Diese Diskussion ist geschlossen")
    thread = DiscussionThread(row.id, circle_id, row.book_id, max(1, to_position(row.page, row.total_pages)), row.title)
    post = thread.add_post(user_id, data.text, max(1, to_position(row.reader_page, row.reader_total)))
    repository.add_post(thread.id, post)
    return {**asdict(post), "author_name": repository.author_name(user_id)}


@router.put("/{thread_id}/closure", status_code=204)
def close_thread(circle_id: UUID, thread_id: UUID, user_id: DevUser, session: DatabaseSession):
    _member_circle(session, circle_id, user_id, lock=True)
    if not SqlThreads(session).close(circle_id, thread_id, user_id):
        raise NotFoundError("Eigene Diskussion nicht gefunden")
    return Response(status_code=204)


@router.delete("/{thread_id}", status_code=204)
def delete_thread(circle_id: UUID, thread_id: UUID, user_id: DevUser, session: DatabaseSession):
    _owner_circle(SqlReadingCircleRepository(session, lock=True), circle_id, user_id)
    if not SqlThreads(session).delete(circle_id, thread_id):
        raise NotFoundError("Diskussion nicht gefunden")
    return Response(status_code=204)
