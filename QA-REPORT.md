# QA-REPORT — Autoclub8 demo

Дата: `2026-12-04`. Сервер: `http://127.0.0.1:8030`, только `127.0.0.1`. Ничего не отправлялось клиенту, не публиковалось. `QA`-записи — локальные тестовые данные в `data/demo.db`.

## Проверки, которые выполнены

- `python -m py_compile app.py db.py bot.py max_bot.py max_webhook.py` — OK.
- `python db.py` — DB ready; `15` услуг; `4` мастера; `12` записей сегодня; `22` слота `to`; `POSTS=4`, `9:00-21:00`, шаг `30`.
- `GET /api/health` `200`; `/` `200`; `/static/app.css` `200`; `/static/app.js` `200`.
- `GET /api/bootstrap`; `GET /api/slots?day=&service=`; `POST /api/bookings` `201`; `GET /api/bookings?day=`; `PATCH /api/bookings/{id}/status`; `POST /api/bookings/{id}/remind`; `GET /api/events?limit=`; `GET /api/stats`; `GET /api/bookings/{id}/ics` `text/calendar`.
- `POST /api/bookings` создал `A8-1020`; `confirmed`; `GET /api/events` `kind=notify`; ICS `BEGIN:VCALENDAR`.
- `sloplint` `clean. 0 FAIL, 0 REFLEX, 0 WARN`.
- Lighthouse: `accessibility=1`, `best-practices=1`, `seo=1`, `failures=[]`. Не performance benchmark; Lighthouse не эмулирует устройство.
- Browser `snapshot`, `evaluate`, `console`. `console error=[]`. `document.readyState=complete`. `15` услуг. `4` KPI.
- Горизонтальный скролл: `document.documentElement.scrollWidth <= innerWidth`; `overflow-x: clip`; `bodyScrollWidth <= innerWidth`. `@media max-width: 1120px`, `860px`, `560px`, `prefers-reduced-motion`.
- Mobile artifact: `QA-MOBILE-360.png`, создан системным Edge headless `--window-size=360,800`. `44209` bytes. Модель не поддерживает image input; визуальная проверка скриншота человеком обязательна. `screenshot` in-app не сработал без видимой вкладки.
- `py_compile`, `sloplint`, `Lighthouse`, `scrollWidth`, `console` — не визуальный review. Не заявляем «пиксель-в-пиксель».
- MAX: `py_compile max_bot.py max_webhook.py` OK. Официальный API сверен `dev.max.ru`. Реальный `MAX_BOT_TOKEN`, верифицированный профиль, модерация, HTTPS webhook не проверялись.
- Telegram `bot.py` не запускался с реальным `BOT_TOKEN`; web simulator + `db` `channel='telegram'` проверены. `source='max'` `channel='max'` отдельно от `channel='telegram'`.

## Каждая кнопка

### Глобальные
- `.skip` «К содержанию» -> `#main`; `href`.
- `.switch-btn[data-view=client]` «Клиент» -> `setView(client)`, `aria-pressed`.
- `.switch-btn[data-view=admin]` «Админка» -> `setView(admin)` + `loadAdmin`.
- `.switch-btn[data-view=bot]` «Telegram-бот» -> `setView(bot)` + `startBot` once + `loadBotFeed`.
- `.top-phone` `8 (499) 647-89-46` -> `tel:+74996478946`.

### Клиент
- `.svc[data-slug]` `15` услуг -> `selectService`, `aria-current`, цена `от` / `по запросу`, длительность.
- `.date-btn[data-date]` `7` дат -> `state.date`, `renderDates`, `loadSlots`, сброс времени.
- `.slot-btn[data-time]` -> `state.time`, `aria-pressed`; `disabled` для занятых; `renderSlots`; `scrollIntoView`.
- `#corporate` checkbox -> `#corp-fields`, сохранение `company`, очистка `company` при выключении. Корпоративный автомобиль -> закрывающий пакет.
- `#car-brand`, `#car-model`, `#car-plate`, `#name`, `#phone`, `#company` -> `input`, `state.form`, `updateSummary`, `updateSubmitState`. Госномер -> uppercase.
- `#submit-booking` «Записаться» -> `submitBooking`. `disabled` до `service + time + name>=2 + phone digits>=10`. `POST /api/bookings`, `source=site`. `#done-dialog.showModal`, toast, `resetClient`, `loadAdmin`.
- `#done-ics` «В календарь» -> `/api/bookings/{id}/ics`, ICS `VCALENDAR`, `text/calendar`. Локально, ничего не отправляется.
- `#done-close` «Готово» -> `dialog.close`.
- dialog backdrop click -> close if `event.target===dialog`.
- dialog `close` -> `state.lastBooking=null`, `updateSummary`.

### Админка
- `#prev-day` «Предыдущий день» -> `addDays(-1)`, `loadAdmin`.
- `#next-day` «Следующий день» -> `addDays(+1)`, `loadAdmin`. Проверено `5 декабря`.
- `#today-btn` «Вернуться к сегодня» -> `todayISO()`, `loadAdmin`.
- `[data-status]` `.bcard-action` -> `changeStatus(id,next)`, `PATCH`, `loadAdmin`, `loadBotFeed`.
  - `new -> confirmed` «Подтвердить». Проверено.
  - `confirmed -> in_work` «В работу». Проверено.
  - `in_work -> ready` «Готов». Проверено.
  - `ready -> done` «Выдать». Проверено.
