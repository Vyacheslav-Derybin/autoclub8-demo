"""Telegram-бот Автоклуб8: запись, напоминания, статусы, корпоративные заявки.

Запуск:
    set BOT_TOKEN=123456:AA...
    set ADMIN_CHAT_ID=123456789
    python bot.py

Без токена бот не стартует — веб-демо работает отдельно.
"""
from __future__ import annotations

import asyncio
import html
import os
from datetime import date, datetime, timedelta

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ADDRESS = "Москва, ул. Садовники, 11А (м. Коломенская)"
PHONE = "8 (499) 647-89-46"
MONTHS = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]
POPULAR = ["to", "diagnostika", "shinomontazh", "shod-razval", "tormoza", "podveska"]

dp = Dispatcher(storage=MemoryStorage())


class Booking(StatesGroup):
    phone = State()
    name = State()
    confirm = State()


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


def e(value: object) -> str:
    return html.escape(str(value or ""))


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


def service_kb() -> InlineKeyboardMarkup:
    rows = []
    row = []
    for slug in POPULAR:
        service = db._service(slug)
        if not service:
            continue
        row.append(InlineKeyboardButton(text=service["name"], callback_data=f"svc:{slug}"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="Все услуги и цены", callback_data="all")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def date_kb() -> InlineKeyboardMarkup:
    today = date.today()
    buttons = []
    for offset in range(3):
        d = today + timedelta(days=offset)
        label = ["Сегодня", "Завтра", "Послезавтра"][offset]
        buttons.append(InlineKeyboardButton(
            text=f"{label}, {d.day} {MONTHS[d.month - 1][:3]}",
            callback_data=f"date:{d.isoformat()}",
        ))
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


def time_kb(day: str, slug: str) -> InlineKeyboardMarkup:
    rows = []
    row = []
    for slot in db.slots(day, slug):
        if not slot["available"]:
            continue
        row.append(InlineKeyboardButton(text=slot["time"], callback_data=f"time:{slot['time']}"))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([InlineKeyboardButton(text="← Другая дата", callback_data="back:date")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Подтвердить запись", callback_data="confirm")],
        [InlineKeyboardButton(text="Изменить дату", callback_data="back:date")],
    ])


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Здравствуйте! Это <b>Автоклуб8</b> на Садовниках, 11А.\n"
        "Запишу на сервис за минуту — без звонка.\n\n"
        "Что нужно сделать?",
        reply_markup=service_kb(),
    )


@dp.message(Command("my"))
async def my_bookings(message: Message) -> None:
    rows = []
    with db.connect() as conn:
        rows = conn.execute(
            """SELECT b.*, s.name AS service_name, m.name AS master_name
               FROM bookings b
               LEFT JOIN services s ON s.slug=b.service_slug
               LEFT JOIN masters m ON m.id=b.master_id
               WHERE b.tg_id=? AND b.date>=? AND b.status NOT IN ('done','no_show')
               ORDER BY b.date, b.time LIMIT 5""",
            (message.from_user.id, date.today().isoformat()),
        ).fetchall()
    if not rows:
        await message.answer("Активных записей нет. Записаться — /start")
        return
    lines = ["<b>Ваши записи</b>"]
    for row in rows:
        lines.append(
            f"\n{row['public_id']} · {day_label(row['date'])} в {row['time']}\n"
            f"{e(row['service_name'])} · {e(row['brand'])} {e(row['model'])}\n"
            f"Мастер — {e(row['master_name'])}"
        )
    await message.answer("\n".join(lines))


@dp.message(Command("today"))
async def today_admin(message: Message) -> None:
    admin = os.environ.get("ADMIN_CHAT_ID", "").strip()
    if not admin or str(message.chat.id) != admin:
        await message.answer("Команда для администратора сервиса.")
        return
    rows = db.list_bookings(date.today().isoformat())
    if not rows:
        await message.answer("На сегодня записей нет.")
        return
    lines = [f"<b>Смена на {day_label(date.today().isoformat())}</b>"]
    for row in rows:
        mark = {"new": "•", "confirmed": "✓", "in_work": "⚙", "ready": "!", "done": "✔", "no_show": "×"}[row["status"]]
        lines.append(
            f"{mark} {row['time']} · {e(row['brand'])} {e(row['model'])} · "
            f"{e(row['service_name'])} · {e(row['name'])} · {e(row['phone'])}"
        )
    await message.answer("\n".join(lines))


