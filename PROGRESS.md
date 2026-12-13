# Project Roadmap & Progress Tracker — Event Ticket Booking System

> **Architecture & Process Rules:**
> - **Backend:** Python, FastAPI, Async SQLAlchemy, PostgreSQL, Alembic, Pydantic, PyJWT, `pwdlib[argon2]`, Pytest (`pytest-asyncio`, `httpx`, `pytest-cov`)
> - **Frontend:** React (JavaScript + Vite), Tailwind CSS, HTML5, CSS3, `react-router-dom`, Vitest + React Testing Library
> - **Design:** Clean Architecture (`domain` → `application` → `infrastructure` → `presentation`) + SOLID principles
> - **Workflow:** Strict TDD (**Red → Green → Refactor**), frequent Git commits with `Co-authored-by:` trailer (after 2 blank lines) on AI-assisted commits

---

## Phase 0: Foundation & Environment Setup
- [x] Initialize fresh Git repository (`ea8f5d3`)
- [x] Create Clean Architecture backend skeleton (`domain`, `application`, `infrastructure`, `presentation`, `tests/{unit,integration}`)
- [x] Configure `requirements.txt`, `pyproject.toml`, `.env.example`, `.gitignore`, and `docker-compose.yml`
- [x] Create `backend/.venv`, install dependencies, and initialize async Alembic (`alembic/env.py` wired to `settings.DATABASE_URL` and `Base.metadata`)
- [x] Start PostgreSQL via `docker compose up -d`, create `event_booking_test` database, and verify `alembic current`
- [x] Configure shared test fixtures in `backend/tests/conftest.py` (test DB session rollback/cleanup, `AsyncClient`, clock/auth helpers)
- [x] Commit Phase 0 baseline setup

---

## Phase 1: Authentication & Role-Based Access Control (User Domain)

### 1.1 Domain & Application Layer (TDD: Unit Tests First)
- [x] Define `User` domain entity (`id`, `email`, `full_name`, `hashed_password`, `role`: `user` | `admin`, `created_at`) and domain exceptions (`DuplicateEmailError`, `InvalidCredentialsError`)
- [x] Define ports/interfaces: `IUserRepository`, `IPasswordHasher`, `ITokenService`
- [x] **Red → Green → Refactor:** `RegisterUser` use case
  - [x] Reject duplicate email (`DuplicateEmailError`)
  - [x] Hash password via `IPasswordHasher` (never store plaintext)
  - [x] Force default role `user` (prevent privilege escalation via registration payload)
- [x] **Red → Green → Refactor:** `LoginUser` use case
  - [x] Reject unknown email or wrong password with uniform `InvalidCredentialsError`
  - [x] Issue JWT containing `sub` (user ID) and `role`

### 1.2 Infrastructure & Presentation Layer (TDD: Integration Tests First)
- [x] Create `UserModel` (SQLAlchemy) and generate + apply Alembic migration
- [x] Implement `PostgresUserRepository`, `Argon2PasswordHasher`, and `JWTTokenService`
- [x] Implement FastAPI auth dependencies: `get_current_user` (`401` on missing/malformed/expired/unknown-user token) and `require_admin` (`403` on non-admin)
- [x] **Red → Green → Refactor:** `POST /api/auth/register` & `POST /api/auth/login`
  - [x] Edge cases: invalid email format (`422`), empty/short password (`422`), duplicate email (`409`), wrong password (`401`), password excluded from all API responses
- [x] Add an Admin seed/bootstrap script (so an Admin account can be created cleanly for local dev/testing)

---

## Phase 2: Event Management & Search (Event Domain)

### 2.1 Domain & Application Layer (TDD: Unit Tests First)
- [x] Define `Event` domain entity (`id`, `event_code`, `name`, `venue`, `category`, `date_time`, `ticket_price`, `seats_available`) and domain exceptions (`DuplicateEventCodeError`, `EventNotFoundError`, `InvalidEventDataError`)
- [x] Define `IEventRepository` and `IClock` (abstracting UTC time for deterministic tests)
- [x] **Red → Green → Refactor:** `CreateEvent` use case
  - [x] Enforce unique `event_code`
  - [x] Validate `ticket_price >= 0`, `seats_available >= 0`, and `date_time` is in the future
