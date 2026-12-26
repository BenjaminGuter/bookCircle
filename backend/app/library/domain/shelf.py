from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from app.shared.errors import DomainError


class ReadingStatus(StrEnum):
    WANT_TO_READ = "want_to_read"
    READING = "reading"
    READ = "read"


@dataclass(frozen=True)
class Shelf:
    id: UUID
    owner_id: UUID
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise DomainError("Regalname darf nicht leer sein")