@dp.callback_query(F.data == "all")
async def all_services(callback: CallbackQuery) -> None:
    services = db.services()
    lines = ["<b>Услуги и цены</b>"]
    for service in services:
        price = f"от {service['price_from']} ₽" if service["price_from"] else "по запросу"
        lines.append(f"• {e(service['name'])} — {price}")
    await callback.message.answer("\n".join(lines))
    await callback.message.answer("Выберите услугу:", reply_markup=service_kb())
    await callback.answer()


@dp.callback_query(F.data.startswith("svc:"))
async def choose_service(callback: CallbackQuery, state: FSMContext) -> None:
    slug = callback.data.split(":", 1)[1]
    service = db._service(slug)
    if not service:
        await callback.answer("Услуга не найдена", show_alert=True)
        return
    await state.update_data(service=slug)
    await state.set_state(None)
    price = f"от {service['price_from']} ₽" if service["price_from"] else "по запросу"
    await callback.message.edit_text(
        f"<b>{e(service['name'])}</b>\n{price} · {service['duration']} мин\n\nНа когда записать?",
        reply_markup=date_kb(),
    )
    await callback.answer()


@dp.callback_query(F.data.startswith("date:"))
async def choose_date(callback: CallbackQuery, state: FSMContext) -> None:
    day = callback.data.split(":", 1)[1]
    data = await state.get_data()
    slug = data.get("service")
    if not slug:
        await callback.message.edit_text("Начнём заново: /start")
        await callback.answer()
        return
    await state.update_data(date=day)
    await state.set_state(None)
    keyboard = time_kb(day, slug)
    if not keyboard.inline_keyboard or len(keyboard.inline_keyboard) == 1:
        await callback.message.edit_text(
            f"На {day_label(day)} свободного времени нет. Выберите другую дату.",
            reply_markup=date_kb(),
        )
        await callback.answer()
        return
    await callback.message.edit_text(
        f"<b>{day_label(day)}</b> · свободное время:",
        reply_markup=keyboard,
    )
    await callback.answer()