- `[data-skip]` `.bcard-skip` «не приехал» -> `no_show`. Проверено `noShowBooking=no_show`.
- `[data-remind]` `.remind-btn` «Напомнить» -> `sendReminder`, `POST /remind kind=day`, `remind_day=1`, `kind=reminder`, `loadAdmin`, `loadBotFeed`. Проверено.
- `no_show` `app.py` `STATUS_LABELS`, `set_status`, `slots` исключают `no_show`.
- `no_show` `confirmed` -> `(None,system)`, `kind=status`; не `notify`.
- `no_show` `source=max` не пушится.

### Telegram-симулятор / MAX / bot
- `#bot-reset` `↺` «Сбросить диалог» -> `startBot`. Проверено.
- `[data-bot-action=service]` `6` сервисов -> `bot.service`, `bot.step=date`, date chips. Проверено `serviceChips=6`.
- `[data-bot-action=date]` `3` даты -> `bot.date`, `/api/slots`, `time` chips. Проверено.
- `[data-bot-action=time]` -> `bot.time`, `bot.step=phone`, focus `#chat-text`. Проверено.
- `#chat-form` + `#chat-text` + submit -> `onChatSubmit`, `event.preventDefault`. Проверено.
  - `bot.step=phone`: `digits>=10`, `bot.phone`, `bot.step=name`, invalid <10 message.
  - `bot.step=name`: `name.length>=2`, `bot.step=confirm`, summary. invalid message.
- `[data-bot-action=confirm]` «Подтвердить» -> `bot.busy`, `POST /api/bookings source=telegram`, `bot.step=done`, `restart`, `refreshShift`, `loadBotFeed`, `loadAdmin`. Проверено.
- `[data-bot-action=edit]` «Изменить дату» -> `bot.step=date`, date chips. Проверено.
- `[data-bot-action=restart]` «Записать ещё» / «Начать заново» -> `startBot`. Проверено `restartChips=1`.
- Telegram `bot.py` `/start`, `/my`, `/today`, `/cancel` FSM `phone -> name -> confirm`; not run with real token.
- MAX `max_bot.py` `/start`, `/my`, `/today`, `/cancel`, `bot_started`, `message_created`, `message_callback`, `request_contact`, `callback`, `source=max`, `POST /messages`, `POST /answers`, `GET /updates`, `POST /subscriptions`. `max_webhook.py` `X-Max-Bot-Api-Secret`. Not run with real token.
- `renderFeed` `TG` / `MAX` / `SYS`. `bot-feed` `TG` / `MAX`. `kind=notify/reminder/created`.
- `changeStatus` toasts do not claim real delivery. `db.status_message` `channel` `telegram` or `max`; real push requires token + bot running.

## Что реально работает, а что не входит
- Работает локально: `POST/GET/PATCH` API, SQLite, три экрана, `15` услуг, `4` поста, свободные слоты, overlap check, `no_show`, `kind=notify`, `kind=reminder`, ICS, `channel=max`, `channel=telegram`.
- `db.init()` tops-up today if no bookings. `PUBLIC_ID A8-####`. `estimate=price_from`. `POSTS=4`.
- Не работает без ключей: реальная доставка Telegram, реальная доставка MAX, `ADMIN_CHAT_ID`, `MAX_ADMIN_ID`, HTTPS webhook, `@BotFather`, MAX moderation.
- Не входит: оплата, SMS, реальная отправка чека, 1С/CRM, реальная корпоративная авторизация, production `max_sessions` persistence. MAX FSM `STATES` in-memory; production `max_sessions` SQLite/Redis.
- Не выдаётся за факты компании: мастера, посты, распределение смены, QA-клиенты, QA-брони, корпоративные парки, загрузка, средний чек, `remind_day`, `remind_2h`, `tg_id`, `no_show`. Всё `демо`.
- Не отправлялось никуда. `QA-MOBILE-360.png` локальный артефакт. `data/demo.db` можно удалить и пересоздать.

## Исправлено перед клиентом
- `aria-pressed` на `.svc` -> `aria-current`; `role=listitem`.
- contrast `--ink-3` `#7b8982` -> `#4c5c54`; `.brand-mark` `--brand` -> `--brand-deep`. Lighthouse `0.92` -> `1`.
- `overflow-x`, `:focus-visible`, `:active`, `:disabled`, reduced motion; Hallmark stamp.
- `app.js` `done-title` -> `done-id`.
- false claims `отправлено клиенту в Telegram`, `чек отправлен`, `Напоминание отправлено клиенту` -> `добавлено` / `добавлено в ленту`.
- `renderFeed` / `bot-feed` `MAX`.
- `db.set_status` `source=max` -> `channel=max`, not `channel=telegram`.
- `<br>` `<h1>` no `—` in copy; `—` placeholders removed from HTML; no `·`, no `→`, no arrow; no eyebrow; no `:8000`; `<title>` no dash; no fake `ready`.
- `app.js` still contains generated copy `—`, `·`, `…`, `✓`, `✔`, `×`, `↺`, `9:00–21:00`. `sloplint` checks HTML only. This is a remaining polish item, not a runtime blocker. `app.js` no fake data; `QA` not in seed.
