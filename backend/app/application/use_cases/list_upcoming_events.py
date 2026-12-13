from app.application.ports.clock import IClock
from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event


class ListUpcomingEvents:
    """Use case for listing all upcoming events."""

    def __init__(
        self,
        event_repository: IEventRepository,
        clock: IClock,
    ) -> None:
        self._event_repository = event_repository
        self._clock = clock

    async def execute(self) -> list[Event]:
        """Return all events scheduled after the current UTC time."""
        return await self._event_repository.list_upcoming(self._clock.now())
