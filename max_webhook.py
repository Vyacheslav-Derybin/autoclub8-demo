"""Production MAX webhook app.

Run behind HTTPS on port 443 with a trusted certificate:
    uvicorn max_webhook:app --host 0.0.0.0 --port 443

Register webhook:
    python max_bot.py --subscribe https://your-domain.com/max/webhook
or call POST /max/subscribe with {"url":"https://your-domain.com/max/webhook"}.

MAX sends X-Max-Bot-Api-Secret when `secret` is set. Since 25.05.2026,
webhook endpoints must be HTTPS with a trusted certificate (self-signed is rejected).
Long Polling (max_bot.py) and webhook cannot be active for one bot at once.
"""
from __future__ import annotations

import hmac
import os
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request

import db
import max_bot

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

max_bot.load_env(os.path.join(BASE_DIR, ".env"))
db.init()

app = FastAPI(title="Автоклуб8 MAX webhook")


def check_secret(received: str | None) -> None:
    secret = os.environ.get("MAX_SECRET", "").strip()
    if not secret:
        return
    if not received or not hmac.compare_digest(received, secret):
        raise HTTPException(status_code=403, detail="bad webhook secret")


@app.get("/max/health")
def health() -> dict[str, bool]:
    return {"ok": True}


@app.post("/max/webhook")
async def max_webhook(
    request: Request,
    x_max_bot_api_secret: str | None = Header(default=None, alias="X-Max-Bot-Api-Secret"),
) -> dict[str, bool]:
    check_secret(x_max_bot_api_secret)
    update: dict[str, Any] = await request.json()
    await max_bot.handle_update(update)
    return {"ok": True}


@app.post("/max/subscribe")
async def subscribe(payload: dict[str, str]) -> dict[str, Any]:
    url = payload.get("url", "").strip()
    if not url.startswith("https://"):
        raise HTTPException(status_code=400, detail="webhook URL must start with https://")
    secret = payload.get("secret") or os.environ.get("MAX_SECRET", "").strip() or None
    return await max_bot.subscribe_webhook(url, secret)
