from collections.abc import Callable
from typing import Protocol
from uuid import UUID

from app.reading.domain.progress import EditionRef, ReadingProgress
from app.shared.errors import DomainError, NotFoundError
from app.shared.events import DomainEvent


class ProgressRepository(Protocol):
    def get(self, user_id: UUID, book_id: UUID) -> ReadingProgress | None: ...
    def save(self, progress: ReadingProgress) -> None: ...


class EditionLookup(Protocol):
    def find(self, edition_id: UUID) -> EditionRef | None: ...


class UpdateReadingProgress:
    def __init__(
        self,
        progress: ProgressRepository,
        editions: EditionLookup,
        handle_event: Callable[[DomainEvent], None],
    ) -> None:
        self._progress = progress
        self._editions = editions
        self._handle_event = handle_event

    def execute(
        self,
        user_id: UUID,
        edition_id: UUID,
        page: int,
        *,
        correction: bool = False,
    ) -> ReadingProgress:
        edition = self._editions.find(edition_id)
        if edition is None:
            raise NotFoundError("Ausgabe nicht gefunden")

        progress = self._progress.get(user_id, edition.book_id)
        if progress is None:
            progress = ReadingProgress.start(user_id, edition)
        elif progress.edition_id != edition_id:
            raise DomainError("Lesefortschritt gehört zu einer anderen Ausgabe")

        if correction:
            progress.correct_to(page)
        else:
            progress.advance_to(page)

        self._progress.save(progress)
        for event in progress.pull_events():
            self._handle_event(event)
        return progress
