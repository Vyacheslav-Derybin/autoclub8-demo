"""Общее ядро демо Автоклуб8: SQLite, слоты, записи, события.

Одна база для веб-приложения и Telegram-бота.
"""
from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "demo.db")

OPEN_HOUR = 9
CLOSE_HOUR = 21
SLOT_MIN = 30
POSTS = 4

STATUS_LABELS = {
    "new": "Записан",
    "confirmed": "Подтверждён",
    "in_work": "В работе",
    "ready": "Готов",
    "done": "Выдан",
    "no_show": "Не приехал",
}

STATUS_ORDER = ["new", "confirmed", "in_work", "ready", "done"]

SERVICES = [
    ("to", "Техническое обслуживание", "ТО", 4000, 90, "Масло, фильтры, жидкости — 18 видов работ", 1),
    ("diagnostika", "Компьютерная диагностика", "Диагностика", 500, 45, "Считывание ошибок, проверка систем", 2),
    ("shinomontazh", "Шиномонтаж", "Колёса", 2400, 60, "Комплект колёс, балансировка", 3),
    ("shod-razval", "Сход-развал 3D", "Колёса", 2800, 60, "Регулировка углов установки колёс", 4),
    ("hranenie", "Хранение шин", "Колёса", 3600, 30, "Сезонное хранение комплекта", 5),
    ("avtoelektrika", "Автоэлектрика", "Электрика", 1600, 60, "Стартер, генератор, ABS, проводка", 6),
    ("podveska", "Подвеска", "Ходовая", 960, 90, "Амортизаторы, рычаги, сайлентблоки", 7),
    ("tormoza", "Тормозная система", "Ходовая", 960, 60, "Колодки, диски, суппорты, ABS", 8),
    ("vyhlop", "Выхлопная система", "Двигатель", 1120, 60, "Глушитель, катализатор, сварка", 9),
    ("sceplenie", "Сцепление", "Трансмиссия", 1600, 120, "Замена и регулировка сцепления", 10),
    ("ohlazhdenie", "Система охлаждения", "Двигатель", 800, 60, "Радиатор, патрубки, антифриз", 11),
    ("transmissiya", "Трансмиссия", "Трансмиссия", 1600, 90, "МКПП, приводы, ШРУСы", 12),
    ("rulevoe", "Рулевое управление", "Ходовая", 800, 60, "Рейка, наконечники, ГУР", 13),
    ("akpp", "АКПП", "Трансмиссия", None, 120, "Диагностика и ремонт — по запросу", 14),
    ("dvigatel", "Двигатель", "Двигатель", None, 120, "Диагностика и ремонт — по запросу", 15),
]

MASTERS = [
    ("Артём Кузнецов", "Пост 1", "ТО, Двигатель, Тормоза"),
    ("Дмитрий Соколов", "Пост 2", "Ходовая, Рулевое, Трансмиссия"),
    ("Илья Морозов", "Пост 3", "Электрика, Диагностика, АКПП"),
    ("Сергей Лебедев", "Пост 4", "Колёса, ТО, Выхлоп"),
]

