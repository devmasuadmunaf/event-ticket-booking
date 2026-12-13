"""Application factory. Run with:  uvicorn app.main:app --reload"""
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings
from .database import connect, init_db
from .errors import AppError
from .routers import auth, bookings, events
from .timeutil import Clock, utcnow


def create_app(settings: Optional[Settings] = None, clock: Clock = utcnow) -> FastAPI:
    settings = settings or Settings.from_env()
    app = FastAPI(title="Event Ticket Booking API", version="1.0.0")
    app.state.settings, app.state.clock = settings, clock

    conn = connect(settings.database_path)
    init_db(conn)
    conn.close()

    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError):
        return JSONResponse({"error": exc.message}, status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError):
        problems = "; ".join(f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors())
        return JSONResponse({"error": f"Invalid request - {problems}"}, status_code=422)

    for router in (auth.router, events.router, bookings.router):
        app.include_router(router)
    return app


app = create_app()
