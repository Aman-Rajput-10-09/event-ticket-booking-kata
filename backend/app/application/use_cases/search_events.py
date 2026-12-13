from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event


@dataclass(frozen=True, slots=True)
class SearchEventsInput:
    """Optional filter criteria for searching events."""

    name: str | None = None
    venue: str | None = None
    category: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None


class SearchEvents:
    """Use case for searching events by metadata, date range, or price range."""

    def __init__(self, event_repository: IEventRepository) -> None:
        self._event_repository = event_repository

    async def execute(self, filters: SearchEventsInput) -> list[Event]:
        """Validate filter ranges and return matching events."""
        raise NotImplementedError
