"""MAX-бот Автоклуб8 на официальном MAX Bot API.

Та же SQLite-база `data/demo.db`, что у FastAPI и Telegram-бота.
Документация: https://dev.max.ru/docs-api/
Базовый URL: https://platform-api2.max.ru
Authorization: <MAX_BOT_TOKEN>

Запуск (демо, Long Polling):
    set MAX_BOT_TOKEN=...
    set MAX_ADMIN_ID=123456789
    python max_bot.py

Production: не использовать Long Polling; запустить `max_webhook.py`
и зарегистрировать HTTPS-webhook `POST /max/webhook` через POST /subscriptions.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from typing import Any

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ADDRESS = "Москва, ул. Садовники, 11А (м. Коломенская)"
PHONE = "8 (499) 647-89-46"
MONTHS = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]
POPULAR = ["to", "diagnostika", "shinomontazh", "shod-razval", "tormoza", "podveska"]
STATUS_MARK = {
    "new": "•",
    "confirmed": "✓",
    "in_work": "*",
    "ready": "!",
    "done": "✔",
    "no_show": "×",
}

# In-memory FSM. Для production заменить на таблицу max_sessions в SQLite/Redis.
STATES: dict[int, dict[str, Any]] = {}

MAX_API_BASE = os.environ.get("MAX_API_BASE", "https://platform-api2.max.ru").rstrip("/")
MAX_UPDATE_TYPES = ["bot_started", "message_created", "message_callback"]


def load_env(path: str) -> None:
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def token() -> str:
    return os.environ.get("MAX_BOT_TOKEN", "").strip()


def api_base() -> str:
    return os.environ.get("MAX_API_BASE", "https://platform-api2.max.ru").rstrip("/")


def day_label(value: str) -> str:
    d = datetime.strptime(value, "%Y-%m-%d").date()
    return f"{d.day} {MONTHS[d.month - 1]}"


def rel_day(value: str) -> str:
    today = date.today()
    d = datetime.strptime(value, "%Y-%m-%d").date()
    if d == today:
        return "сегодня"
    if d == today + timedelta(days=1):
        return "завтра"
    if d == today + timedelta(days=2):
        return "послезавтра"
    return day_label(value)


def money(value: int | None) -> str:
    return f"от {value} ₽" if value else "по запросу"


def keyboard(rows: list[list[dict[str, Any]]]) -> dict[str, Any]:
    return {"type": "inline_keyboard", "payload": {"buttons": rows}}


def cb(text: str, payload: str) -> dict[str, str]:
    return {"type": "callback", "text": text, "payload": payload}


def msg(text: str) -> dict[str, str]:
    return {"type": "message", "text": text}


def service_kb() -> dict[str, Any]:
    rows: list[list[dict[str, Any]]] = []
    row: list[dict[str, Any]] = []
    for slug in POPULAR:
        service = db._service(slug)
        if not service:
            continue
        row.append(cb(service["name"], f"svc:{slug}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([cb("Все услуги и цены", "all")])
    return keyboard(rows)


def date_kb() -> dict[str, Any]:
    today = date.today()
    buttons = []
    for offset in range(3):
        d = today + timedelta(days=offset)
        label = ["Сегодня", "Завтра", "Послезавтра"][offset]
        buttons.append(cb(f"{label}, {d.day} {MONTHS[d.month - 1][:3]}", f"date:{d.isoformat()}"))
    return keyboard([buttons])


def time_kb(day: str, slug: str) -> dict[str, Any]:
    rows: list[list[dict[str, Any]]] = []
    row: list[dict[str, Any]] = []
    for slot in db.slots(day, slug):
        if not slot["available"]:
            continue
        row.append(cb(slot["time"], f"time:{slot['time']}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([cb("← Другая дата", "back:date")])
    return keyboard(rows)


def confirm_kb() -> dict[str, Any]:
    return keyboard([
        [cb("Подтвердить запись", "confirm")],
        [cb("Изменить дату", "back:date")],
        [cb("Отмена", "cancel")],
    ])


def request_contact_kb() -> dict[str, Any]:
    return keyboard([
        [{"type": "request_contact", "text": "Поделиться контактом"}],
        [cb("Отмена", "cancel")],
    ])


async def api(method: str, path: str, body: dict[str, Any] | None = None,
              params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Call MAX Bot API. Token only in Authorization header."""
    query = urllib.parse.urlencode(params or {}, doseq=True)
    url = f"{api_base()}{path}" + (f"?{query}" if query else "")
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": token(), "Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    def _do() -> dict[str, Any]:
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            try:
                payload = json.loads(raw)
            except Exception:
                payload = {"code": f"http.{exc.code}", "message": raw}
            payload.setdefault("success", False)
            payload["http_status"] = exc.code
            return payload

    return await asyncio.to_thread(_do)