@dp.callback_query(F.data == "back:date")
async def back_to_date(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(None)
    await callback.message.edit_text("Выберите дату:", reply_markup=date_kb())
    await callback.answer()


@dp.callback_query(F.data.startswith("time:"))
async def choose_time(callback: CallbackQuery, state: FSMContext) -> None:
    time_s = callback.data.split(":", 1)[1]
    data = await state.get_data()
    if not data.get("service") or not data.get("date"):
        await callback.message.edit_text("Начнём заново: /start")
        await callback.answer()
        return
    await state.update_data(time=time_s)
    await state.set_state(Booking.phone)
    await callback.message.edit_text(
        f"Записал на <b>{day_label(data['date'])}, {time_s}</b>.\n"
        "Напишите номер телефона — пришлю подтверждение."
    )
    await callback.answer()


@dp.message(Booking.phone)
async def get_phone(message: Message, state: FSMContext) -> None:
    digits = "".join(ch for ch in (message.text or "") if ch.isdigit())
    if len(digits) < 10:
        await message.answer("В номере не хватает цифр. Напишите, например: +7 900 123-45-67")
        return
    await state.update_data(phone=message.text.strip())
    await state.set_state(Booking.name)
    await message.answer("Как вас зовут? Администратор будет знать, кого встречать.")


@dp.message(Booking.name)
async def get_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2:
        await message.answer("Напишите имя — хотя бы пару букв.")
        return
    await state.update_data(name=name)
    data = await state.get_data()
    service = db._service(data["service"])
    price = f"от {service['price_from']} ₽" if service["price_from"] else "по запросу"
    await state.set_state(Booking.confirm)
    await message.answer(
        "Проверьте запись:\n\n"
        f"<b>{e(service['name'])}</b>\n"
        f"{day_label(data['date'])}, {data['time']}\n"
        f"{e(data['phone'])}\n"
        f"Стоимость — {price}\n"
        f"{ADDRESS}",
        reply_markup=confirm_kb(),
    )


@dp.callback_query(F.data == "confirm", Booking.confirm)
async def confirm_booking(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    try:
        booking = db.create_booking({
            "service": data["service"],
            "date": data["date"],
            "time": data["time"],
            "name": data["name"],
            "phone": data["phone"],
            "source": "telegram",
            "tg_id": callback.from_user.id,
        })
    except ValueError as exc:
        await callback.message.edit_text(f"Не получилось: {e(exc)}. Попробуйте /start")
        await callback.answer()
        return

    await state.clear()
    service = db._service(booking["service_slug"])
    price = f"от {service['price_from']} ₽" if service["price_from"] else "по запросу"
    await callback.message.edit_text(
        f"Готово! Запись <b>{booking['public_id']}</b>.\n\n"
        f"{e(booking['service_name'])}, {day_label(booking['date'])} в {booking['time']}.\n"
        f"Мастер — {e(booking['master_name'])}.\n"
        f"Стоимость — {price}.\n"
        f"Адрес: {ADDRESS}.\n\n"
        "Напомню за день и за 2 часа. Перенести запись — /my"
    )
    await callback.answer("Записал")

    admin = os.environ.get("ADMIN_CHAT_ID", "").strip()
    if admin:
        try:
            await callback.bot.send_message(
                int(admin),
                "Новая запись из Telegram\n"
                f"{booking['public_id']} · {day_label(booking['date'])} в {booking['time']}\n"
                f"{e(booking['brand'])} {e(booking['model'])} · {e(booking['service_name'])}\n"
                f"{e(booking['name'])} · {e(booking['phone'])}",
            )
        except Exception as exc:  # админ мог не начать чат с ботом
            print("admin notify failed:", type(exc).__name__, exc)


@dp.callback_query(F.data == "confirm")
async def confirm_without_state(callback: CallbackQuery) -> None:
    await callback.answer("Сессия устарела. Начните заново: /start", show_alert=True)


async def reminders_loop(bot: Bot) -> None:
    """За день и за 2 часа. Флаги не дают отправить дважды."""
    while True:
        try:
            now = datetime.now()
            today = date.today()
            tomorrow = today + timedelta(days=1)

            conn = db.connect()
            try:
                rows = conn.execute(
                    """SELECT b.*, s.name AS service_name FROM bookings b
                       LEFT JOIN services s ON s.slug=b.service_slug
                       WHERE b.tg_id IS NOT NULL AND b.remind_day=0
                         AND b.date=? AND b.status IN ('new','confirmed')""",
                    (tomorrow.isoformat(),),
                ).fetchall()
                for row in rows:
                    text = (
                        f"Автоклуб8: завтра в {row['time']} ждём вас на {row['service_name']}. "
                        f"Адрес: {ADDRESS}. Если планы изменились — ответьте в этот чат."
                    )
                    await bot.send_message(row["tg_id"], text)
                    conn.execute("UPDATE bookings SET remind_day=1 WHERE id=?", (row["id"],))
                    db.add_event(conn, row["id"], "reminder", "telegram", text)
                conn.commit()

                rows = conn.execute(
                    """SELECT b.*, s.name AS service_name FROM bookings b
                       LEFT JOIN services s ON s.slug=b.service_slug
                       WHERE b.tg_id IS NOT NULL AND b.remind_2h=0
                         AND b.date=? AND b.status IN ('new','confirmed')""",
                    (today.isoformat(),),
                ).fetchall()
                for row in rows:
                    start = datetime.strptime(f"{row['date']} {row['time']}", "%Y-%m-%d %H:%M")
                    delta = (start - now).total_seconds() / 60
                    if 0 < delta <= 120:
                        text = (
                            f"Автоклуб8: напоминаем — сегодня в {row['time']} у вас "
                            f"{row['service_name']}. {ADDRESS}."
                        )
                        await bot.send_message(row["tg_id"], text)
                        conn.execute("UPDATE bookings SET remind_2h=1 WHERE id=?", (row["id"],))
                        db.add_event(conn, row["id"], "reminder", "telegram", text)
                conn.commit()
            finally:
                conn.close()
        except Exception as exc:
            print("reminder loop:", type(exc).__name__, exc)
        await asyncio.sleep(60)


async def events_loop(bot: Bot) -> None:
    """Статус, выставленный в веб-админке, уходит клиенту в Telegram."""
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
                       WHERE e.id>? AND e.kind='notify' AND e.channel='telegram'
                         AND b.tg_id IS NOT NULL
                       ORDER BY e.id""",
                    (last_id,),
                ).fetchall()
                for row in rows:
                    last_id = max(last_id, row["id"])
                    try:
                        await bot.send_message(row["tg_id"], row["text"])
                    except Exception as exc:
                        print("status push:", type(exc).__name__, exc)
                if rows:
                    last_id = max(row["id"] for row in rows)
            finally:
                conn.close()
        except Exception as exc:
            print("events loop:", type(exc).__name__, exc)
        await asyncio.sleep(15)


async def main() -> None:
    load_env(os.path.join(BASE_DIR, ".env"))
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token:
        print("BOT_TOKEN не задан.")
        print("1) Создайте бота у @BotFather")
        print("2) Скопируйте .env.example в .env и вставьте токен")
        print("3) python bot.py")
        return

    db.init()
    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    asyncio.create_task(reminders_loop(bot))
    asyncio.create_task(events_loop(bot))
    print("bot started")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
