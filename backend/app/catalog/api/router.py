from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog.application.covers import ManageEditionCover
from app.catalog.domain.book import Book
from app.catalog.domain.cover import MAX_COVER_BYTES
from app.catalog.domain.edition import Edition, EditionFormat
from app.catalog.infrastructure.local_cover_storage import LocalCoverStorage
from app.catalog.infrastructure.sql_book_repository import SqlBookRepository
from app.shared.auth import require_admin
from app.shared.database import get_session
from app.shared.errors import DomainError, NotFoundError

# Fachliche Fehler (NotFoundError -> 404, DomainError -> 422) werden zentral
# in app/shared/error_handlers.py in HTTP-Antworten übersetzt.
router = APIRouter(tags=["catalog"])


def get_cover_service(request: Request, session: Session = Depends(get_session)) -> ManageEditionCover:
    return ManageEditionCover(SqlBookRepository(session, lock=request.method != "GET"), LocalCoverStorage())


def _edition_response(edition: dict) -> dict:
    return {
        "id": edition["id"],
        "format": edition["format"],
        "page_count": edition["page_count"],
        "isbn": edition["isbn"],
        "publisher": edition["publisher"],
        "published_year": edition["published_year"],
        "cover_url": f"/editions/{edition['id']}/cover" if edition["has_cover"] else None,
    }


@router.get("/books")
def list_books(
    session: Session = Depends(get_session),
    q: Annotated[str, Query(max_length=200)] = "",
    format: EditionFormat | None = None,
):
    """Werke mit ihren Ausgaben. cover_url ist null, wenn die Ausgabe kein Cover hat."""
    repository = SqlBookRepository(session)
    rows = repository.list_overview(q.strip(), format) if q.strip() or format else repository.list_overview()
    return [
        {
            "id": b["id"], "title": b["title"], "authors": b["authors"],
            "editions": list(map(_edition_response, b["editions"])),
        }
        for b in rows
    ]


Admin = Annotated[UUID, Depends(require_admin)]
DatabaseSession = Annotated[Session, Depends(get_session, scope="function")]


class EditionInput(BaseModel):
    page_count: int = Field(ge=1, le=2_147_483_647)
    format: EditionFormat
    isbn: str | None = None
    publisher: str | None = Field(default=None, max_length=200)
    published_year: int | None = None


class BookInput(BaseModel):
    title: str = Field(max_length=200)
    authors: list[str] = Field(min_length=1, max_length=30)


class BookCreate(BookInput):
    edition: EditionInput


def _authors(repository: SqlBookRepository, authors: list[str]) -> list[UUID]:
    names = list(dict.fromkeys(name.strip() for name in authors))
    if any(not name or len(name) > 200 for name in names):
        raise DomainError("Autorennamen müssen 1 bis 200 Zeichen lang sein")
    return repository.author_ids(names)


def _book(repository: SqlBookRepository, book_id: UUID) -> Book:
    book = repository.get(book_id)
    if book is None:
        raise NotFoundError("Buch nicht gefunden")
    return book


def _persist(operation, book: Book) -> None:
    try:
        operation(book)
    except IntegrityError as error:
        if getattr(error.orig.diag, "constraint_name", None) == "editions_isbn_key":
            raise HTTPException(409, "ISBN ist schon vergeben") from error
        raise


@router.post("/books", status_code=201)
def create_book(data: BookCreate, _: Admin, session: DatabaseSession):
    repository = SqlBookRepository(session)
    edition = Edition(uuid4(), **data.edition.model_dump())
    book = Book(uuid4(), data.title.strip(), _authors(repository, data.authors), [edition])
    _persist(repository.add, book)
    return {"id": book.id, "edition_id": edition.id}


@router.put("/books/{book_id}")
def update_book(book_id: UUID, data: BookInput, _: Admin, session: DatabaseSession):
    repository = SqlBookRepository(session, lock=True)
    old = _book(repository, book_id)
    book = Book(old.id, data.title.strip(), _authors(repository, data.authors), old.editions)
    repository.save(book)
    return {"id": book.id}


@router.post("/books/{book_id}/editions", status_code=201)
def create_edition(book_id: UUID, data: EditionInput, _: Admin, session: DatabaseSession):
    repository = SqlBookRepository(session, lock=True)
    book = _book(repository, book_id)
    edition = Edition(uuid4(), **data.model_dump())
    book.add_edition(edition)
    _persist(repository.save, book)
    return {"id": edition.id}


@router.put("/books/{book_id}/editions/{edition_id}")
def update_edition(book_id: UUID, edition_id: UUID, data: EditionInput, _: Admin, session: DatabaseSession):
    repository = SqlBookRepository(session, lock=True)
    book = _book(repository, book_id)
    old = book.get_edition(edition_id)
    if old is None:
        raise NotFoundError("Ausgabe nicht gefunden")
    edition = Edition(edition_id, **data.model_dump(), cover=old.cover)
    book.editions.remove(old)
    book.add_edition(edition)
    _persist(repository.save, book)
    return {"id": edition.id}


@router.get("/editions/{edition_id}/cover")
def get_cover(edition_id: UUID, service: ManageEditionCover = Depends(get_cover_service)):
    data, content_type = service.get_cover(edition_id)
    # no-cache: Browser fragen nach, damit ein geändertes Cover sofort sichtbar ist
    return Response(content=data, media_type=content_type, headers={"Cache-Control": "no-cache"})


@router.put("/editions/{edition_id}/cover")
def put_cover(
    edition_id: UUID,
    file: UploadFile = File(...),
    _admin: UUID = Depends(require_admin),
    service: ManageEditionCover = Depends(get_cover_service),
):
    data = file.file.read(MAX_COVER_BYTES + 1)  # nie mehr als Limit + 1 Byte einlesen
    service.set_cover(edition_id, data)
    return {"cover_url": f"/editions/{edition_id}/cover"}


@router.delete("/editions/{edition_id}/cover", status_code=204)
def delete_cover(
    edition_id: UUID,
    _admin: UUID = Depends(require_admin),
    service: ManageEditionCover = Depends(get_cover_service),
):
    service.remove_cover(edition_id)
