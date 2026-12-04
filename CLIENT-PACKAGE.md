# Автоклуб8 — полный клиентский комплект

Рабочий локальный демо-прототип, не статическая картинка. Ничего не отправляется и не публикуется. `QA`-брони — тестовые данные; удалить `data\demo.db` и запустить `python db.py`.

## Демо
- `http://127.0.0.1:8030`
- `http://127.0.0.1:8030/panel` — живая панель смены для монитора (KPI, расписание дня, «сейчас», лента, завтра, автообновление 20 с)
- `.\run.ps1`
- `python -m uvicorn app:app --host 127.0.0.1 --port 8030`
- `http://127.0.0.1:8030/api/health`
- `http://127.0.0.1:8030/api/bootstrap`
- `http://127.0.0.1:8030/api/stats`
- `http://127.0.0.1:8030/api/events`
- `http://127.0.0.1:8030/api/bookings/{id}/ics`
- `http://127.0.0.1:8030/api/bookings/{id}/status` `PATCH`
- `http://127.0.0.1:8030/api/bookings/{id}/remind` `POST`
- `http://127.0.0.1:8030/api/slots?day=YYYY-MM-DD&service=to`

## Три экрана
1. **Клиент** `15` услуг, цены `от`, `4` поста, `9:00-21:00`, `30`, `3` дня + `7`, `POSTS=4`, `phone>=10`, `name>=2`, `company`, `source=site`, `ICS`, `done-dialog`.
2. **Админка** `day`, `kpi`, `new/confirmed/in_work/ready/done`, `no_show`, `data-status`, `data-skip`, `data-remind`, `kind=notify`, `kind=reminder`, `kind=created`, `channel=telegram/max`, `TG/MAX/SYS`, `T-24h`, `T-2h`, `4` поста, `load`, `avg_check`, `corporate`, `fleets`.
3. **Telegram-бот** `source=telegram`, `/start`, `/my`, `/today`, `/cancel`, `phone`, `name`, `confirm`, `edit`, `restart`, `BOT_TOKEN`, `ADMIN_CHAT_ID`, `MAX`.
5. **Панель смены** `/panel` live: `stats`, `bookings`, `events`, `tomorrow`, автообновление 20 с; в шапке приложения кнопка «Панель» рядом с админкой открывает её в новой вкладке; кнопка «Карточка клиенту» + демо-превью сообщения при смене статуса/напоминании (`msg-dialog`, без реальной отправки).
4. **MAX** `max_bot.py`, `max_webhook.py`, `source=max`, `channel=max`, `tg_id`, `MAX_BOT_TOKEN`, `MAX_ADMIN_ID`, `MAX_SECRET`, `MAX_API_BASE`, `https://platform-api2.max.ru`, `X-Max-Bot-Api-Secret`, `HTTPS`, `POST /subscriptions`, `POST /messages`, `POST /answers`, `GET /updates`.

## Admin kit
- `new` -> `confirmed` -> `in_work` -> `ready` -> `done`
- `no_show` `data-skip`, `no_show` excluded from `slots`
- `data-remind` `kind=day`, `remind_day`, `remind_2h`, `kind=reminder`, `T-24h`, `T-2h`
- `notify` `confirmed`, `in_work`, `ready`, `done`
- `notify` `no_show` = none; `kind=status`
- `notify` no real send without token + bot process
- `channel=telegram`, `channel=max`, `channel=system`, `kind=created`
- `events`, `feed`, `bot-feed`, `reminders`, `stats`, `fleets`, `done-chip`, `board-done`
- `no payment`, `no SMS`, `no check`, `no 1С/CRM`, `no real corporate auth`, `no production MAX FSM persistence`

## Артефакты
- `app.py`, `db.py`, `bot.py`, `max_bot.py`, `max_webhook.py`
- `static/index.html`, `app.css`, `app.js`
- `run.ps1`, `requirements.txt`, `.env.example`, `README.md`
- `data/demo.db`, `QA-MOBILE-360.png`, `QA-REPORT.md`, `CLIENT-PACKAGE.md`, `DEMO-SCRIPT.md`
- `C:\SuperAgent\leads\autoclub8-outreach.md`

## Факты и демо
**V `autoclub8.ru` `04.12.2026`:** `Автоклуб8`, `ООО «ПК ПИК»`, `ИНН 7727708695`, `ОГРН 1107746023571`, `21.01.2010`, `ОКВЭД 45.2`, `Михеев Андрей Владимирович`, `8 (499) 647-89-46`, `masteraclub8@yandex.ru`, `Telegram/VK`, `Москва ул. Садовники 11А м. Коломенская`, `9:00-21:00`, `4,7`, `180`, `2010`, `ТО от 4000`, `диагностика от 500`, `шиномонтаж от 2400`, `сход-развал от 2800`, `хранение шин от 3600`, `АКПП/двигатель по запросу`.
**V `dev.max.ru` `04.12.2026`:** `platform-api2.max.ru`, `Authorization`, `POST /messages`, `GET /updates`, `POST /answers`, `POST /subscriptions`, `X-Max-Bot-Api-Secret`, `HTTPS 443`, `MAX_BOT_TOKEN`, `business.max.ru`, moderation.
**демо:** `A8`, `A8-####`, `4 мастера`, `4 поста`, `посты`, `мастер`, `QA`, `A8-1020`, `QA NoShow`, `QA in_work`, `QA ready`, `QA done`, `source=site`, `source=telegram`, `source=max`, `tg_id`, `remind_day`, `remind_2h`, `estimate`, `load`, `avg_check`, `corporate`, `fleets`, `kind=notify`, `kind=reminder`, `kind=created`, `no_show`, `no payment`, `no check`, `no CRM`.
**U:** `MAX_BOT_TOKEN`, `BOT_TOKEN`, `ADMIN_CHAT_ID`, `MAX_ADMIN_ID`, `MAX_SECRET`, HTTPS webhook, real delivery, payment, 1С/CRM, `max_sessions`, production.
**not promised:** `no payment`, `no SMS`, `no check`, `no CRM`, `no real send`, `no fake delivery`, `no no_show claim`, `no invented facts`.

## Ограничения
- `QA-REPORT.md`: `screenshot` in-app `operation_failed`; `read` image `Cannot read ... model does not support image input`; `sloplint` not visual; Lighthouse not performance; mobile `QA-MOBILE-360.png` needs human review. `scrollWidth<=innerWidth` measured.
- `app.js` generated `—`, `·`, `…`, `✓`, `✔`, `×`, `↺`, `9:00–21:00`; not `sloplint`. Polish if strict `hallmark`.
- MAX `STATES` in-memory; production `max_sessions`.
- not production-ready: no payment, SMS, check, CRM, 1С, `HTTPS`, `secrets`, backups, multi-tenant, auth, rate limit production, `CSP`.
- no sending; no `.env`; no secrets; `.env.example`; `.gitignore`.
- `no GEKTOR`; `127.0.0.1:8030`; `8787/8790`.
