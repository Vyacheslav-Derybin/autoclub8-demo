# Автоклуб8 — пакет публичного деплоя

Статус: локальное приложение работает на `http://127.0.0.1:8030`; в этой сессии публичный URL не создавался. Для настоящего публичного деплоя нужны свой VPS/домен, TLS-сертификат и доступ к хостингу. Vercel/serverless не подходит под этот FastAPI + SQLite backend.

## Вариант 1: Docker Compose на VPS

```bash
cd /opt/autoclub8-demo
cp .env.example .env
# заполнить только на сервере: BOT_TOKEN, ADMIN_CHAT_ID, MAX_BOT_TOKEN, MAX_ADMIN_ID, MAX_SECRET
sudo docker compose up -d --build
curl -s http://127.0.0.1:8080/api/health
```

- Приложение слушает `0.0.0.0:8030` внутри контейнера.
- nginx слушает `8080:80`, проксирует всё в `autoclub8:8030`.
- SQLite лежит в volume `autoclub8-data`; делать backup `data/demo.db`.
- `.env`, `data/`, `__pycache__`, `*.db` не коммитить и не класть в Docker build context.

Публичное демо под доменом:

1. Домен → A-запись на IP VPS.
2. Поставить reverse proxy на `127.0.0.1:8080` или открыть `8080`, но лучше `127.0.0.1:8080:80`.
3. TLS через `certbot --nginx` или Caddy; публичный доступ только по HTTPS.
4. Ограничить admin API, добавить auth, rate limits, CSP; в текущем приложении admin без auth не выставлять публично без защиты.

## Вариант 2: systemd на VPS без Docker

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nginx
sudo mkdir -p /opt/autoclub8-demo/data
sudo chown -R www-data:www-data /opt/autoclub8-demo/data
# скопировать файлы проекта в /opt/autoclub8-demo
cd /opt/autoclub8-demo
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
sudo cp deploy/autoclub8.service /etc/systemd/system/autoclub8.service
sudo systemctl daemon-reload
sudo systemctl enable --now autoclub8
curl -s http://127.0.0.1:8030/api/health
```

nginx на хосте проксирует `http://127.0.0.1:8030`; шаблон `deploy/nginx.conf` рассчитан на Docker network `autoclub8`, для хоста заменить `proxy_pass` на `http://127.0.0.1:8030`.

## Telegram / MAX

Отдельно от веб-приложения, на той же SQLite-базе:

- Telegram: `BOT_TOKEN`, `ADMIN_CHAT_ID`, `python bot.py`.
- MAX production: `MAX_BOT_TOKEN`, `MAX_ADMIN_ID`, `MAX_SECRET`, `MAX_API_BASE`, `uvicorn max_webhook:app --host 127.0.0.1 --port 8040`.
- MAX webhook публично: `https://your-domain.com/max/webhook`, только HTTPS 443, зарегистрировать `POST /subscriptions`.
- Long Polling `python max_bot.py` и webhook `max_webhook.py` для одного бота одновременно не использовать.
- Без токенов и бот-процессов реальная доставка Telegram/MAX не работает; ничего не отправлять без подтверждения оператора.

## Что ещё не production

- admin auth, rate limiting, CSP, backups, monitoring, TLS;
- `STATES` в `max_bot.py` в памяти; для production — `max_sessions` в SQLite/Redis;
- payments, SMS, checks, CRM, 1C, multi-tenant auth не добавлены.
