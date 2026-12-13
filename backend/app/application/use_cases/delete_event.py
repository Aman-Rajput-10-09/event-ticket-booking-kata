from uuid import UUID

from app.application.ports.event_repository import IEventRepository


class DeleteEvent:
    """Use case for deleting an existing event."""

    def __init__(self, event_repository: IEventRepository) -> None:
        self._event_repository = event_repository

    async def execute(self, event_id: UUID) -> None:
        """Delete an event by ID or raise EventNotFoundError if missing."""
        raise NotImplementedError
