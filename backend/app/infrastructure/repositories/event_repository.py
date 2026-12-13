from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.event_repository import IEventRepository
from app.domain.entities.event import Event
from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    EventNotFoundError,
)
from app.infrastructure.db.models.event import EventModel


class PostgresEventRepository(IEventRepository):
    """PostgreSQL implementation of IEventRepository using AsyncSession."""

    def __init__(
        self,
        session: AsyncSession,
        autocommit: bool = True,
    ) -> None:
        self._session = session
        self._autocommit = autocommit

    @staticmethod
    def _to_entity(model: EventModel) -> Event:
        """Convert an ORM model into a domain entity."""
        return Event(
            id=model.id,
            event_code=model.event_code,
            name=model.name,
            venue=model.venue,
            category=model.category,
            date_time=model.date_time,
            ticket_price=model.ticket_price,
            seats_available=model.seats_available,
            created_at=model.created_at,
        )

    async def _persist(self) -> None:
        """Persist changes according to transaction ownership."""
        try:
            if self._autocommit:
                await self._session.commit()
            else:
                await self._session.flush()

        except IntegrityError as exc:
            if self._autocommit:
                await self._session.rollback()

            if "ix_events_event_code" in str(exc.orig):
                raise DuplicateEventCodeError() from exc

            raise

    async def get_by_id(self, event_id: UUID) -> Event | None:
        """Return an event matching the given ID, or None if not found."""
        model = await self._session.get(EventModel, event_id)

        if model is None:
            return None

        return self._to_entity(model)

    async def get_by_id_for_update(
        self, event_id: UUID
    ) -> Event | None:
        """Return an event locked for update within an active transaction."""
        statement = (
            select(EventModel)
            .where(EventModel.id == event_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        result = await self._session.execute(statement)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_entity(model)

    async def get_by_code(self, event_code: str) -> Event | None:
        """Return an event matching the given event code, or None if not found."""
        statement = select(EventModel).where(
            EventModel.event_code == event_code
        )

        result = await self._session.execute(statement)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_entity(model)

    async def create(self, event: Event) -> Event:
        """Persist a new event entity and return the saved event."""
        model = EventModel(
            id=event.id,
            event_code=event.event_code,
            name=event.name,
            venue=event.venue,
            category=event.category,
            date_time=event.date_time,
            ticket_price=event.ticket_price,
            seats_available=event.seats_available,
            created_at=event.created_at,
        )

        self._session.add(model)

        await self._persist()
        await self._session.refresh(model)

        return self._to_entity(model)

    async def list_upcoming(self, now: datetime) -> list[Event]:
        """Return all events with date_time strictly after now."""
        statement = (
            select(EventModel)
            .where(EventModel.date_time > now)
            .order_by(EventModel.date_time.asc())
        )

        result = await self._session.execute(statement)

        return [
            self._to_entity(model)
            for model in result.scalars().all()
        ]

    async def search(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Return events matching all provided search criteria."""
        statement = select(EventModel)

        if name is not None:
            statement = statement.where(
                EventModel.name.ilike(f"%{name}%")
            )

        if venue is not None:
            statement = statement.where(
                EventModel.venue.ilike(f"%{venue}%")
            )

        if category is not None:
            statement = statement.where(
                func.lower(EventModel.category) == category.lower()
            )

        if date_from is not None:
            statement = statement.where(
                EventModel.date_time >= date_from
            )

        if date_to is not None:
            statement = statement.where(
                EventModel.date_time <= date_to
            )

        if min_price is not None:
            statement = statement.where(
                EventModel.ticket_price >= min_price
            )

        if max_price is not None:
            statement = statement.where(
                EventModel.ticket_price <= max_price
            )

        statement = statement.order_by(EventModel.date_time.asc())

        result = await self._session.execute(statement)

        return [
            self._to_entity(model)
            for model in result.scalars().all()
        ]

    async def update(self, event: Event) -> Event:
        """Persist updates to an existing event and return the updated event."""
        model = await self._session.get(EventModel, event.id)

        if model is None:
            raise EventNotFoundError()

        model.event_code = event.event_code
        model.name = event.name
        model.venue = event.venue
        model.category = event.category
        model.date_time = event.date_time
        model.ticket_price = event.ticket_price
        model.seats_available = event.seats_available

        await self._persist()
        await self._session.refresh(model)

        return self._to_entity(model)

    async def delete(self, event_id: UUID) -> None:
        """Delete an event by ID."""
        model = await self._session.get(EventModel, event_id)

        if model is None:
            raise EventNotFoundError()

        await self._session.delete(model)
        await self._persist()