async def send_message(chat_id: int | str, text: str,
                       attachments: list[dict[str, Any]] | None = None,
                       disable_link_preview: bool = True) -> dict[str, Any]:
    body: dict[str, Any] = {"text": text, "disable_link_preview": disable_link_preview}
    if attachments:
        body["attachments"] = attachments
    return await api("POST", "/messages", body, {"chat_id": chat_id})


async def send_to_user(user_id: int | str, text: str,
                       attachments: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"text": text, "disable_link_preview": True}
    if attachments:
        body["attachments"] = attachments
    return await api("POST", "/messages", body, {"user_id": user_id})


async def answer_callback(callback_id: str, message: dict[str, Any] | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if message is not None:
        body["message"] = message
    return await api("POST", "/answers", body, {"callback_id": callback_id})


def phone_digits(value: str) -> str:
    return "".join(ch for ch in value if ch.isdigit())


def valid_phone(value: str) -> bool:
    return len(phone_digits(value)) >= 10


def parse_vcf_phone(vcf_info: str) -> str:
    m = re.search(r"TEL[^:\n]*:([+0-9()\-\s]+)", vcf_info or "", re.I)
    return (m.group(1).strip() if m else "").replace(" ", "")


def contact_phone(message: dict[str, Any]) -> str:
    body = message.get("body") or {}
    attachments = message.get("attachments") or body.get("attachments") or []
    for attachment in attachments:
        if attachment.get("type") == "contact":
            payload = attachment.get("payload") or {}
            phone = parse_vcf_phone(str(payload.get("vcf_info") or ""))
            if valid_phone(phone):
                return phone
    return ""


def message_text(message: dict[str, Any]) -> str:
    body = message.get("body") or {}
    return (body.get("text") or "").strip()


def recipient_chat_id(message: dict[str, Any]) -> int | str:
    recipient = message.get("recipient") or {}
    return recipient.get("chat_id") or recipient.get("user_id") or message.get("chat_id")


def sender_user_id(message: dict[str, Any]) -> int | str | None:
    sender = message.get("sender") or {}
    return sender.get("user_id") or message.get("user_id")


def sender_name(message: dict[str, Any]) -> str:
    sender = message.get("sender") or {}
    return (sender.get("name") or sender.get("first_name") or "Клиент").strip()


def is_admin(user_id: int | str | None, chat_id: int | str | None = None) -> bool:
    admin = os.environ.get("MAX_ADMIN_ID", "").strip()
    if not admin:
        return False
    return str(user_id) == admin or str(chat_id) == admin


async def start(chat_id: int | str, user_id: int | str | None, payload: str | None = None) -> None:
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    STATES.pop(key, None)
    STATES[key] = {"stage": "service"}
    text = (
        "Здравствуйте! Это Автоклуб8 на Садовниках, 11А.\n"
        "Запишу на сервис за минуту, без звонка.\n\n"
        "Что нужно сделать?"
    )
    if payload:
        text += f"\n\nЗапрос: {payload}"
    await send_message(chat_id, text, [service_kb()])


async def all_services(chat_id: int | str) -> None:
    lines = ["Услуги и цены"]
    for service in db.services():
        lines.append(f"• {service['name']} — {money(service['price_from'])}")
    await send_message(chat_id, "\n".join(lines), [service_kb()])


async def my_bookings(chat_id: int | str, user_id: int | str | None, source: str = "max") -> None:
    if user_id is None:
        await send_message(chat_id, "Не удалось определить ваш ID.")
        return
    with db.connect() as conn:
        rows = conn.execute(
            """SELECT b.*, s.name AS service_name, m.name AS master_name
               FROM bookings b
               LEFT JOIN services s ON s.slug=b.service_slug
               LEFT JOIN masters m ON m.id=b.master_id
               WHERE b.tg_id=? AND b.source=? AND b.date>=? AND b.status NOT IN ('done','no_show')
               ORDER BY b.date, b.time LIMIT 5""",
            (int(user_id), source, date.today().isoformat()),
        ).fetchall()
    if not rows:
        await send_message(chat_id, "Активных записей нет. /start", [msg("Записаться")])
        return
    lines = ["Ваши записи"]
    for row in rows:
        lines.append(
            f"\n{row['public_id']} · {day_label(row['date'])} в {row['time']}\n"
            f"{row['service_name']} · {row['brand']} {row['model']}\n"
            f"Мастер: {row['master_name']}"
        )
    await send_message(chat_id, "\n".join(lines))


async def today_admin(chat_id: int | str, user_id: int | str | None) -> None:
    if not is_admin(user_id, chat_id):
        await send_message(chat_id, "Команда для администратора сервиса.")
        return
    rows = db.list_bookings(date.today().isoformat())
    if not rows:
        await send_message(chat_id, "На сегодня записей нет.")
        return
    lines = [f"Смена на {day_label(date.today().isoformat())}"]
    for row in rows:
        mark = STATUS_MARK.get(row["status"], "•")
        lines.append(
            f"{mark} {row['time']} · {row['brand']} {row['model']} · "
            f"{row['service_name']} · {row['name']} · {row['phone']}"
        )
    await send_message(chat_id, "\n".join(lines))


async def choose_service(chat_id: int | str, user_id: int | str | None, slug: str) -> None:
    service = db._service(slug)
    if not service:
        await send_message(chat_id, "Услуга не найдена.")
        return
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    STATES.setdefault(key, {})["service"] = slug
    STATES[key]["stage"] = "date"
    text = (
        f"{service['name']}\n"
        f"{money(service['price_from'])} · {service['duration']} мин\n\n"
        f"На когда записать?"
    )
    await send_message(chat_id, text, [date_kb()])


async def choose_date(chat_id: int | str, user_id: int | str | None, day: str) -> None:
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    state = STATES.setdefault(key, {})
    slug = state.get("service")
    if not slug:
        await send_message(chat_id, "Начнём заново: /start")
        return
    state["date"] = day
    state["stage"] = "time"
    slots = [s for s in db.slots(day, slug) if s["available"]]
    if not slots:
        await send_message(chat_id, "На этот день свободного времени нет. Выберите другую дату.", [date_kb()])
        return
    service = db._service(slug)
    await send_message(
        chat_id,
        f"{service['name']}, {rel_day(day)}\nСвободное время ({len(slots)}):",
        [time_kb(day, slug)],
    )


async def choose_time(chat_id: int | str, user_id: int | str | None, time_s: str) -> None:
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    state = STATES.setdefault(key, {})
    state["time"] = time_s
    state["stage"] = "phone"
    day = state.get("date", date.today().isoformat())
    slug = state.get("service", "")
    service = db._service(slug)
    text = (
        f"{service['name'] if service else 'Услуга'}\n"
        f"{rel_day(day)} в {time_s}\n\n"
        f"Напишите номер телефона или нажмите «Поделиться контактом»."
    )
    await send_message(chat_id, text, [request_contact_kb()])


async def accept_phone(chat_id: int | str, user_id: int | str | None, phone: str) -> None:
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    if not valid_phone(phone):
        await send_message(chat_id, "Номер не распознан. Напишите телефон, например +7 900 111-22-33.")
        return
    state = STATES.setdefault(key, {})
    state["phone"] = phone
    state["stage"] = "name"
    await send_message(chat_id, "Напишите имя, хотя бы пару букв.")


async def accept_name(chat_id: int | str, user_id: int | str | None, name: str, sender_fallback: str) -> None:
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    name = name.strip()
    if len(name) < 2:
        name = sender_fallback.strip() or name
    if len(name) < 2:
        await send_message(chat_id, "Напишите имя, хотя бы пару букв.")
        return
    state = STATES.setdefault(key, {})
    state["name"] = name
    state["stage"] = "confirm"
    slug = state.get("service")
    service = db._service(slug) if slug else None
    summary = (
        f"{service['name'] if service else 'Услуга'}\n"
        f"{rel_day(state.get('date', ''))} в {state.get('time', '')}\n"
        f"Телефон: {state.get('phone')}\n"
        f"Имя: {name}\n\n"
        f"Адрес: {ADDRESS}\n"
        f"Гарантия на работы до 180 дней."
    )
    await send_message(chat_id, summary, [confirm_kb()])


async def confirm_booking(chat_id: int | str, user_id: int | str | None, sender_fallback: str) -> None:
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    state = STATES.get(key, {})
    try:
        booking = db.create_booking({
            "service": state["service"],
            "date": state["date"],
            "time": state["time"],
            "name": state.get("name") or sender_fallback or "Клиент",
            "phone": state["phone"],
            "brand": state.get("brand", ""),
            "model": state.get("model", ""),
            "plate": state.get("plate", ""),
            "company": state.get("company", ""),
            "source": "max",
            "tg_id": int(user_id) if user_id is not None and str(user_id).isdigit() else None,
        })
    except (KeyError, ValueError) as exc:
        await send_message(chat_id, f"Не удалось записать: {exc}")
        return
    STATES.pop(key, None)
    text = (
        f"Запись создана: {booking['public_id']}\n"
        f"{booking['service_name']}\n"
        f"{rel_day(booking['date'])} в {booking['time']}\n"
        f"Мастер: {booking['master_name']}\n\n"
        f"Адрес: {ADDRESS}\n"
        f"Телефон сервиса: {PHONE}\n\n"
        f"Напомню за день и за 2 часа."
    )
    await send_message(chat_id, text)
    admin = os.environ.get("MAX_ADMIN_ID", "").strip()
    if admin:
        await send_to_user(
            admin,
            f"Новая запись {booking['public_id']} (MAX)\n"
            f"{booking['service_name']} · {booking['date']} {booking['time']}\n"
            f"{booking['name']} · {booking['phone']}",
        )


async def cancel(chat_id: int | str, user_id: int | str | None) -> None:
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    STATES.pop(key, None)
    await send_message(chat_id, "Отменено. /start")


async def on_message(message: dict[str, Any]) -> None:
    chat_id = recipient_chat_id(message)
    user_id = sender_user_id(message)
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    text = message_text(message)
    state = STATES.setdefault(key, {})
    stage = state.get("stage")

    if text.startswith("/start"):
        payload = text.split(" ", 1)[1].strip() if " " in text else None
        await start(chat_id, user_id, payload)
        return
    if text == "/my":
        await my_bookings(chat_id, user_id)
        return
    if text == "/today":
        await today_admin(chat_id, user_id)
        return
    if text.lower() in {"/cancel", "отмена"}:
        await cancel(chat_id, user_id)
        return
    if text in {"Записаться", "/book"}:
        await start(chat_id, user_id)
        return

    if stage == "phone":
        phone = contact_phone(message) or text
        await accept_phone(chat_id, user_id, phone)
        return
    if stage == "name":
        await accept_name(chat_id, user_id, text, sender_name(message))
        return

    # Нет активного сценария: не выдумываем, показываем услуги.
    await send_message(chat_id, "Что нужно сделать?", [service_kb()])


async def on_callback(update: dict[str, Any]) -> None:
    callback = update.get("callback") or {}
    callback_id = callback.get("callback_id") or ""
    payload = callback.get("payload") or ""
    message = callback.get("message") or {}
    user = callback.get("user") or {}
    user_id = user.get("user_id") or sender_user_id(message)
    key = int(user_id) if user_id is not None and str(user_id).isdigit() else 0
    chat_id = recipient_chat_id(message) or callback.get("chat_id") or user_id
    sender_fallback = (user.get("name") or user.get("first_name") or "Клиент")

    if payload == "cancel":
        await answer_callback(callback_id)
        await cancel(chat_id, user_id)
    elif payload == "all":
        await answer_callback(callback_id)
        await all_services(chat_id)
    elif payload.startswith("svc:"):
        await answer_callback(callback_id)
        await choose_service(chat_id, user_id, payload.split(":", 1)[1])
    elif payload.startswith("date:"):
        await answer_callback(callback_id)
        await choose_date(chat_id, user_id, payload.split(":", 1)[1])
    elif payload.startswith("time:"):
        await answer_callback(callback_id)
        await choose_time(chat_id, user_id, payload.split(":", 1)[1])
    elif payload == "back:date":
        await answer_callback(callback_id)
        state = STATES.setdefault(key, {})
        slug = state.get("service")
        if not slug:
            await send_message(chat_id, "Начнём заново: /start")
            return
        state["stage"] = "date"
        await send_message(chat_id, "На когда записать?", [date_kb()])
    elif payload == "confirm":
        await answer_callback(callback_id)
        await confirm_booking(chat_id, user_id, sender_fallback)
    elif payload == "my":
        await answer_callback(callback_id)
        await my_bookings(chat_id, user_id)
    else:
        await answer_callback(callback_id)


async def handle_update(update: dict[str, Any]) -> None:
    update_type = update.get("update_type")
    if update_type == "bot_started":
        chat_id = update.get("chat_id") or (update.get("user") or {}).get("user_id")
        user_id = (update.get("user") or {}).get("user_id") or update.get("user_id")
        await start(chat_id, user_id, update.get("payload"))
    elif update_type == "message_created":
        message = update.get("message") or {}
        await on_message(message)
    elif update_type == "message_callback":
        await on_callback(update)
    # Остальные события (bot_stopped, message_removed...) игнорируем.


async def events_loop() -> None:
    """Status push: web-admin `kind=notify`, `channel=max`, `source=max`."""
    conn = db.connect()
    try:
        row = conn.execute("SELECT COALESCE(MAX(id),0) AS m FROM events").fetchone()
        last_id = row["m"]
    finally:
        conn.close()

    while True:
        try:
            conn = db.connect()
            try:
                rows = conn.execute(
                    """SELECT e.id, e.text, b.tg_id FROM events e
                       JOIN bookings b ON b.id=e.booking_id
                       WHERE e.id>? AND e.kind='notify' AND e.channel='max'
                         AND b.source='max' AND b.tg_id IS NOT NULL
                       ORDER BY e.id""",
                    (last_id,),
                ).fetchall()
                for row in rows:
                    last_id = max(last_id, row["id"])
                    try:
                        await send_to_user(row["tg_id"], row["text"])
                    except Exception as exc:
                        print("max status push:", type(exc).__name__, exc)
                if rows:
                    last_id = max(row["id"] for row in rows)
            finally:
                conn.close()
        except Exception as exc:
            print("max events loop:", type(exc).__name__, exc)
        await asyncio.sleep(15)


async def reminder_loop() -> None:
    """T-24h and T-2h reminders for bookings created in MAX."""
    while True:
        try:
            conn = db.connect()
            try:
                now = datetime.now()
                today = now.date().isoformat()
                tomorrow = (now.date() + timedelta(days=1)).isoformat()
                due_day = conn.execute(
                    """SELECT id, tg_id, time, service_name, date FROM bookings b
                       LEFT JOIN services s ON s.slug=b.service_slug
                       WHERE b.source='max' AND b.tg_id IS NOT NULL AND b.date=?
                         AND b.remind_day=0 AND b.status NOT IN ('done','no_show')""",
                    (tomorrow,),
                ).fetchall()
                due_2h = conn.execute(
                    """SELECT id, tg_id, time, service_name, date FROM bookings b
                       LEFT JOIN services s ON s.slug=b.service_slug
                       WHERE b.source='max' AND b.tg_id IS NOT NULL AND b.date=?
                         AND b.remind_2h=0 AND b.status NOT IN ('done','no_show')""",
                    (today,),
                ).fetchall()
                current_minutes = now.hour * 60 + now.minute
                due_2h = [r for r in due_2h if _minutes(r["time"]) - current_minutes <= 120 and _minutes(r["time"]) >= current_minutes]

                for row in due_day:
                    db.remind(row["id"], "day")
                    text = (
                        f"Автоклуб8: завтра в {row['time']} ждём вас на {row['service_name']}. "
                        f"Если планы изменились, ответьте в чат, перенесём запись."
                    )
                    await send_to_user(row["tg_id"], text)
                for row in due_2h:
                    db.remind(row["id"], "2h")
                    text = (
                        f"Автоклуб8: напоминаем, сегодня в {row['time']} у вас {row['service_name']}. "
                        f"Адрес: ул. Садовники, 11А."
                    )
                    await send_to_user(row["tg_id"], text)
            finally:
                conn.close()
        except Exception as exc:
            print("max reminder loop:", type(exc).__name__, exc)
        await asyncio.sleep(60)


def _minutes(value: str) -> int:
    hour, minute = value.split(":")
    return int(hour) * 60 + int(minute)


async def poll_loop() -> None:
    """Long Polling for development. Cannot be combined with webhook for one bot."""
    marker: int | None = None
    while True:
        try:
            params: dict[str, Any] = {"timeout": 30, "limit": 100, "update_types": MAX_UPDATE_TYPES}
            if marker is not None:
                params["marker"] = marker
            result = await api("GET", "/updates", None, params)
            for update in result.get("updates") or []:
                await handle_update(update)
            if result.get("marker") is not None:
                marker = result["marker"]
        except Exception as exc:
            print("max poll:", type(exc).__name__, exc)
            await asyncio.sleep(3)


async def subscribe_webhook(url: str, secret: str | None = None) -> dict[str, Any]:
    """POST /subscriptions. Production requires HTTPS 443, trusted cert, valid secret."""
    body: dict[str, Any] = {"url": url, "update_types": MAX_UPDATE_TYPES}
    if secret:
        body["secret"] = secret
    return await api("POST", "/subscriptions", body)


async def main() -> None:
    load_env(os.path.join(BASE_DIR, ".env"))
    global MAX_API_BASE
    MAX_API_BASE = api_base()

    db.init()

    if not token():
        print("MAX_BOT_TOKEN не задан.")
        print("1) Создайте бота на https://business.max.ru/self (профиль юрлица/ИП/самозанятого, верификация, модерация)")
        print("2) Скопируйте .env.example в .env и вставьте MAX_BOT_TOKEN")
        print("3) python max_bot.py")
        print("Веб-демо и Telegram-бот работают отдельно.")
        return

    # optional CLI: python max_bot.py --subscribe https://domain/max/webhook
    if len(sys.argv) >= 3 and sys.argv[1] == "--subscribe":
        secret = os.environ.get("MAX_SECRET", "").strip() or None
        result = await subscribe_webhook(sys.argv[2], secret)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    me = await api("GET", "/me")
    print("MAX bot:", json.dumps(me, ensure_ascii=False)[:300])
    await asyncio.gather(poll_loop(), events_loop(), reminder_loop())


if __name__ == "__main__":
    asyncio.run(main())
