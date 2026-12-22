from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.discussion.infrastructure.sql_reader_progress import SqlReaderProgress
from app.reading.application.update_progress import UpdateReadingProgress
from app.reading.domain.progress import BookFinished, ReadingProgressChanged
from app.reading.infrastructure.sql_edition_lookup import SqlEditionLookup
from app.reading.infrastructure.sql_progress_repository import SqlReadingProgressRepository
from app.shared.database import get_session
from app.shared.errors import DomainError, NotFoundError
from app.shared.events import DomainEvent

router = APIRouter(tags=["reading"])


class ProgressUpdate(BaseModel):
    page: int
    correction: bool = False


def require_reader(
    request: Request,
    x_user_id: UUID | None = Header(default=None),
    session: Session = Depends(get_session, scope="function"),
) -> UUID:
    if x_user_id is None:
        raise HTTPException(401, "Header X-User-Id fehlt")
    # Serialisiert Fortschrittsänderungen desselben Nutzers bis zum Commit.
    query = "SELECT id FROM identity.users WHERE id = :id"
    if request.method in {"POST", "PUT"}:
        query += " FOR UPDATE"
    user_id = session.execute(
        text(query),
        {"id": x_user_id},
    ).scalar_one_or_none()
    if user_id is None:
        raise HTTPException(401, "Unbekannter Dev-Nutzer")
    return user_id


@router.get("/editions/{edition_id}/progress")
def read_progress(
    edition_id: UUID,
    user_id: UUID = Depends(require_reader),
    session: Session = Depends(get_session, scope="function"),
):
    edition = SqlEditionLookup(session).find(edition_id)
    if edition is None:
        raise NotFoundError("Ausgabe nicht gefunden")

    progress = SqlReadingProgressRepository(session).get(user_id, edition.book_id)
    if progress is None:
        return {"page": 0, "total_pages": edition.page_count, "percentage": 0}
    if progress.edition_id != edition_id:
        raise DomainError("Wähle die Ausgabe, in der du dieses Buch begonnen hast")
    return {
        "page": progress.last_read_page,
        "total_pages": progress.total_pages,
        "percentage": progress.percentage(),
    }


@router.put("/editions/{edition_id}/progress")
def update_progress(
    edition_id: UUID,
    update: ProgressUpdate,
    user_id: UUID = Depends(require_reader),
    session: Session = Depends(get_session, scope="function"),
):
    projection = SqlReaderProgress(session)
    just_finished = False

    def handle_event(event: DomainEvent) -> None:
        nonlocal just_finished
        if isinstance(event, ReadingProgressChanged):
            projection.save(event.user_id, event.book_id, event.page, event.total_pages)
        elif isinstance(event, BookFinished):
            just_finished = True

    service = UpdateReadingProgress(
        SqlReadingProgressRepository(session), SqlEditionLookup(session), handle_event
    )
    progress = service.execute(user_id, edition_id, update.page, correction=update.correction)
    return {
        "page": progress.last_read_page,
        "total_pages": progress.total_pages,
        "percentage": progress.percentage(),
        "just_finished": just_finished,
    }
