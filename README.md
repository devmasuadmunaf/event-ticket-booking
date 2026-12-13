# Passline — Event Ticket Booking System

A full-stack ticket booking app built for the Incubyte TDD kata. Users browse upcoming events, search and
filter them, book tickets and cancel bookings. Admins create, edit and delete events and add seats.

- **Backend:** Python 3.10+ · FastAPI · SQLite (on-disk) · JWT auth · tests with pytest/unittest
- **Frontend:** React 18 · Vite · Tailwind CSS · React Router

## Project layout

```
backend/
  app/
    services/        # business rules (framework-free, fully unit-tested)
    routers/         # thin HTTP layer
    security.py      # PBKDF2 password hashing + JWT
    database.py      # schema, connections, write transactions
  tests/             # service tests + HTTP API tests
frontend/src/        # pages/, components/, api client, auth context
docs/                # commit plan, test report
prompts/             # raw AI chat history (required by the assessment)
```

## Run it locally

### 1. Backend (http://localhost:8000, API docs at `/docs`)

**Windows PowerShell (VS Code terminal):**

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
 copy-item .env.example .env
# Open backend/.env and set a private JWT_SECRET and ADMIN_PASSWORD before continuing.
python -m pip install -r requirements.txt
python -m app.seed --demo
uvicorn app.main:app --reload
```

If PowerShell blocks virtual-environment activation, run this once in that terminal, then activate again:
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

**macOS / Linux:**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
cp .env.example .env
# Edit .env and set a private JWT_SECRET and ADMIN_PASSWORD.
pip install -r requirements.txt
python -m app.seed --demo
uvicorn app.main:app --reload
```

The admin login is the `ADMIN_EMAIL` and `ADMIN_PASSWORD` you set in `backend/.env`. Do not use a sample password in a real deployment. Anyone who registers through the app is a regular user —
the API never lets a client choose its own role.

### 2. Frontend (http://localhost:5173)

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` to `localhost:8000`, so no CORS setup is needed in development.
For a deployed build set `VITE_API_URL` to the API's address and add the site to `CORS_ORIGINS`.

### 3. Tests

```bash
cd backend
pytest                       # everything
pytest --cov=app --cov-report=term-missing     # with coverage
python -m unittest tests.test_security tests.test_auth_service tests.test_event_service tests.test_booking_service
```

## API

All endpoints except register/login need `Authorization: Bearer <token>`. Errors are always `{"error": "message"}`.

| Method & path | Who | Notes |
|---|---|---|
| `POST /api/auth/register` | public | `{name, email, password}` → 201 user |
| `POST /api/auth/login` | public | `{email, password}` → `{access_token, token_type, user}` |
| `GET /api/events` | user | upcoming events, soonest first |
| `GET /api/events/search` | user | `name`, `venue` (partial), `category` (exact), `date_from`, `date_to` (`YYYY-MM-DD`, inclusive), `min_price`, `max_price` |
| `POST /api/events` | admin | `{code, name, venue, category, event_datetime, price, seats_available}` |
| `PUT /api/events/{id}` | admin | partial update; seats change only via bookings / add-seats |
| `DELETE /api/events/{id}` | admin | also deletes that event's bookings |
| `POST /api/events/{id}/add-seats` | admin | `{"seats": 50}` |
| `POST /api/events/{id}/book` | user | `{"tickets": 2}` → 201 booking |
| `GET /api/bookings/me` | user | own bookings, newest first, with `can_cancel` |
| `POST /api/bookings/{id}/cancel` | owner | returns seats to the event |

Status codes: 400 invalid input · 401 not logged in · 403 not allowed · 404 not found · 409 conflict
(duplicate event code, event started, already cancelled) · 422 malformed body.

## Business rules and where they're enforced

| Rule | Location |
|---|---|
| Unique event code (case-insensitive; also on update) | `EventService._assert_code_free` + `UNIQUE` column |
| Tickets are a whole number ≥ 1 and ≤ seats available; seats untouched on failure | `BookingService.book` validates before any write |
| No booking once the event has started | `BookingService.book` |
| Booking stores user, event, tickets, total (price at booking × tickets), time, status | `bookings` table; price is snapshotted |
| Cancel: owner only, before start, once only, seats returned | `BookingService.cancel` |
| No overselling under concurrency | `BEGIN IMMEDIATE` transaction (see the 10-thread test) |

## Design decisions and trade-offs

- **Thin routers, fat services.** Services take a DB connection and a clock, so every rule is testable
  without HTTP and "has the event started?" can be tested by moving a fake clock.
- **Plain `sqlite3`** instead of an ORM keeps the SQL explicit and the dependencies small.
- **Times are stored as UTC** and shown in the browser's local time.
- **Deleting an event deletes its bookings** (the spec is silent). An alternative is to refuse deletion
  while confirmed bookings exist; the change would be in `EventService.delete`.
- **Prices are floats rounded to 2 decimals.** Integer minor units would be the next step for real money.
- **Design:** the event card is a ticket stub with a tear line and punch holes — the one memorable element;
  everything else stays quiet.

## Screenshots

_Add your own after running the app (e.g. `docs/screenshots/events.png`):_ login, events dashboard,
search/filters, booking dialog, My bookings, admin forms.

## Test report

The corrected backend suite was run locally in the project-preparation environment on 13 December 2026: **71 tests passed** (`python -m pytest -q`). This includes the service-layer and HTTP API tests. Run the same command on your own Windows machine before submission and keep your own result. The frontend production build still needs to be verified locally with `npm install` and `npm run build`.

## My AI Usage

> **You must rewrite this section in your own words — it is assessed, and you will be asked about it in the
> interview.** The draft below describes what actually happened in the session that produced this code;
> adjust it to match your real workflow.

**Tools used:** Claude (Anthropic) in the claude.ai chat interface.

**How I used it:**
- Gave it the assessment PDF and asked it to generate the project: backend services, tests, API layer,
  React frontend and this README.
- It ran the service-layer tests in its own sandbox (62 passing). It could not install dependencies there,
  so the FastAPI tests (`tests/test_api.py`) and the frontend were **not executed** by the AI — I ran them myself
  and fixed anything that failed. _(Update this once true.)_

**Reflection:** _(write yours: what the AI did well, what you had to correct, what you learned, what you would
do differently. Be specific — e.g. bugs you found, rules you changed, parts you rewrote.)_

Chat history is saved unedited in [`prompts/`](prompts/).
