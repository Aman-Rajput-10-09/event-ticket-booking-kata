from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event
from app.domain.exceptions.event import InvalidEventDataError


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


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
        if filters.min_price is not None and filters.min_price < 0:
            raise InvalidEventDataError("Minimum price cannot be negative.")
        if filters.max_price is not None and filters.max_price < 0:
            raise InvalidEventDataError("Maximum price cannot be negative.")
        if (
            filters.min_price is not None
            and filters.max_price is not None
            and filters.min_price > filters.max_price
        ):
            raise InvalidEventDataError("Minimum price cannot exceed maximum price.")

        if filters.date_from is not None and filters.date_from.utcoffset() is None:
            raise InvalidEventDataError("Start date must include a timezone.")
        if filters.date_to is not None and filters.date_to.utcoffset() is None:
            raise InvalidEventDataError("End date must include a timezone.")
        if (
            filters.date_from is not None
            and filters.date_to is not None
            and filters.date_from > filters.date_to
        ):
            raise InvalidEventDataError("Start date cannot exceed end date.")

        return await self._event_repository.search(
            name=_normalize_optional_text(filters.name),
            venue=_normalize_optional_text(filters.venue),
            category=_normalize_optional_text(filters.category),
            date_from=filters.date_from,
            date_to=filters.date_to,
            min_price=filters.min_price,
            max_price=filters.max_price,
        )
