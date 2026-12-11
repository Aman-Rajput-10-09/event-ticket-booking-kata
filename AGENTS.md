# AGENTS.md

## 1. Interaction & Execution Rules
- **Discuss before acting:** Do not create, modify, or delete files, install packages, or write implementation code unless explicitly asked to proceed with implementation.
- **No automatic Git commits:** Never run `git commit` or `git push` on your own. When asked for a commit, suggest the exact `git add` and `git commit` commands using the project's AI co-authorship format (two empty lines before `Co-authored-by:`).
- **Keep it simple:** Avoid over-engineering, unnecessary abstractions, or unapproved dependencies.
- **Track progress:** Update checkboxes in `PROGRESS.md` as tasks are completed.

## 2. Architecture & Design Principles
- **Clean Architecture (strict inward dependencies):**
  - `app/domain/`: Pure Python entities, value rules, and domain exceptions. Zero FastAPI, Pydantic, or SQLAlchemy imports.
  - `app/application/`: Single-purpose use cases and abstract repository/service interfaces (ports).
  - `app/infrastructure/`: Async SQLAlchemy ORM models, PostgreSQL repositories, Argon2 hasher, JWT service, and system clock.
  - `app/presentation/`: Thin FastAPI routers, Pydantic request/response schemas, auth/role dependencies, and error-to-HTTP mapping.
- **SOLID Principles:**
  - Single Responsibility per use case/service and thin controllers.
  - Dependency Inversion via interfaces in `application/` injected into use cases and FastAPI `Depends()`.

## 3. TDD Workflow (Red → Green → Refactor)
1. **Red:** Write failing unit tests (in `tests/unit/` with mocked ports) and/or integration tests (in `tests/integration/` against real PostgreSQL) before writing production code.
2. **Green:** Write the minimal, clean code needed to make tests pass.
3. **Refactor:** Clean up duplication, naming, and structure while keeping all tests green.
- Never use an in-memory database for integration tests; test against PostgreSQL.

## 4. Tech Stack & Concurrency Guardrails
- **Backend:** Python, FastAPI (async), Async SQLAlchemy (`expire_on_commit=False`), PostgreSQL (`asyncpg`), Alembic, Pydantic, PyJWT, `pwdlib[argon2]`, Pytest (`pytest-asyncio`, `httpx`, `pytest-cov`).
- **Concurrency & Transactions:** All seat-mutating operations (`book`, `cancel`, `add-seats`) must run inside an async DB transaction using row-level locking (`SELECT ... FOR UPDATE`) on the target event/booking.
- **Frontend:** React (JavaScript + Vite), Tailwind CSS, `react-router-dom`, Vitest + React Testing Library. Keep state simple (`AuthContext` + local state; no Redux/TypeScript).

## 5. Kata & AI Policy Compliance
- Follow all business rules and edge cases documented in `PROGRESS.md`.
- Maintain clear commit history for Red-Green-Refactor steps and include `Co-authored-by:` trailers on AI-assisted commits.