# Демонстрационные записи: (время, услуга, имя, телефон, авто, статус, источник, компания)
DEMO_DAY = [
    ("09:00", "to", "Алексей Морозов", "+7 916 240-18-33", ("Kia", "Rio", "А123ВС77"), "done", "telegram", None),
    ("09:30", "diagnostika", "Мария Ковалёва", "+7 925 771-04-12", ("Hyundai", "Solaris", "В884КМ77"), "done", "site", None),
    ("10:00", "podveska", "Игорь Соколов", "+7 903 118-77-40", ("Skoda", "Octavia", "Е301ОР77"), "done", "phone", None),
    ("11:00", "shinomontazh", "Наталья Волкова", "+7 926 604-55-21", ("Lada", "Vesta", "М557ТУ77"), "done", "telegram", None),
    ("12:00", "tormoza", "Павел Лебедев", "+7 915 330-92-08", ("Toyota", "Camry", "О992АХ77"), "ready", "site", None),
    ("12:30", "to", "Елена Смирнова", "+7 909 512-40-77", ("Volkswagen", "Polo", "Т114НВ77"), "ready", "telegram", "ООО «ГК Логистик»"),
    ("13:30", "avtoelektrika", "Дмитрий Орлов", "+7 977 208-63-15", ("Ford", "Focus", "Н763СК77"), "in_work", "site", None),
    ("14:00", "shod-razval", "Анна Фёдорова", "+7 985 441-29-90", ("Mazda", "6", "У428ВЕ77"), "in_work", "telegram", None),
    ("15:30", "to", "Сергей Зайцев", "+7 962 880-14-51", ("Renault", "Duster", "К205РС77"), "confirmed", "phone", "ООО «СтройМонтаж»"),
    ("16:00", "podveska", "Ольга Павлова", "+7 999 736-02-84", ("Nissan", "Qashqai", "С617МН77"), "confirmed", "site", None),
    ("17:30", "diagnostika", "Виктор Никитин", "+7 910 245-88-63", ("BMW", "3", "Х330ТК77"), "new", "telegram", None),
    ("18:00", "shinomontazh", "Татьяна Белова", "+7 926 118-70-35", ("Haval", "Jolion", "Р741УМ77"), "new", "site", None),
]

DEMO_TOMORROW = [
    ("09:00", "to", "Роман Киселёв", "+7 903 664-21-18", ("Kia", "Sportage", "А508ЕС77"), "confirmed", "site", None),
    ("10:00", "shod-razval", "Ирина Гусева", "+7 925 302-77-64", ("Skoda", "Karoq", "В190КХ77"), "confirmed", "telegram", None),
    ("11:30", "tormoza", "Максим Фомин", "+7 916 877-30-29", ("Lada", "Granta", "Е672ТВ77"), "new", "site", None),
    ("13:00", "to", "Светлана Крылова", "+7 977 540-12-66", ("Toyota", "RAV4", "М304ОР77"), "new", "telegram", "ООО «ГК Логистик»"),
    ("15:00", "avtoelektrika", "Андрей Громов", "+7 909 228-45-03", ("Ford", "Mondeo", "Н918АВ77"), "new", "phone", None),
    ("17:00", "shinomontazh", "Кирилл Сорокин", "+7 985 770-63-41", ("Hyundai", "Tucson", "О225УК77"), "new", "site", None),
]

FLEETS = [
    ("ООО «ГК Логистик»", "Игорь Белов", "+7 495 120-44-70", 14, 1, "Плановое ТО: 2 машины на этой неделе"),
    ("ООО «СтройМонтаж»", "Анна Кириллова", "+7 495 330-18-22", 8, 2, "Замена резины по графику"),
    ("ИП Сергеев", "Павел Сергеев", "+7 903 552-10-08", 3, 0, "ТО по пробегу, 2 машины"),
]


