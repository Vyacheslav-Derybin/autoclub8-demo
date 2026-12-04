/* Автоклуб8 · панель смены: живой дашборд для монитора. */
(() => {
  "use strict";

  const $ = (sel) => document.querySelector(sel);
  const REFRESH_MS = 20000;

  const MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"];
  const WD_FULL = ["воскресенье", "понедельник", "вторник", "среда", "четверг", "пятница", "суббота"];
  const STATUS_LABELS = { new: "записан", confirmed: "подтверждён", in_work: "в работе", ready: "готов", done: "выдан", no_show: "неявка" };
  const SOURCE_LABELS = { site: "сайт", telegram: "tg", phone: "звонок" };

  const state = { day: todayISO(), bookings: [], stats: null, events: [], tomorrow: [] };

  function todayISO() {
    const d = new Date();
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  }

  function fromISO(s) { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); }
  function addDays(s, n) { const d = fromISO(s); d.setDate(d.getDate() + n); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
  function dayLabel(s) { const d = fromISO(s); return `${d.getDate()} ${MONTHS[d.getMonth()]}`; }
  function weekday(s) { return WD_FULL[fromISO(s).getDay()]; }

  function clock() {
    const d = new Date();
    return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:${String(d.getSeconds()).padStart(2, "0")}`;
  }

  function esc(value) {
    return String(value ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function money(n) { return n == null ? "—" : `${new Intl.NumberFormat("ru-RU").format(n)} ₽`; }

  async function api(path) {
    const res = await fetch(path);
    const data = await res.json().catch(() => null);
    if (!res.ok) throw new Error((data && data.detail) || "Сервер не ответил");
    return data;
  }

  /* ── Рендер ─────────────────────────────────────────── */

  function renderDate() {
    $("#day-label").textContent = dayLabel(state.day);
    $("#weekday-label").textContent = weekday(state.day) + (state.day === todayISO() ? " · сегодня" : "");
    $("#today-btn").disabled = state.day === todayISO();
  }

  function renderKpis() {
    const s = state.stats;
    if (!s) return;
    const items = [
      { label: "Записей", value: s.total, sub: `${s.active} активных · ${s.corporate} корпоративных` },
      { label: "Загрузка постов", value: `${s.load}%`, sub: "4 поста · 9:00–21:00" },
      { label: "Средний чек", value: s.avg_check ? money(s.avg_check) : "—", sub: "по прайсу, до работ" },
      { label: "Неявки", value: s.no_show, sub: s.no_show ? "слоты освободились" : "все пришли", copper: true },
    ];
    $("#kpis").innerHTML = items.map((k) => `
      <div class="kpi${k.copper ? " copper" : ""}">
        <div class="kpi-label">${k.label}</div>
        <div class="kpi-value">${esc(String(k.value))}</div>
        <div class="kpi-sub">${esc(k.sub)}</div>
      </div>`).join("");
  }

  function nowMinutes() {
    const d = new Date();
    return d.getHours() * 60 + d.getMinutes();
  }

  function renderTimeline() {
    const box = $("#timeline");
    $("#timeline-count").textContent = `${state.bookings.length} записей`;
    if (!state.bookings.length) {
      box.innerHTML = '<div class="tl-empty">На этот день записей нет</div>';
      return;
    }
    const now = nowMinutes();
    const sorted = [...state.bookings].sort((a, b) => a.time.localeCompare(b.time));
    box.innerHTML = sorted.map((b) => {
      const [hh, mm] = b.time.split(":").map(Number);
      const start = hh * 60 + mm;
      const end = start + (b.duration || 60);
      const isNow = now >= start && now < end;
      const car = [b.brand, b.model].filter(Boolean).join(" ") || "Авто не указано";
      const cl = `status-${b.status === "in_work" ? "in_work" : b.status}`;
      return `
        <div class="tl-row ${isNow ? "is-now" : ""} ${cl}">
          <div class="tl-time">${esc(b.time)}</div>
          <div class="tl-dot"></div>
          <div class="tl-info">
            <span class="tl-car">${esc(car)}</span>
            <span class="tl-service">${esc(b.service_name)}</span>
            <span class="tl-client"><b>${esc(b.name)}</b> · ${esc(b.phone)}</span>
            <span class="tl-master">${esc(b.master_name || "мастер не назначен")} · пост ${esc(b.post || "—")} · ${STATUS_LABELS[b.status] || b.status}</span>
          </div>
        </div>`;
    }).join("");
  }

  function renderNow() {
    const now = nowMinutes();
    let current = null;
    for (const b of state.bookings) {
      const [hh, mm] = b.time.split(":").map(Number);
      const start = hh * 60 + mm;
      const end = start + (b.duration || 60);
      if (now >= start && now < end) { current = b; break; }
    }
    const upcoming = state.bookings
      .filter((b) => {
        const [hh, mm] = b.time.split(":").map(Number);
        return hh * 60 + mm > now;
      })
      .sort((a, b2) => a.time.localeCompare(b2.time))[0];
    let line;
    if (current) {
      const car = [current.brand, current.model].filter(Boolean).join(" ") || "Авто не указано";
      line = `Сейчас: <strong>${esc(car)}</strong> · ${esc(current.service_name)} · ${esc(current.name)}`;
    } else if (upcoming) {
      const [hh, mm] = upcoming.time.split(":").map(Number);
      const mins = hh * 60 + mm - now;
      const car = [upcoming.brand, upcoming.model].filter(Boolean).join(" ") || "Авто не указано";
      line = `До следующей записи <strong>${upcoming.time}</strong> · ${mins} мин · <strong>${esc(car)}</strong>`;
    } else {
      line = `Смена ${state.day === todayISO() ? "завершена" : "записей больше нет"}`;
    }
    $("#now-box").innerHTML = `<div class="now-clock">${clock()}</div><div class="now-line">${line}</div>`;
  }

  function renderFeed() {
    const box = $("#feed");
    const items = state.events.filter((e) => e.kind === "notify" || e.kind === "reminder" || e.kind === "created");
    if (!items.length) {
      box.innerHTML = '<div class="tl-empty">Пока тихо</div>';
      return;
    }
    box.innerHTML = items.slice(0, 14).map((e) => `
      <div class="feed-item">
        <div class="feed-meta">
          <span>${esc((e.created_at || "").slice(11, 16))}${e.public_id ? " · " + esc(e.public_id) : ""}</span>
          <span class="channel${e.channel === "telegram" || e.channel === "max" ? "" : " is-system"}">${e.channel === "telegram" ? "TG" : e.channel === "max" ? "MAX" : "SYS"}</span>
        </div>
        <div class="feed-text">${esc(e.text)}</div>
      </div>`).join("");
  }

  function renderTomorrow() {
    const box = $("#tomorrow");
    $("#tomorrow-count").textContent = `${state.tomorrow.length} записей`;
    if (!state.tomorrow.length) {
      box.innerHTML = '<div class="tl-empty">На завтра записей нет</div>';
      return;
    }
    box.innerHTML = state.tomorrow.slice(0, 6).map((b) => {
      const car = [b.brand, b.model].filter(Boolean).join(" ") || "Авто не указано";
      return `
        <div class="tm-item">
          <span class="tm-time">${esc(b.time)}</span>
          <span class="tm-car">${esc(car)}</span>
          <span class="tm-rest">${esc(b.name)} · ${esc(b.service_name)}</span>
        </div>`;
    }).join("");
  }

  async function load() {
    try {
      const [stats, bookings, events, tomorrow] = await Promise.all([
        api(`/api/stats?day=${state.day}`),
        api(`/api/bookings?day=${state.day}`),
        api("/api/events?limit=30"),
        api(`/api/bookings?day=${addDays(state.day, 1)}`),
      ]);
      state.stats = stats;
      state.bookings = bookings.bookings;
      state.events = events.events;
      state.tomorrow = tomorrow.bookings;
      renderDate();
      renderKpis();
      renderTimeline();
      renderFeed();
      renderTomorrow();
      $("#sync-label").textContent = `обновлено ${clock()}`;
    } catch (err) {
      $("#sync-label").textContent = `ошибка: ${err.message}`;
    }
  }

  /* ── Старт ───────────────────────────────────────────── */

  $("#today-btn").addEventListener("click", () => { state.day = todayISO(); load(); });
  $("#prev-day").addEventListener("click", () => { state.day = addDays(state.day, -1); load(); });
  $("#next-day").addEventListener("click", () => { state.day = addDays(state.day, 1); load(); });

  load();
  setInterval(() => { renderNow(); }, 1000);
  setInterval(load, REFRESH_MS);
})();
