# Demo script 5 min — Autoclub8

Run: `.\run.ps1`, `http://127.0.0.1:8030`. `QA` data is demo. Nothing is sent.

1. **Клиент** `.switch-btn[data-view=client]`. `15` services. choose `to`. choose today/`5 Dec`/free `30`. `#car-brand Kia`, `#car-model Rio`, `#car-plate`, `#name`, `#phone`, optional `#corporate #company`. `#submit-booking`. `#done-dialog` `A8-####`. `#done-ics` `/api/bookings/{id}/ics`. `#done-close`.
2. **Admin** `.switch-btn[data-view=admin]`. new booking on board. `kpi=4`. `#prev-day/#next-day/#today-btn`. `[data-status] confirmed`. `[data-status] in_work`. `[data-status] ready`. `[data-status] done`. `[data-skip] no_show`. `[data-remind] kind=day`. `T-24h/T-2h`. `kind=notify`. `kind=reminder`. `channel=telegram/max/system`. `TG/MAX/SYS`. no real send without token.
3. **Bot** `.switch-btn[data-view=bot]`. `#bot-reset`. `[data-bot-action=service]`. `[data-bot-action=date]`. `[data-bot-action=time]`. `#chat-text +7 900 123-45-67`. `#chat-form submit`. name. `[data-bot-action=confirm]`. `source=telegram`. `[data-bot-action=edit]`. `[data-bot-action=restart]`.
4. **MAX** `python max_bot.py` with `MAX_BOT_TOKEN`. `/start`. `/my`. `/today`. `request_contact`. `source=max`. `channel=max`. admin `PATCH status` -> `kind=notify`. `max_webhook.py` + `POST /subscriptions`. no token -> not started.
5. **Close** `QA-REPORT.md`, `CLIENT-PACKAGE.md`. `no sending`. `no payment`. `no SMS`. `no check`. `no CRM`. `no 1С`. `no real notifications`. `no GEKTOR`.