def connect() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS services (
                slug TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price_from INTEGER,
                duration INTEGER NOT NULL,
                note TEXT,
                sort INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS masters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                post TEXT NOT NULL,
                spec TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                public_id TEXT UNIQUE,
                service_slug TEXT NOT NULL,
                master_id INTEGER,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                duration INTEGER NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                brand TEXT,
                model TEXT,
                plate TEXT,
                company TEXT,
                is_corporate INTEGER DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'new',
                source TEXT NOT NULL DEFAULT 'site',
                estimate INTEGER,
                tg_id INTEGER,
                remind_day INTEGER DEFAULT 0,
                remind_2h INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_bookings_date ON bookings(date);
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id INTEGER,
                kind TEXT NOT NULL,
                channel TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS fleets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                contact TEXT NOT NULL,
                phone TEXT NOT NULL,
                cars INTEGER NOT NULL,
                due INTEGER NOT NULL,
                note TEXT NOT NULL
            );
            """
        )
        if conn.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO services(slug,name,category,price_from,duration,note,sort) VALUES(?,?,?,?,?,?,?)",
                SERVICES,
            )
            conn.executemany("INSERT INTO masters(name,post,spec) VALUES(?,?,?)", MASTERS)
            conn.executemany(
                "INSERT INTO fleets(company,contact,phone,cars,due,note) VALUES(?,?,?,?,?,?)",
                FLEETS,
            )
    ensure_demo_days()


def ensure_demo_days() -> None:
    """Держит демо живым: если на сегодня нет записей — заполняет день."""
    today = date.today()
    with connect() as conn:
        have_today = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE date=?", (today.isoformat(),)
        ).fetchone()[0]
        if have_today:
            return
        for offset, rows in ((0, DEMO_DAY), (1, DEMO_TOMORROW)):
            day = (today + timedelta(days=offset)).isoformat()
            for time_s, slug, name, phone, car, status, source, company in rows:
                service = conn.execute(
                    "SELECT duration, price_from FROM services WHERE slug=?", (slug,)
                ).fetchone()
                master_id = _pick_master(conn, day, slug)
                cur = conn.execute(
                    """INSERT INTO bookings
                       (service_slug,master_id,date,time,duration,name,phone,brand,model,plate,
                        company,is_corporate,status,source,estimate,tg_id,created_at)
                       VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        slug, master_id, day, time_s, service["duration"], name, phone,
                        car[0], car[1], car[2], company, 1 if company else 0,
                        status, source, service["price_from"], None,
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )
                conn.execute(
                    "UPDATE bookings SET public_id=? WHERE id=?",
                    (f"A8-{1000 + cur.lastrowid}", cur.lastrowid),
                )
        _seed_events(conn)


def _seed_events(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT id, public_id, name, status, date, time FROM bookings ORDER BY id LIMIT 4"
    ).fetchall()
    for row in rows:
        conn.execute(
            "INSERT INTO events(booking_id,kind,channel,text,created_at) VALUES(?,?,?,?,?)",
            (
                row["id"], "notify", "telegram",
                f"Клиенту {row['name']} отправлено: запись {row['public_id']} на {row['date']} {row['time']}.",
                datetime.now().isoformat(timespec="seconds"),
            ),
        )


def _pick_master(conn: sqlite3.Connection, day: str, slug: str) -> int:
    rows = conn.execute("SELECT id, spec FROM masters ORDER BY id").fetchall()
    service = conn.execute("SELECT category FROM services WHERE slug=?", (slug,)).fetchone()
    category = service["category"] if service else ""
    preferred = [r["id"] for r in rows if category.lower() in (r["spec"] or "").lower()]
    pool = preferred or [r["id"] for r in rows]
    load = {}
    for master_id in pool:
        load[master_id] = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE date=? AND master_id=?", (day, master_id)
        ).fetchone()[0]
    return min(pool, key=lambda m: (load[m], m))


def _minutes(value: str) -> int:
    hours, minutes = value.split(":")
    return int(hours) * 60 + int(minutes)