- [x] **Red → Green → Refactor:** `ListUpcomingEvents` & `SearchEvents` use cases
  - [x] Exclude past events (`date_time <= clock.now()`) from upcoming list
  - [x] Support filtering by `name`, `venue`, `category`, `date_from`/`date_to`, `min_price`/`max_price`
  - [x] Reject invalid ranges (`min_price > max_price` or `date_from > date_to`)
- [x] **Red → Green → Refactor:** `UpdateEvent` & `DeleteEvent` use cases
  - [x] Allow updating an event while keeping its own `event_code`
  - [x] Reject updating `event_code` to a code already used by another event

### 2.2 Infrastructure & Presentation Layer (TDD: Integration Tests First)
- [x] Create `EventModel` (SQLAlchemy, unique index on `event_code`, `Numeric(10, 2)` for `ticket_price`, timezone-aware `DateTime`) and generate + apply Alembic migration
- [x] Implement `PostgresEventRepository` with dynamic search filters
- [x] Register `/api/events/search` **before** `/api/events/{id}` so `"search"` is never parsed as an event ID
- [x] **Red → Green → Refactor:** Protected Event endpoints
  - [x] `POST /api/events` (Admin only — `401`/`403` checks, `409` on duplicate `event_code`)
  - [x] `GET /api/events` (Protected — returns upcoming events only, includes sold-out upcoming events with `0` seats)
  - [x] `GET /api/events/search` (Protected — single & combined filters, empty list `[]` when no match, `422` on invalid ranges)
  - [x] `PUT /api/events/:id` (Admin only — `404` on missing, `409` on code collision)
  - [x] `DELETE /api/events/:id` (Admin only — `404` on missing; existing-bookings check deferred to Phase 3)

---

## Phase 3: Ticket Booking, Seat Inventory & Cancellation (Booking Domain)

### 3.1 Domain & Application Layer (TDD: Unit Tests First)
- [x] Define `Booking` domain entity (`id`, `user_id`, `event_id`, `tickets`, `total_price`, `booked_at`, `status`: `confirmed` | `cancelled`) and domain exceptions (`InsufficientSeatsError`, `PastEventBookingError`, `InvalidTicketCountError`, `BookingNotFoundError`, `UnauthorizedCancellationError`, `BookingAlreadyCancelledError`, `PastEventCancellationError`)
- [x] Define `IBookingRepository` and transaction/unit-of-work boundary
- [ ] **Red → Green → Refactor:** `BookTickets` use case *(Green complete; Refactor pending)*
  - [x] Reject non-integer, zero, or negative ticket counts (`tickets < 1`)
  - [x] Reject `tickets > event.seats_available` (verify `seats_available` remains unchanged)
  - [x] Reject booking for past events (`event.date_time <= clock.now()`)
  - [x] Compute `total_price = event.ticket_price * tickets` (snapshot price at booking time)
  - [x] Decrement `event.seats_available` by `tickets` and set `status = "confirmed"`
- [ ] **Red → Green → Refactor:** `AddSeats` use case (Admin only) *(Green complete; Refactor pending)*
  - [x] Reject `seats < 1` or non-integer values
  - [x] Increment `event.seats_available`
- [ ] **Red → Green → Refactor:** `GetMyBookings` & `CancelBooking` use cases *(Green complete; Refactor pending)*
  - [x] `GetMyBookings`: return only the requesting user's bookings
  - [x] `CancelBooking`: reject if requester $\neq$ `booking.user_id`
  - [x] `CancelBooking`: reject if event has already started (`event.date_time <= clock.now()`)
  - [x] `CancelBooking`: reject if `booking.status == "cancelled"` (no double-refund of seats)
  - [x] `CancelBooking`: set `status = "cancelled"` and return `booking.tickets` to `event.seats_available`

