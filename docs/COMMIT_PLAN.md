# Suggested commit plan (Red → Green → Refactor)

The assessment checks your **commit history**, so commit in the order you would have worked.
Every test file already exists in `backend/tests/`; for each slice below, commit the **test first**
(it fails — "red"), then add the implementation (it passes — "green"), then tidy ("refactor").

Add the AI trailer to every commit where AI helped (blank line, then trailer):

    git commit -m "test: reject duplicate event codes" -m "Co-authored-by: Claude <noreply@anthropic.com>"

| # | Slice | Red (tests) | Green (implementation) |
|---|-------|-------------|------------------------|
| 0 | Project setup | — | `.gitignore`, `requirements.txt`, `pytest.ini`, `app/config.py`, `app/errors.py`, `app/timeutil.py` |
| 1 | Password + JWT | `tests/helpers.py`, `tests/test_security.py` | `app/security.py` |
| 2 | Database | — | `app/database.py` |
| 3 | Register / login | `tests/test_auth_service.py` | `app/services/auth_service.py` |
| 4 | Create / update / delete events, unique code | `CreateEventTests`, `UpdateEventTests`, `DeleteAndSeatsTests` in `tests/test_event_service.py` | `app/services/event_service.py` (CRUD + `add_seats`) |
| 5 | List upcoming + search | `ListAndFlagsTests`, `SearchTests` | `list_upcoming`, `search` |
| 6 | Booking | `BookTests` in `tests/test_booking_service.py` | `BookingService.book` |
| 7 | Cancellation + my bookings | `CancelTests`, `ListBookingsTests` | `cancel`, `list_for_user` |
| 8 | HTTP layer | `tests/test_api.py` | `schemas.py`, `deps.py`, `routers/`, `main.py` |
| 9 | Admin seed | — | `app/seed.py` |
| 10 | Frontend: setup, auth | — | Vite/Tailwind config, `api.js`, `AuthContext.jsx`, `AuthPage.jsx` |
| 11 | Frontend: events + search | — | `EventsPage`, `EventCard`, `EventFilters` |
| 12 | Frontend: booking | — | `BookModal`, `BookingsPage` |
| 13 | Frontend: admin tools | — | `EventFormModal`, `AddSeatsModal`, `ConfirmDialog` |
| 14 | Docs | — | README, screenshots, test report, `prompts/` |

Within a slice, split further if you can (one failing test → one fix). Small, honest commits read best.
Do not backdate commits or rewrite dates: the first commit must be after you received the assessment.