def _fmt(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def slots(day: str, slug: str) -> list[dict]:
    service = _service(slug)
    duration = service["duration"] if service else 60
    with connect() as conn:
        rows = conn.execute(
            "SELECT time, duration FROM bookings WHERE date=? AND status!='no_show'", (day,)
        ).fetchall()
    busy = []
    for row in rows:
        start = _minutes(row["time"])
        busy.append((start, start + row["duration"]))
    result = []
    start = OPEN_HOUR * 60
    while start + duration <= CLOSE_HOUR * 60:
        end = start + duration
        used = sum(1 for b_start, b_end in busy if b_start < end and start < b_end)
        result.append({"time": _fmt(start), "available": used < POSTS, "free": max(0, POSTS - used)})
        start += SLOT_MIN
    return result


def _service(slug: str):
    with connect() as conn:
        return conn.execute("SELECT * FROM services WHERE slug=?", (slug,)).fetchone()


def create_booking(payload: dict) -> dict:
    service = _service(payload["service"])
    if not service:
        raise ValueError("Неизвестная услуга")
    day = payload["date"]
    time_s = payload["time"]
    if _minutes(time_s) < OPEN_HOUR * 60 or _minutes(time_s) + service["duration"] > CLOSE_HOUR * 60:
        raise ValueError("Время вне графика работы")
    name = (payload.get("name") or "").strip()
    phone = (payload.get("phone") or "").strip()
    if len(name) < 2:
        raise ValueError("Укажите имя")
    if len("".join(ch for ch in phone if ch.isdigit())) < 10:
        raise ValueError("Укажите телефон")
    with connect() as conn:
        rows = conn.execute(
            "SELECT time, duration FROM bookings WHERE date=? AND status!='no_show'", (day,)
        ).fetchall()
        start = _minutes(time_s)
        end = start + service["duration"]
        clash = sum(
            1 for row in rows
            if _minutes(row["time"]) < end and start < _minutes(row["time"]) + row["duration"]
        )
        if clash >= POSTS:
            raise ValueError("Это время уже занято, выберите другое")
        master_id = _pick_master(conn, day, payload["service"])
        cur = conn.execute(
            """INSERT INTO bookings
               (service_slug,master_id,date,time,duration,name,phone,brand,model,plate,
                company,is_corporate,status,source,estimate,tg_id,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                payload["service"], master_id, day, time_s, service["duration"], name, phone,
                payload.get("brand") or "", payload.get("model") or "", payload.get("plate") or "",
                payload.get("company") or "", 1 if payload.get("company") else 0,
                "new", payload.get("source") or "site", service["price_from"],
                payload.get("tg_id"), datetime.now().isoformat(timespec="seconds"),
            ),
        )
        booking_id = cur.lastrowid
        public_id = f"A8-{1000 + booking_id}"
        conn.execute("UPDATE bookings SET public_id=? WHERE id=?", (public_id, booking_id))
        add_event(
            conn, booking_id, "created", "system",
            f"Новая запись {public_id}: {service['name']} · {day} {time_s} · {name}.",
        )
    return get_booking(booking_id)


def get_booking(booking_id: int) -> dict:
    with connect() as conn:
        row = conn.execute(
            """SELECT b.*, s.name AS service_name, s.price_from, m.name AS master_name, m.post
               FROM bookings b
               LEFT JOIN services s ON s.slug=b.service_slug
               LEFT JOIN masters m ON m.id=b.master_id
               WHERE b.id=?""",
            (booking_id,),
        ).fetchone()
    if not row:
        raise ValueError("Запись не найдена")
    return dict(row)


def list_bookings(day: str) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """SELECT b.*, s.name AS service_name, m.name AS master_name, m.post
               FROM bookings b
               LEFT JOIN services s ON s.slug=b.service_slug
               LEFT JOIN masters m ON m.id=b.master_id
               WHERE b.date=? ORDER BY b.time""",
            (day,),
        ).fetchall()
    return [dict(r) for r in rows]


def set_status(booking_id: int, status: str) -> dict:
    if status not in STATUS_LABELS:
        raise ValueError("Неизвестный статус")
    booking = get_booking(booking_id)
    with connect() as conn:
        conn.execute("UPDATE bookings SET status=? WHERE id=?", (status, booking_id))
        text, channel = status_message(booking, status)
        if booking.get("source") == "max" and channel == "telegram":
            channel = "max"
        if text:
            add_event(conn, booking_id, "notify", channel, text)
        else:
            add_event(conn, booking_id, "status", "system",
                      f"{booking['public_id']}: статус → {STATUS_LABELS[status]}.")
    return get_booking(booking_id)


def status_message(booking: dict, status: str) -> tuple[str | None, str]:
    day = booking["date"]
    time_s = booking["time"]
    car = " ".join(x for x in (booking.get("brand"), booking.get("model")) if x) or "автомобиль"
    if status == "confirmed":
        return (
            f"Автоклуб8: запись {booking['public_id']} подтверждена — {day} в {time_s}, "
            f"{booking['service_name']}. Адрес: Москва, ул. Садовники, 11А.",
            "telegram",
        )
    if status == "in_work":
        end = _fmt(_minutes(time_s) + booking["duration"])
        return (
            f"Автоклуб8: {car} принят в работу. Мастер — {booking['master_name']}. "
            f"Ориентировочная готовность: {end}.",
            "telegram",
        )
    if status == "ready":
        price = f" Стоимость работ — от {booking['estimate']} ₽." if booking.get("estimate") else ""
        return (
            f"Автоклуб8: {car} готов к выдаче.{price} Работаем до 21:00, "
            f"ул. Садовники, 11А.",
            "telegram",
        )
    if status == "done":
        return (
            f"Автоклуб8: спасибо, что выбрали нас. Гарантия на работы — до 180 дней. "
            f"Запись {booking['public_id']} закрыта, чек отправим в этот чат.",
            "telegram",
        )
    if status == "no_show":
        return (None, "system")
    return (None, "system")


def remind(booking_id: int, kind: str) -> dict:
    booking = get_booking(booking_id)
    if kind == "2h":
        text = (
            f"Автоклуб8: напоминаем — сегодня в {booking['time']} у вас {booking['service_name']}, "
            f"{booking['brand']} {booking['model']}. Адрес: ул. Садовники, 11А."
        )
        field = "remind_2h"
    else:
        text = (
            f"Автоклуб8: завтра в {booking['time']} ждём вас на {booking['service_name']}. "
            f"Если планы изменились — ответьте в этот чат, перенесём запись."
        )
        field = "remind_day"
    with connect() as conn:
        conn.execute(f"UPDATE bookings SET {field}=1 WHERE id=?", (booking_id,))
        add_event(conn, booking_id, "reminder", "telegram", text)
    return get_booking(booking_id)


def add_event(conn: sqlite3.Connection, booking_id: int | None, kind: str,
              channel: str, text: str) -> None:
    conn.execute(
        "INSERT INTO events(booking_id,kind,channel,text,created_at) VALUES(?,?,?,?,?)",
        (booking_id, kind, channel, text, datetime.now().isoformat(timespec="seconds")),
    )


def events(limit: int = 30) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            """SELECT e.*, b.public_id FROM events e
               LEFT JOIN bookings b ON b.id=e.booking_id
               ORDER BY e.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def stats(day: str) -> dict:
    bookings = list_bookings(day)
    active = [b for b in bookings if b["status"] != "no_show"]
    occupied = sum(b["duration"] for b in active)
    capacity = POSTS * (CLOSE_HOUR - OPEN_HOUR) * 60
    prices = [b["estimate"] for b in active if b.get("estimate")]
    return {
        "date": day,
        "total": len(bookings),
        "active": len(active),
        "no_show": sum(1 for b in bookings if b["status"] == "no_show"),
        "load": round(occupied / capacity * 100) if capacity else 0,
        "avg_check": round(sum(prices) / len(prices)) if prices else 0,
        "corporate": sum(1 for b in bookings if b["is_corporate"]),
    }


def fleets() -> list[dict]:
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM fleets ORDER BY id")]


def services() -> list[dict]:
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM services ORDER BY sort")]


def masters() -> list[dict]:
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM masters ORDER BY id")]


def ics(booking: dict) -> str:
    day = booking["date"].replace("-", "")
    start = booking["time"].replace(":", "") + "00"
    end_minutes = _minutes(booking["time"]) + booking["duration"]
    end = _fmt(end_minutes).replace(":", "") + "00"
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    title = f"Автоклуб8 — {booking['service_name']}"
    return "\r\n".join([
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Autoclub8//Booking//RU",
        "BEGIN:VEVENT",
        f"UID:{booking['public_id']}@autoclub8.demo",
        f"DTSTAMP:{stamp}",
        f"DTSTART:{day}T{start}",
        f"DTEND:{day}T{end}",
        f"SUMMARY:{title}",
        "LOCATION:Москва, ул. Садовники, 11А",
        f"DESCRIPTION:Запись {booking['public_id']}. Телефон сервиса: 8 (499) 647-89-46",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ])


if __name__ == "__main__":
    init()
    print("db ready:", DB_PATH)
    print("today:", date.today().isoformat(), "bookings:", len(list_bookings(date.today().isoformat())))
