from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.ports.booking_repository import IBookingRepository
from app.domain.entities.booking import Booking, BookingStatus
from app.domain.exceptions.booking import BookingNotFoundError
from app.infrastructure.db.models.booking import BookingModel


class PostgresBookingRepository(IBookingRepository):
    """PostgreSQL implementation of IBookingRepository using AsyncSession."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _to_entity(model: BookingModel) -> Booking:
        """Convert a database model into a domain entity."""
        return Booking(
            id=model.id,
            user_id=model.user_id,
            event_id=model.event_id,
            tickets=model.tickets,
            total_price=model.total_price,
            booked_at=model.booked_at,
            status=BookingStatus(model.status),
        )

    async def get_by_id(self, booking_id: UUID) -> Booking | None:
        """Return a booking matching the given ID, or None if not found."""
        model = await self._session.get(BookingModel, booking_id)

        if model is None:
            return None

        return self._to_entity(model)

    async def get_by_id_for_update(
        self, booking_id: UUID
    ) -> Booking | None:
        """Return a booking locked for update within an active transaction."""
        statement = (
            select(BookingModel)
            .where(BookingModel.id == booking_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        result = await self._session.execute(statement)
        model = result.scalar_one_or_none()

        if model is None:
            return None

        return self._to_entity(model)

    async def create(self, booking: Booking) -> Booking:
        """Persist a new booking entity and return the saved booking."""
        model = BookingModel(
            id=booking.id,
            user_id=booking.user_id,
            event_id=booking.event_id,
            tickets=booking.tickets,
            total_price=booking.total_price,
            booked_at=booking.booked_at,
            status=booking.status.value,
        )

        self._session.add(model)

        await self._session.flush()
        await self._session.refresh(model)

        return self._to_entity(model)

    async def list_by_user(self, user_id: UUID) -> list[Booking]:
        """Return all bookings belonging to the given user."""
        statement = (
            select(BookingModel)
            .where(BookingModel.user_id == user_id)
            .order_by(BookingModel.booked_at.desc())
        )

        result = await self._session.execute(statement)

        return [
            self._to_entity(model)
            for model in result.scalars().all()
        ]

    async def update(self, booking: Booking) -> Booking:
        """Persist updates to an existing booking and return the updated booking."""
        model = await self._session.get(BookingModel, booking.id)

        if model is None:
            raise BookingNotFoundError()

        model.status = booking.status.value

        await self._session.flush()
        await self._session.refresh(model)

        return self._to_entity(model)