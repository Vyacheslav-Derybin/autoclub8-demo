"""Автоклуб8 — демо записи в автосервис.

FastAPI: клиентская запись, админ-панель, лента событий, ICS.
Запуск: python -m uvicorn app:app --host 127.0.0.1 --port 8030
"""
from __future__ import annotations

import os
from datetime import date, datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")

app = FastAPI(title="Автоклуб8 · демо записи", docs_url="/api/docs", redoc_url=None)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Минимальные защитные заголовки для демо-приложения."""

    async def dispatch(self, request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return response


app.add_middleware(SecurityHeadersMiddleware)


class BookingIn(BaseModel):
    service: str
    date: str
    time: str
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=10, max_length=30)
    brand: str = ""
    model: str = ""
    plate: str = ""
    company: str = ""
    source: str = "site"
    tg_id: int | None = None


class StatusIn(BaseModel):
    status: str


class RemindIn(BaseModel):
    kind: str = "day"


@app.on_event("startup")
def startup() -> None:
    db.init()


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "time": datetime.now().isoformat(timespec="seconds")}


@app.get("/api/bootstrap")
def bootstrap(day: str | None = None) -> dict:
    target = day or date.today().isoformat()
    return {
        "company": {
            "name": "Автоклуб8",
            "address": "Москва, ул. Садовники, 11А",
            "metro": "м. Коломенская",
            "phone": "8 (499) 647-89-46",
            "hours": "ежедневно 9:00–21:00",
            "rating": "4,7 на Яндекс Картах",
            "since": 2010,
        },
        "services": db.services(),
        "masters": db.masters(),
        "fleets": db.fleets(),
        "stats": db.stats(target),
        "date": target,
    }


@app.get("/api/slots")
def slots(day: str, service: str) -> dict:
    try:
        rows = db.slots(day, service)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"date": day, "service": service, "slots": rows}


@app.post("/api/bookings", status_code=201)
def create_booking(payload: BookingIn) -> dict:
    try:
        booking = db.create_booking(payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return booking


@app.get("/api/bookings")
def list_bookings(day: str | None = None) -> dict:
    target = day or date.today().isoformat()
    return {"date": target, "bookings": db.list_bookings(target)}


@app.patch("/api/bookings/{booking_id}/status")
def patch_status(booking_id: int, payload: StatusIn) -> dict:
    try:
        return db.set_status(booking_id, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/bookings/{booking_id}/remind")
def post_remind(booking_id: int, payload: RemindIn) -> dict:
    try:
        return db.remind(booking_id, payload.kind)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/events")
def get_events(limit: int = Query(30, ge=1, le=100)) -> dict:
    return {"events": db.events(limit)}


@app.get("/api/stats")
def get_stats(day: str | None = None) -> dict:
    return db.stats(day or date.today().isoformat())


@app.get("/api/bookings/{booking_id}/ics")
def download_ics(booking_id: int) -> Response:
    try:
        booking = db.get_booking(booking_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=db.ics(booking),
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{booking["public_id"]}.ics"'},
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/panel")
def panel() -> FileResponse:
    """Живая панель смены для монитора: расписание дня, KPI, лента."""
    return FileResponse(os.path.join(STATIC_DIR, "panel.html"))


@app.get("/kp")
def kp() -> FileResponse:
    """Страница коммерческого предложения: приветствие, комплект, кнопки демо/витрина."""
    return FileResponse(os.path.join(STATIC_DIR, "kp.html"))


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
