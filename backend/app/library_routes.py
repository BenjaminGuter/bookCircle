from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.circle_routes import DatabaseSession, DevUser
from app.library.domain.shelf import ReadingStatus, Shelf
from app.library.infrastructure.sql_shelves import SqlShelves
from app.shared.errors import NotFoundError

router = APIRouter(prefix="/shelves", tags=["library"])


class ShelfInput(BaseModel):
    name: str = Field(max_length=100)


class EntryInput(BaseModel):
    status: ReadingStatus = ReadingStatus.WANT_TO_READ


@router.post("", status_code=201)
def create_shelf(data: ShelfInput, user_id: DevUser, session: DatabaseSession):
    shelf = Shelf(uuid4(), user_id, data.name.strip())
    if not SqlShelves(session).add(shelf):
        raise HTTPException(409, "Ein Regal mit diesem Namen existiert bereits")
    return {"id": shelf.id, "name": shelf.name}


@router.get("")
def list_shelves(user_id: DevUser, session: DatabaseSession):
    return [dict(row) for row in SqlShelves(session).list(user_id)]


@router.get("/{shelf_id}")
def get_shelf(shelf_id: UUID, user_id: DevUser, session: DatabaseSession):
    repository = SqlShelves(session)
    shelf = repository.get(shelf_id, user_id)
    return {"id": shelf.id, "name": shelf.name, "entries": [dict(row) for row in repository.entries(shelf.id)]}


@router.put("/{shelf_id}/books/{book_id}", status_code=204)
def put_book(shelf_id: UUID, book_id: UUID, data: EntryInput, user_id: DevUser, session: DatabaseSession):
    repository = SqlShelves(session)
    repository.get(shelf_id, user_id, lock=True)
    if session.execute(
        text("SELECT id FROM catalog.books WHERE id = :id"), {"id": book_id}
    ).scalar_one_or_none() is None:
        raise NotFoundError("Buch nicht gefunden")
    repository.put_book(shelf_id, book_id, data.status)
    return Response(status_code=204)


@router.delete("/{shelf_id}/books/{book_id}", status_code=204)
def remove_book(shelf_id: UUID, book_id: UUID, user_id: DevUser, session: DatabaseSession):
    repository = SqlShelves(session)
    repository.get(shelf_id, user_id, lock=True)
    repository.remove_book(shelf_id, book_id)
    return Response(status_code=204)
