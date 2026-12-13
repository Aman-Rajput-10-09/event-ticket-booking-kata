# Test Report — Event Ticket Booking System

Generated: 2026-12-13

## Summary

| Suite | Command | Result | Coverage / Notes |
| --- | --- | --- | --- |
| Backend (Unit + Integration) | `cd backend && .venv/bin/pytest --cov=app --cov-report=term-missing` | **156 passed** (10.57s) | **98%** total statement coverage (1067 stmts, 17 missed) |
| Frontend (Unit / Component) | `cd frontend && npm test` | **7 files, 23 passed** (2.73s) | Vitest + React Testing Library |
| Frontend Lint | `cd frontend && npm run lint` | **0 errors**, 5 warnings (30ms) | `oxlint` across 26 files |
| Frontend Build | `cd frontend && npm run build` | **Passed** (339ms) | `vite build` (`dist/` bundle generated) |
| Neon TLS & Locking Check | Pooled (`FOR UPDATE` txn) + Direct (`SELECT 1`) | **Passed** | Verified against `production` / `neondb` |

---

## Backend Pytest Coverage Output

```text
============================= test session starts ==============================
platform darwin -- Python 3.14.3, pytest-9.2.0, pluggy-1.7.0
rootdir: /Users/amananand/Desktop/Event Ticket Booking System/backend
configfile: pyproject.toml
testpaths: tests
plugins: cov-7.1.0, anyio-4.16.0, asyncio-1.5.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... 
collected 156 items                                                            

tests/integration/test_auth_api.py ...................                   [ 12%]
tests/integration/test_bookings_api.py ...........                       [ 19%]
tests/integration/test_events_api.py ........................            [ 34%]
tests/integration/test_postgres_booking_repository.py ............       [ 42%]
tests/integration/test_postgres_event_repository.py .........            [ 48%]
tests/integration/test_postgres_user_repository.py ......                [ 51%]
tests/unit/test_booking_use_cases.py .........................           [ 67%]
tests/unit/test_config.py ....                                           [ 70%]
tests/unit/test_event_use_cases.py .....................                 [ 83%]
tests/unit/test_login_user.py .....                                      [ 87%]
tests/unit/test_password_hasher.py .....                                 [ 90%]
tests/unit/test_register_user.py ...                                     [ 92%]
tests/unit/test_token_service.py ............                            [100%]

================================ tests coverage ================================
_______________ coverage: platform darwin, python 3.14.3-final-0 _______________

Name                                                    Stmts   Miss  Cover   Missing
-------------------------------------------------------------------------------------
app/__init__.py                                             0      0   100%
app/application/__init__.py                                 0      0   100%
app/application/ports/__init__.py                           8      0   100%
app/application/ports/booking_repository.py                14      0   100%
app/application/ports/clock.py                              5      0   100%
app/application/ports/event_repository.py                  22      0   100%
app/application/ports/password_hasher.py                    6      0   100%
app/application/ports/token_service.py                     11      0   100%
app/application/ports/unit_of_work.py                      13      0   100%
app/application/ports/user_repository.py                   10      0   100%
app/application/use_cases/__init__.py                      12      0   100%
app/application/use_cases/_event_validation.py             25      4    84%   25, 27, 29, 31
app/application/use_cases/add_seats.py                     22      0   100%
app/application/use_cases/book_tickets.py                  31      0   100%
app/application/use_cases/cancel_booking.py                33      1    97%   46
app/application/use_cases/create_event.py                  23      0   100%
app/application/use_cases/delete_event.py                  11      0   100%
app/application/use_cases/get_my_bookings.py                8      0   100%
app/application/use_cases/list_upcoming_events.py           9      0   100%
app/application/use_cases/login_user.py                    26      0   100%
app/application/use_cases/register_user.py                 23      0   100%
app/application/use_cases/search_events.py                 37      0   100%
app/application/use_cases/update_event.py                  25      0   100%
app/core/__init__.py                                        0      0   100%
app/core/config.py                                         42      1    98%   10
app/domain/__init__.py                                      0      0   100%
app/domain/entities/__init__.py                             4      0   100%
app/domain/entities/booking.py                             12      0   100%
app/domain/entities/event.py                                7      0   100%
app/domain/entities/user.py                                12      0   100%
app/domain/exceptions/__init__.py                           4      0   100%
app/domain/exceptions/auth.py                               7      0   100%
app/domain/exceptions/booking.py                           22      0   100%
app/domain/exceptions/event.py                             10      0   100%
app/infrastructure/__init__.py                              0      0   100%
app/infrastructure/db/__init__.py                           0      0   100%
app/infrastructure/db/models/__init__.py                    4      0   100%
app/infrastructure/db/models/booking.py                    17      0   100%
app/infrastructure/db/models/event.py                      18      0   100%
app/infrastructure/db/models/user.py                       15      0   100%
app/infrastructure/db/session.py                           10      2    80%   28-29
app/infrastructure/db/unit_of_work.py                      30      3    90%   32, 44, 50
app/infrastructure/repositories/__init__.py                 0      0   100%
app/infrastructure/repositories/booking_repository.py      43      1    98%   98
app/infrastructure/repositories/event_repository.py        96      2    98%   202, 222
app/infrastructure/repositories/user_repository.py         35      1    97%   67
app/infrastructure/security/__init__.py                     0      0   100%
app/infrastructure/security/password_hasher.py              9      0   100%
app/infrastructure/security/token_service.py               23      0   100%
app/infrastructure/time/__init__.py                         2      0   100%
app/infrastructure/time/clock.py                            5      0   100%
app/main.py                                                43      1    98%   115
app/presentation/__init__.py                                0      0   100%
app/presentation/api/__init__.py                            0      0   100%
app/presentation/api/auth.py                               15      0   100%
app/presentation/api/bookings.py                           29      0   100%
app/presentation/api/events.py                             48      1    98%   179
app/presentation/dependencies/__init__.py                   0      0   100%
app/presentation/dependencies/auth.py                      42      0   100%
app/presentation/dependencies/bookings.py                  29      0   100%
app/presentation/schemas/__init__.py                        0      0   100%
app/presentation/schemas/auth.py                           13      0   100%
app/presentation/schemas/booking.py                        11      0   100%
app/presentation/schemas/event.py                           9      0   100%
-------------------------------------------------------------------------------------
TOTAL                                                    1067     17    98%
============================= 156 passed in 10.57s =============================
```

---

## Frontend Vitest Output

```text
 ✓ src/test/apiClient.test.js (4 tests) 10ms
 ✓ src/test/authContext.test.jsx (4 tests) 62ms
 ✓ src/test/bookingsPage.test.jsx (1 test) 221ms
 ✓ src/test/routesAndNavbar.test.jsx (4 tests) 326ms
 ✓ src/test/eventsPage.test.jsx (3 tests) 625ms
 ✓ src/test/adminPage.test.jsx (2 tests) 792ms
 ✓ src/test/authPages.test.jsx (5 tests) 864ms

 Test Files  7 passed (7)
      Tests  23 passed (23)
   Start at  20:46:14
   Duration  2.73s
```