### 3.2 Infrastructure & Presentation Layer (TDD: Integration Tests First)
- [x] Create `BookingModel` (SQLAlchemy, FKs to `users` and `events`, `Numeric(10, 2)` for `total_price`, `status` enum/string) and generate + apply Alembic migration
- [x] Implement `PostgresBookingRepository` with **row-level locking (`SELECT ... FOR UPDATE`)** inside async DB transactions for `book`, `add-seats`, and `cancel`
- [x] **Red → Green → Refactor:** Protected Booking endpoints
  - [x] `POST /api/events/:id/book` (validates whole number $\ge 1$, concurrency-safe seat decrement, `400`/`409`/`422` errors leave `seats_available` unchanged)
  - [x] `POST /api/events/:id/add-seats` (Admin only — `401`/`403`/`404`/`422`)
  - [x] `GET /api/bookings/me` (user sees only their own bookings; price stays snapshotted even if admin later edits event price)
  - [x] `POST /api/bookings/:id/cancel` (owner-only `403`, before-event-start `400`, no double-cancel `400`/`409`, seats restored)
- [x] Add concurrency integration test (e.g., two parallel booking requests competing for limited seats)

---

## Phase 4: Frontend SPA (React + Vite + Tailwind CSS)

### 4.1 Frontend Setup & Core Shell
- [x] Initialize `frontend/` with Vite (React + JavaScript) and Tailwind CSS
- [x] Configure `react-router-dom`, `AuthContext` (JWT persistence + role decoding), and centralized `fetch` API client (auto-attaches `Authorization: Bearer <token>`, handles `401` logout)
- [x] Configure CORS in FastAPI (`backend/app/main.py`) for the frontend origin
- [x] Build responsive Navbar & ProtectedRoute / AdminRoute wrappers

### 4.2 User & Admin Pages (with Vitest + React Testing Library)
- [x] **Auth Pages:** Registration & Login forms with client validation and API error banners
- [x] **Events Dashboard:** Grid/list of upcoming events showing code, name, venue, category, date/time, price, and seats available
- [x] **Search & Filter Bar:** Filter by name, venue, category, date range, and price range + clear/reset action
- [x] **Booking Flow:** Ticket count selector + "Book" button on each event card; **disabled** when `seats_available === 0` or `date_time` has passed; displays clear error/success feedback and updates seat counts
- [x] **My Bookings Page:** Lists logged-in user's bookings with status badge (`confirmed`/`cancelled`), total price, booking timestamp, and "Cancel" button (hidden/disabled if already cancelled or event has started)
- [x] **Admin Panel:** Forms/modals to Add Event, Edit Event, Delete Event, and Add Seats (visible to Admin users only)
- [x] Write component tests for key UI states (disabled Book button when sold out/past, Cancel button visibility, Search filter submission, Auth forms)

---

## Phase 5: Verification, Documentation & Deliverables
- [x] Run full backend test suite with coverage (`pytest --cov=app --cov-report=term-missing`) and frontend tests (`npm test`)
- [x] Save test report output in the repository
- [ ] Capture screenshots of the running application (Dashboard, Search, Booking, My Bookings, Admin UI)
- [ ] Write comprehensive `README.md`:
  - [x] Project overview & architecture summary
  - [x] Local setup instructions (Docker PostgreSQL, Backend, Frontend, Admin seed)
  - [ ] Application screenshots
  - [x] Mandatory **"My AI Usage"** section (tools used, how used, reflection)
- [ ] Populate `prompts/` folder at repo root with complete, unedited AI chat history exports
- [x] Verify Git commit history shows Red-Green-Refactor progression and `Co-authored-by:` trailers
- [ ] Final submission: verify public GitHub repo or create & verify `git bundle` (`git bundle verify <your-full-name>.bundle`)
- [ ] *(Optional)* Deploy live application for bonus points
