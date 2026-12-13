from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.domain.exceptions.auth import DuplicateEmailError, InvalidCredentialsError
from app.domain.exceptions.booking import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    InsufficientSeatsError,
    InvalidTicketCountError,
    PastEventBookingError,
    PastEventCancellationError,
    UnauthorizedCancellationError,
)
from app.domain.exceptions.event import (
    DuplicateEventCodeError,
    EventNotFoundError,
    InvalidEventDataError,
)
from app.presentation.api.auth import router as auth_router
from app.presentation.api.bookings import router as bookings_router
from app.presentation.api.events import router as events_router


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(DuplicateEmailError)
    async def duplicate_email_handler(
        _: Request,
        exc: DuplicateEmailError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(InvalidCredentialsError)
    async def invalid_credentials_handler(
        _: Request,
        exc: InvalidCredentialsError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": str(exc)},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(DuplicateEventCodeError)
    async def duplicate_event_code_handler(
        _: Request,
        exc: DuplicateEventCodeError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(exc)},
        )

    @app.exception_handler(EventNotFoundError)
    async def event_not_found_handler(
        _: Request,
        exc: EventNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": str(exc)},
        )

    @app.exception_handler(InvalidEventDataError)
    async def invalid_event_data_handler(
        _: Request,
        exc: InvalidEventDataError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": str(exc)},
        )

    booking_error_status_map: dict[type[Exception], int] = {
        InvalidTicketCountError: status.HTTP_422_UNPROCESSABLE_CONTENT,
        BookingNotFoundError: status.HTTP_404_NOT_FOUND,
        UnauthorizedCancellationError: status.HTTP_403_FORBIDDEN,
        PastEventBookingError: status.HTTP_400_BAD_REQUEST,
        PastEventCancellationError: status.HTTP_400_BAD_REQUEST,
        InsufficientSeatsError: status.HTTP_409_CONFLICT,
        BookingAlreadyCancelledError: status.HTTP_409_CONFLICT,
    }
    for exc_type, code in booking_error_status_map.items():
        def _make_handler(http_status: int):
            async def _handler(_: Request, exc: Exception) -> JSONResponse:
                return JSONResponse(
                    status_code=http_status,
                    content={"detail": str(exc)},
                )

            return _handler

        app.add_exception_handler(exc_type, _make_handler(code))

    @app.get("/health", tags=["Health"])
    async def health_check() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth_router)
    app.include_router(events_router)
    app.include_router(bookings_router)

    return app


app = create_app()