# Event Ticket Booking System

A full-stack Event Ticket Booking System built with **FastAPI**, **Async SQLAlchemy**, **PostgreSQL**, and **React (Vite + Tailwind CSS)** following **Clean Architecture**, **SOLID** principles, and strict **Test-Driven Development (Red → Green → Refactor)**.

- **Live App:** https://event-ticket-booking-kata-frontend.vercel.app/login
- **Swagger API Docs:** https://event-ticket-booking-kata-backend.vercel.app/docs

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [API Endpoints](#api-endpoints)
- [Local Setup](#local-setup)
- [Admin Bootstrap](#admin-bootstrap)
- [Production Deployment (Vercel + Neon)](#production-deployment-vercel--neon)
- [Running Tests & Quality Checks](#running-tests--quality-checks)
- [Screenshots](#screenshots)
- [My AI Usage](#my-ai-usage)

---

## Features

### Authentication & Role-Based Access Control
- User registration (`POST /api/auth/register`) with Argon2 password hashing (`pwdlib[argon2]`) and forced default `user` role (prevents privilege escalation).
- JWT-based login (`POST /api/auth/login`) issuing HS256 tokens with `sub` and `role` claims.
- Protected endpoints with `get_current_user` (`401` on missing/invalid/expired tokens) and `require_admin` (`403` on non-admin users).

### Event Management & Discovery
- Upcoming events listing (`GET /api/events`) excluding past events while keeping sold-out upcoming events visible (`seats_available = 0`).
- Multi-criteria search (`GET /api/events/search`) by `name`, `venue`, `category`, `date_from`/`date_to`, and `min_price`/`max_price` with range validation (`422` on invalid ranges).
- Admin CRUD (`POST /api/events`, `PUT /api/events/{event_id}`, `DELETE /api/events/{event_id}`) with unique normalized `event_code` enforcement and `409 Conflict` protection when deleting an event with existing bookings.

### Concurrency-Safe Ticket Booking & Cancellation
- Ticket booking (`POST /api/events/{event_id}/book`) inside an async database transaction with row-level locking (`SELECT ... FOR UPDATE`) to prevent overselling under concurrent requests.
- Snapshots `total_price = event.ticket_price * tickets` at booking time so later event price edits do not mutate historical bookings.
- Admin seat replenishment (`POST /api/events/{event_id}/add-seats`) with row-level locking.
- User bookings history (`GET /api/bookings/me`) and owner-only cancellation (`POST /api/bookings/{booking_id}/cancel`) before event start time, restoring seats and preventing double-cancellation.

### Frontend SPA
- React + Vite + Tailwind CSS single-page application (`frontend/`).
- Protected and Admin route guards (`ProtectedRoute`, `AdminRoute`) backed by `AuthContext` JWT persistence and automatic `401` logout handling.
- **Events Dashboard** (`/events`): upcoming events grid, search & filter bar, ticket selector, and disabled "Book" button when sold out or past.
- **My Bookings** (`/bookings`): booking status badges (`confirmed` / `cancelled`), snapshotted total price, booking timestamp, and "Cancel" action gated by status and event start time.
- **Admin Dashboard** (`/admin`): create, edit, delete events, and add seats.

---

## Architecture

The backend follows **Clean Architecture** with strict inward dependencies:

```text
backend/app/
├── domain/          # Pure Python entities (User, Event, Booking) & domain exceptions (no framework imports)
├── application/     # Single-purpose use cases & abstract repository/service ports (IUnitOfWork, IClock, etc.)
├── infrastructure/  # Async SQLAlchemy ORM models, PostgreSQL repositories (FOR UPDATE), Argon2 hasher, PyJWT, Clock
├── presentation/    # Thin FastAPI routers, Pydantic schemas, auth/role dependencies, exception-to-HTTP mapping
└── core/            # Settings via pydantic-settings
```

### Key Design Decisions
- **Unit of Work & Row-Level Locking:** Seat-mutating use cases (`BookTickets`, `AddSeats`, `CancelBooking`) execute within `IUnitOfWork` using `SELECT ... FOR UPDATE` on the target event/booking rows.
- **Deterministic Time:** `IClock` abstracts UTC time in the application layer so unit tests control time deterministically.
- **Database Migrations:** Managed via async Alembic (`backend/alembic/versions/`).

---

## Tech Stack

- **Backend:** Python 3.14, FastAPI, Async SQLAlchemy, PostgreSQL 16 (`asyncpg`), Alembic, Pydantic v2, PyJWT, `pwdlib[argon2]`, Pytest (`pytest-asyncio`, `httpx`, `pytest-cov`)
- **Frontend:** React 19, Vite, Tailwind CSS v4, `react-router-dom`, Vitest, React Testing Library, `oxlint`
- **Infrastructure:** Docker Compose (PostgreSQL 16 Alpine)

---

## API Endpoints

| Method | Path | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Health check |
| `POST` | `/api/auth/register` | Public | Register a new `user` account |
| `POST` | `/api/auth/login` | Public | Authenticate and receive JWT |
| `GET` | `/api/events` | Authenticated | List upcoming events |
| `GET` | `/api/events/search` | Authenticated | Search events with filters |
| `POST` | `/api/events` | Admin | Create a new event |
| `PUT` | `/api/events/{event_id}` | Admin | Update an existing event |
| `DELETE` | `/api/events/{event_id}` | Admin | Delete an event (409 if bookings exist) |
| `POST` | `/api/events/{event_id}/book` | Authenticated | Book tickets for an upcoming event |
| `POST` | `/api/events/{event_id}/add-seats` | Admin | Add seats to an event |
| `GET` | `/api/bookings/me` | Authenticated | List current user's bookings |
| `POST` | `/api/bookings/{booking_id}/cancel` | Authenticated (Owner) | Cancel booking before event starts |

---

## Local Setup

### Prerequisites
- Docker & Docker Compose
- Python 3.12+ (tested on Python 3.14)
- Node.js 20+ & npm

### 1. Start PostgreSQL

```bash
docker compose up -d
```

Create the test database (used by integration tests):

```bash
docker exec -it event_booking_db psql -U postgres -c "CREATE DATABASE event_booking_test;"
```

### 2. Backend Setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Update `JWT_SECRET_KEY` in `backend/.env` before running in non-local environments.

Run database migrations:

```bash
alembic upgrade head
```

Start the FastAPI server:

```bash
uvicorn app.main:app --reload --port 8000
```

API docs are available at `http://localhost:8000/docs`.

### 3. Frontend Setup

```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The app runs at `http://localhost:5173`.

---

## Admin Bootstrap

Public registration always assigns the `user` role. To create an initial `admin` user idempotently, run `backend/scripts/seed_admin.py` from `backend/` with your `.venv` activated:

```bash
cd backend
source .venv/bin/activate
python -m scripts.seed_admin --email admin@example.com --full-name "Platform Admin" --password "YourStrongPassword123"
```

Alternatively, pass `ADMIN_EMAIL`, `ADMIN_FULL_NAME`, and `ADMIN_PASSWORD` as environment variables.

---

## Production Deployment (Vercel + Neon)

This repository is configured to deploy as **two separate Vercel projects** from the same GitHub repository, backed by **Neon PostgreSQL**.

### 1. Neon PostgreSQL Setup
- **Org / Project:** `org-square-bread-95633101` / `blue-surf-11137994`
- **Target Branch / Database:** `production` / `neondb`
- **Pooled vs. Direct URLs:**
  - `DATABASE_URL`: Use Neon's **pooled** (`-pooler`) connection string for the FastAPI backend.
  - `DATABASE_URL_UNPOOLED`: Use Neon's **direct** (unpooled) connection string when running Alembic migrations locally/explicitly before serving traffic.
  - Both URLs are automatically normalized by `backend/app/core/config.py` for SQLAlchemy + `asyncpg` (`postgresql+asyncpg://...` and `ssl=require`, stripping unsupported `channel_binding`). Local Docker PostgreSQL defaults remain unchanged when these variables are not overridden.

### 2. Run Production Migrations & Seed Admin (Explicit Pre-Traffic Step)
Migrations are intentionally kept **out of Vercel builds and app startup**. Run them explicitly from `backend/` against your Neon **direct** URL before serving traffic:

```bash
cd backend
source .venv/bin/activate

# Set the direct Neon URL for Alembic (falls back to DATABASE_URL if unset)
export DATABASE_URL_UNPOOLED="<your-neon-direct-connection-string>"

# Apply migrations and verify the active revision
alembic upgrade head
alembic current
```

Seed an initial admin account against the target Neon database:

```bash
DATABASE_URL="<your-neon-direct-or-pooled-connection-string>" \
  python -m scripts.seed_admin \
  --email "<admin-email@example.com>" \
  --full-name "<Platform Admin>" \
  --password "<StrongAdminPassword>"
```

### 3. Vercel Dashboard Setup (Import the Same Repo Twice)

#### Project 1 — Backend (FastAPI)
- **Root Directory:** `backend`
- **Framework Preset:** FastAPI (entry point `app/main.py`)
- **Build / Output Settings:** Default
- **Environment Variables (Backend only):**
  - `DATABASE_URL`: Neon **pooled** connection string
  - `JWT_SECRET_KEY`: Fresh cryptographically random secret (do not reuse `change-me-in-production`)
  - `DEBUG`: `false`
  - `CORS_ORIGINS`: JSON array containing the exact Frontend HTTPS origin, e.g. `["https://your-frontend.vercel.app"]`

#### Project 2 — Frontend (React + Vite)
- **Root Directory:** `frontend`
- **Framework Preset:** Vite
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **SPA Routing:** Configured via `frontend/vercel.json` so direct links (`/events`, `/bookings`, `/admin`) and browser refreshes resolve to `/index.html`.
- **Environment Variables (Frontend only):**
  - `VITE_API_BASE_URL`: Backend HTTPS origin **without** `/api` (e.g. `https://your-backend.vercel.app`), because `frontend/src/api/client.js` appends `/api/...`.
  - Keep `DATABASE_URL` and `JWT_SECRET_KEY` strictly on the backend project.

### 4. Deployment Order
1. Run `alembic upgrade head`, `alembic current`, and `python -m scripts.seed_admin` against Neon.
2. Import and deploy the **Backend** Vercel project (`backend/`) to obtain its `https://...vercel.app` URL.
3. Import and deploy the **Frontend** Vercel project (`frontend/`) with `VITE_API_BASE_URL` set to the Backend HTTPS origin.
4. Set `CORS_ORIGINS` on the **Backend** Vercel project to `["https://<your-frontend-domain>.vercel.app"]` and redeploy the Backend.

### 5. Post-Deploy Checklist
- **Health:** `GET https://<backend-domain>/health` returns `200` with `{"status":"ok"}`.
- **CORS:** Browser requests from `https://<frontend-domain>` to `https://<backend-domain>/api/...` succeed without CORS errors.
- **Login:** Sign in on `/login` and verify `/events` loads upcoming events.
- **Deep Link Refresh:** Navigate to `/events` or `/bookings` and hard-refresh the browser to confirm `frontend/vercel.json` serves the SPA without a `404`.

---

## Running Tests & Quality Checks

Detailed output is saved in [TEST_REPORT.md](./TEST_REPORT.md).

### Backend (Unit + Real PostgreSQL Integration Tests)

```bash
cd backend
.venv/bin/pytest --cov=app --cov-report=term-missing
```

- Latest run: **152 passed**, **98% total coverage**.

### Frontend (Tests, Lint, Production Build)

```bash
cd frontend
npm test
npm run lint
npm run build
```

- `npm test`: **7 test files, 23 tests passed**
- `npm run lint`: **0 errors** (7 warnings)
- `npm run build`: **Passed** (`dist/` generated)

---

## Screenshots

### Sign In
![Sign In](screenshots/login.png)

### Create Account
![Create Account](screenshots/register.png)

### Events Dashboard & Search
![Events Dashboard & Search](screenshots/events.png)

### My Bookings
![My Bookings](screenshots/bookings.png)

### Swagger API Docs
![Swagger API Docs](screenshots/swagger-docs.png)

---

## My AI Usage

### Tools Used
- **Antigravity (AI Coding Assistant)** for architecture planning, TDD Red-Green-Refactor implementation across backend and frontend, test authoring, and documentation.

### How AI Was Used
- **Planning & Architecture:** Designed the Clean Architecture layer boundaries (`domain`, `application`, `infrastructure`, `presentation`), database schema, and phased roadmap in `PROGRESS.md` and `AGENTS.md`.
- **TDD Workflow:** Wrote failing unit and integration tests first (Red), implemented minimal domain/use-case/repository/API logic to pass them (Green), and refactored shared validation and error handling (Refactor).
- **Concurrency & Edge Cases:** Implemented `SELECT ... FOR UPDATE` row-level locking via `IUnitOfWork` and added multi-session concurrency integration tests to verify that competing last-seat bookings allow only one winner.
- **Frontend SPA:** Built the React + Vite + Tailwind CSS pages, `AuthContext`, API client, and Vitest + React Testing Library test suite.
- **Prompt Traceability:** Complete, unedited AI chat exports for each phase are stored in `prompts/`.

### Reflection
- **What worked well:** Enforcing strict TDD and Clean Architecture guardrails in `AGENTS.md` kept the AI-generated code modular, testable without framework coupling in `domain/`, and easy to verify against real PostgreSQL rather than mocks or in-memory SQLite.
- **Challenges & Verification:** Every AI-generated change was verified by running the full pytest suite against PostgreSQL, inspecting coverage reports, running Vitest/oxlint/Vite build, and reviewing git diffs before committing with `Co-authored-by:` trailers.
