/* Автоклуб8 — демо. Клиент, админка и бот работают с одной базой. */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  const MONTHS = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
  ];
  const WD_FULL = [
    "воскресенье", "понедельник", "вторник", "среда",
    "четверг", "пятница", "суббота",
  ];
  const WD_SHORT = ["вс", "пн", "вт", "ср", "чт", "пт", "сб"];

  const state = {
    view: "client",
    bootstrap: null,
    date: todayISO(),
    adminDate: todayISO(),
    service: null,
    time: null,
    slots: [],
    form: { brand: "", model: "", plate: "", name: "", phone: "+7", company: "" },
    corporate: false,
    lastBooking: null,
    adminBookings: [],
    adminTomorrow: [],
    events: [],
    botStarted: false,
    bot: { step: "idle", service: null, date: null, time: null, phone: "", name: "", busy: false },
    pollTimer: null,
  };

  /* ── Утилиты ─────────────────────────────────────────── */

  function todayISO() {
    return iso(new Date());
  }

  function iso(d) {
    const y = d.getFullYear();
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return `${y}-${m}-${day}`;
  }

  function fromISO(s) {
    const [y, m, d] = s.split("-").map(Number);
    return new Date(y, m - 1, d);
  }

  function addDays(s, n) {
    const d = fromISO(s);
    d.setDate(d.getDate() + n);
    return iso(d);
  }

  function dayLabel(s) {
    const d = fromISO(s);
    return `${d.getDate()} ${MONTHS[d.getMonth()]}`;
  }

  function weekday(s) {
    return WD_FULL[fromISO(s).getDay()];
  }

  function relDay(s) {
    if (s === todayISO()) return "Сегодня";
    if (s === addDays(todayISO(), 1)) return "Завтра";
    const d = fromISO(s);
    return `${WD_SHORT[d.getDay()]}, ${d.getDate()} ${MONTHS[d.getMonth()]}`;
  }

  function money(n) {
    return n == null ? "по запросу" : `${new Intl.NumberFormat("ru-RU").format(n)} ₽`;
  }

  function esc(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function digits(value) {
    return String(value || "").replace(/\D/g, "");
  }

  const CAR_MODELS = {
    "ВАЗ / Lada": ["Granta", "Vesta", "Niva", "Niva Travel", "Priora", "Kalina", "X-Ray", "Largus", "4x4", "Другая модель"],
    "ГАЗ": ["Gazelle", "Gazelle NEXT", "Gazon NEXT", "Sobol", "Valdai", "Volga", "Ural", "Другая модель"],
    "УАЗ": ["Patriot", "Pickup", "Profi", "Hunter", "Buhanka", "Другая модель"],
    "Kia": ["Rio", "Cerato", "K5", "Sportage", "Seltos", "Sorento", "Carnival", "Picanto", "Soul", "Ceed", "Optima", "Mohave", "EV6", "Stinger", "K900", "Другая модель"],
    "Hyundai": ["Solaris", "Elantra", "Sonata", "Tucson", "Santa Fe", "Creta", "Palisade", "Kona", "Accent", "i30", "Staria", "Venue", "Bayon", "IONIQ 5", "Другая модель"],
    "Toyota": ["Camry", "Corolla", "RAV4", "Land Cruiser", "Land Cruiser Prado", "Highlander", "Hilux", "C-HR", "Yaris", "Avensis", "Prius", "Crown", "Avalon", "4Runner", "Fortuner", "Venza", "Supra", "Другая модель"],
    "Lexus": ["RX", "NX", "LX", "GX", "ES", "IS", "LS", "UX", "Ct", "RC", "LC", "Другая модель"],
    "Nissan": ["X-Trail", "Qashqai", "Teana", "Tiida", "Note", "Juke", "Murano", "Pathfinder", "Patrol", "Almera", "Sentra", "Leaf", "Другая модель"],
    "Mazda": ["CX-5", "CX-9", "CX-3", "CX-30", "3", "6", "2", "MX-5", "Другая модель"],
    "Ford": ["Focus", "Mondeo", "Kuga", "Escape", "Fusion", "Fiesta", "Expedition", "Ranger", "F-150", "Bronco", "Edge", "Transit", "Другая модель"],
    "Volkswagen": ["Polo", "Jetta", "Passat", "Tiguan", "Touareg", "Caddy", "Transporter", "Golf", "ID.4", "Multivan", "Teramont", "Другая модель"],
    "Skoda": ["Octavia", "Rapid", "Karoq", "Kodiaq", "Kamiq", "Superb", "Fabia", "Yeti", "Enyaq", "Другая модель"],
    "Renault": ["Logan", "Duster", "Sandero", "Kaptur", "Clio", "Megane", "Scenic", "Kangoo", "Arkana", "Laguna", "Другая модель"],
    "Chevrolet": ["Cruze", "Aveo", "Cobalt", "Lacetti", "Captiva", "Trailblazer", "Tahoe", "Niva", "Spark", "Onix", "Malibu", "Blazer", "Другая модель"],
    "BMW": ["3 Series", "5 Series", "7 Series", "X1", "X3", "X5", "X6", "X7", "M3", "M5", "i4", "iX", "Другая модель"],
    "Mercedes-Benz": ["A-Class", "C-Class", "E-Class", "S-Class", "GLA", "GLC", "GLE", "GLS", "G-Class", "CLA", "CLS", "Sprinter", "Vito", "Другая модель"],
    "Audi": ["A3", "A4", "A6", "A8", "Q3", "Q5", "Q7", "Q8", "e-tron", "TT", "RS", "Другая модель"],
    "Volvo": ["XC40", "XC60", "XC90", "S60", "S90", "V60", "V90", "C40", "EX30", "Другая модель"],
    "Porsche": ["911", "Cayenne", "Macan", "Panamera", "Taycan", "Boxster", "Cayman", "Другая модель"],
    "Tesla": ["Model 3", "Model Y", "Model S", "Model X", "Cybertruck", "Другая модель"],
    "Chery": ["Tiggo 4 Pro", "Tiggo 7 Pro", "Tiggo 8 Pro", "Tiggo 9", "Arrizo 8", "Omoda 5", "Другая модель"],
    "Geely": ["Coolray", "Atlas", "Monjaro", "Okavango", "Emgrand", "Tugella", "Другая модель"],
    "Haval": ["Jolion", "Dargo", "F7", "M6", "H6", "Другая модель"],
    "Great Wall": ["Poer", "Wingle", "Haval", "Tank", "Ora", "Другая модель"],
    "Exeed": ["LX", "TX", "VX", "RX", "Другая модель"],
    "Jetour": ["Dashing", "X70", "X90", "Traveler", "T2", "Другая модель"],
    "MG": ["MG5", "MG4", "MG3", "ZS", "HS", "RX8", "MG7", "Другая модель"],
    "Jaecoo": ["J5", "J7", "J8", "Другая модель"],
    "Omoda": ["Omoda 5", "Omoda C5", "Omoda 7", "Omoda 9", "Другая модель"],
    "Tank": ["300", "500", "700", "800", "Другая модель"],
    "BYD": ["Song", "Han", "Tang", "Qin", "Dolphin", "Seal", "Atto 3", "Han EV", "Другая модель"],
    "Li Auto": ["L7", "L8", "L9", "Другая модель"],
    "NIO": ["ET5", "ET7", "ES6", "ES8", "Другая модель"],
    "Xpeng": ["P5", "P7", "G6", "G9", "Другая модель"],
    "Zeekr": ["001", "009", "X", "Другая модель"],
    "Honda": ["Civic", "Accord", "CR-V", "Pilot", "Fit", "Jazz", "HR-V", "Другая модель"],
    "Mitsubishi": ["Lancer", "Outlander", "Eclipse Cross", "Pajero", "Pajero Sport", "ASX", "L200", "Другая модель"],
    "Subaru": ["Forester", "Outback", "Legacy", "XV", "Impreza", "WRX", "Другая модель"],
    "Suzuki": ["Vitara", "Grand Vitara", "Swift", "Jimny", "S-Cross", "Другая модель"],
    "Opel": ["Astra", "Insignia", "Mokka", "Crossland", "Grandland", "Vivaro", "Другая модель"],
    "Peugeot": ["308", "508", "408", "3008", "5008", "Partner", "Другая модель"],
    "Citroen": ["C4", "C5 Aircross", "Berlingo", "C3", "C3 Aircross", "Другая модель"],
    "Jeep": ["Grand Cherokee", "Cherokee", "Renegade", "Compass", "Wrangler", "Gladiator", "Другая модель"],
    "Land Rover": ["Range Rover", "Range Rover Evoque", "Range Rover Sport", "Discovery", "Defender", "Velar", "Другая модель"],
    "Mini": ["Cooper", "Clubman", "Countryman", "Другая модель"],
    "Alfa Romeo": ["Giulia", "Stelvio", "Tonale", "Giulietta", "Другая модель"],
    "Daewoo": ["Nexia", "Matiz", "Lanos", "Tico", "Другая модель"],
    "Solaris": ["Solaris", "Другая модель"],
    "Datsun": ["on-DO", "mi-DO", "Другая модель"],
    "Другая марка": ["Другая модель"]
  };
  const CAR_BRAND_ORDER = Object.keys(CAR_MODELS);

  function renderCarBrands() {
    const select = $("#car-brand");
    if (!select) return;
    select.innerHTML = '<option value="">Не указана</option>' +
      CAR_BRAND_ORDER.map((brand) => `<option value="${esc(brand)}">${esc(brand)}</option>`).join("");
    const filter = $("#brand-filter");
    if (filter) filter.value = "";
  }

  function applyBrandFilter() {
    const select = $("#car-brand");
    const filter = $("#brand-filter");
    if (!select || !filter) return;
    const q = filter.value.trim().toLowerCase();
    Array.from(select.options).forEach((opt) => {
      opt.hidden = Boolean(q) && opt.value !== "" && !opt.textContent.toLowerCase().includes(q);
    });
    if (q && select.value !== "" && select.options[select.selectedIndex].hidden) {
      select.value = "";
      state.form.brand = "";
      renderCarModels("");
    }
  }

  function renderCarModels(brand) {
    const select = $("#car-model");
    if (!select) return;
    const models = CAR_MODELS[brand] || [];
    select.innerHTML = models.length
      ? '<option value="">Не указана</option>' + models.map((model) => `<option value="${esc(model)}">${esc(model)}</option>`).join("")
      : '<option value="">Не указана</option>';
    select.disabled = !brand;
    select.value = "";
    state.form.model = "";
    updateSummary();
  }

  function formatPhone(value) {
    let digitsOnly = digits(value);
    if (digitsOnly.startsWith("8")) digitsOnly = "7" + digitsOnly.slice(1);
    if (digitsOnly.startsWith("7")) digitsOnly = digitsOnly.slice(1);
    digitsOnly = digitsOnly.slice(0, 10);
    let out = "+7";
    if (digitsOnly.length > 0) out += " " + digitsOnly.slice(0, 3);
    if (digitsOnly.length > 3) out += "-" + digitsOnly.slice(3, 6);
    if (digitsOnly.length > 6) out += "-" + digitsOnly.slice(6, 8);
    if (digitsOnly.length > 8) out += "-" + digitsOnly.slice(8, 10);
    return out;
  }

  function applyPhoneMask(input) {
    if (!input) return;
    const before = input.value;
    const next = formatPhone(before);
    if (before !== next) input.value = next;
  }

  function plural(n, forms) {
    const abs = Math.abs(n) % 100;
    const last = abs % 10;
    if (abs > 10 && abs < 20) return forms[2];
    if (last > 1 && last < 5) return forms[1];
    if (last === 1) return forms[0];
    return forms[2];
  }

  function clock() {
    const d = new Date();
    return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
  }

  async function api(path, options = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
    const data = await res.json().catch(() => null);
    if (!res.ok) throw new Error((data && data.detail) || "Сервер не ответил");
    return data;
  }

  let toastTimer = null;
  function toast(text) {
    const el = $("#toast");
    el.textContent = text;
    el.classList.add("is-on");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("is-on"), 4200);
  }

  /* ── Клиент ──────────────────────────────────────────── */

  function renderServices() {
    const grid = $("#service-grid");
    const services = state.bootstrap.services;
    grid.innerHTML = services
      .map((s) => {
        const selected = state.service && state.service.slug === s.slug;
        return `
          <button class="svc${selected ? " is-selected" : ""}" type="button"
                  data-slug="${esc(s.slug)}" role="listitem"
                  aria-current="${selected ? "true" : "false"}">
            <span class="svc-cat">${esc(s.category)}</span>
            <span class="svc-name">${esc(s.name)}</span>
            <span class="svc-foot">
              <span class="svc-price">${s.price_from == null ? "по запросу" : "от " + money(s.price_from)}</span>
              <span class="svc-dur">${s.duration >= 90 ? (s.duration / 60).toFixed(1).replace(".", ",") + " ч" : s.duration + " мин"}</span>
            </span>
            ${selected ? '<span class="svc-check">✓</span>' : ""}
          </button>`;
      })
      .join("");
  }

  function renderDates() {
    const strip = $("#date-strip");
    const days = [];
    for (let i = 0; i < 7; i += 1) days.push(addDays(todayISO(), i));
    strip.innerHTML = days
      .map((day) => {
        const d = fromISO(day);
        const active = day === state.date;
        const today = day === todayISO();
        return `
          <button class="date-btn${active ? " is-active" : ""}${today ? " is-today" : ""}"
                  type="button" data-date="${day}" aria-pressed="${active ? "true" : "false"}">
            <span class="dow">${WD_SHORT[d.getDay()]}</span>
            <span class="dnum">${d.getDate()}</span>
          </button>`;
      })
      .join("");
  }

  function selectService(slug) {
    const service = state.bootstrap.services.find((s) => s.slug === slug);
    if (!service) return;
    state.service = service;
    state.time = null;
    renderServices();
    updateSummary();
    loadSlots();
    const target = $("#step-2");
    if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  async function loadSlots() {
    const box = $("#slots");
    if (!state.service) {
      box.innerHTML = '<p class="empty-note">Выберите услугу — покажем свободное время на четыре поста.</p>';
      $("#slot-hint").textContent = "сначала выберите услугу";
      return;
    }
    box.innerHTML = '<p class="empty-note">Смотрим свободное время…</p>';
    try {
      const data = await api(`/api/slots?day=${state.date}&service=${encodeURIComponent(state.service.slug)}`);
      state.slots = data.slots;
      renderSlots();
    } catch (err) {
      box.innerHTML = `<p class="empty-note">${esc(err.message)}</p>`;
    }
  }

  function renderSlots() {
    const box = $("#slots");
    if (!state.service) return;
    const groups = [
      { label: "Утро · 9:00–12:00", items: state.slots.filter((s) => s.time < "12:00") },
      { label: "День · 12:00–17:00", items: state.slots.filter((s) => s.time >= "12:00" && s.time < "17:00") },
      { label: "Вечер · 17:00–21:00", items: state.slots.filter((s) => s.time >= "17:00") },
    ];
    const html = groups
      .filter((g) => g.items.length)
      .map((g) => `
        <div class="slot-group">
          <div class="slot-label">${g.label}</div>
          <div class="slot-grid">
            ${g.items.map((s) => {
              const selected = state.time === s.time;
              return `<button class="slot-btn${selected ? " is-selected" : ""}" type="button"
                        data-time="${s.time}" ${s.available ? "" : "disabled"}
                        aria-pressed="${selected ? "true" : "false"}">
                        ${s.time}<small>${s.available ? "свободно " + s.free : "занято"}</small>
                      </button>`;
            }).join("")}
          </div>
        </div>`)
      .join("");
    box.innerHTML = html || '<p class="empty-note">На этот день свободного времени нет. Выберите другую дату.</p>';
    const free = state.slots.filter((s) => s.available).length;
    $("#slot-hint").textContent = free
      ? `${dayLabel(state.date)} · свободно ${free} ${plural(free, ["окно", "окна", "окон"])}`
      : `${dayLabel(state.date)} · всё занято`;
  }

  function updateSummary() {
    $("#sum-service").textContent = state.service ? state.service.name : "не выбрана";
    $("#sum-when").textContent = state.service && state.time
      ? `${dayLabel(state.date)}, ${state.time}`
      : "—";
    const car = [state.form.brand, state.form.model].filter(Boolean).join(" ");
    $("#sum-car").textContent = car || (state.form.plate || "—");
    $("#sum-price").textContent = state.service
      ? (state.service.price_from == null ? "по запросу" : `от ${money(state.service.price_from)}`)
      : "—";
    $("#summary-id").textContent = state.lastBooking ? state.lastBooking.public_id : "черновик";
    updateSubmitState();
  }

  function formValid() {
    return Boolean(
      state.service &&
      state.time &&
      state.form.name.trim().length >= 2 &&
      digits(state.form.phone).length >= 10
    );
  }

  function updateSubmitState() {
    $("#submit-booking").disabled = !formValid();
  }

  function resetClient(keepDate = true) {
    state.service = null;
    state.time = null;
    state.form = { brand: "", model: "", plate: "", name: "", phone: "+7", company: "" };
    state.corporate = false;
    if (!keepDate) state.date = todayISO();
    $("#car-brand").value = "";
    renderCarModels("");
    $("#car-plate").value = "";
    $("#name").value = "";
    $("#phone").value = "+7";
    $("#company").value = "";
    $("#corporate").checked = false;
    $("#corp-fields").hidden = true;
    renderServices();
    renderDates();
    updateSummary();
    loadSlots();
    refreshShift();
  }

  function fillDialog(booking) {
    $("#done-id").textContent = booking.public_id;
    $("#done-text").textContent = `${booking.service_name}, ${dayLabel(booking.date)} в ${booking.time}. Мастер: ${booking.master_name}.`;
    const rows = [
      ["Авто", [booking.brand, booking.model].filter(Boolean).join(" ") || "не указано"],
      ["Госномер", booking.plate || "не указан"],
      ["Адрес", "Москва, ул. Садовники, 11А"],
      ["Стоимость", booking.estimate == null ? "по запросу" : `от ${money(booking.estimate)}`],
    ];
    $("#done-list").innerHTML = rows
      .map(([k, v]) => `<div><dt>${k}</dt><dd>${esc(v)}</dd></div>`)
      .join("");
    $("#done-ics").href = `/api/bookings/${booking.id}/ics`;
  }

  async function submitBooking() {
    if (!formValid()) return;
    const btn = $("#submit-booking");
    const original = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Записываем…";
    try {
      const booking = await api("/api/bookings", {
        method: "POST",
        body: JSON.stringify({
          service: state.service.slug,
          date: state.date,
          time: state.time,
          name: state.form.name.trim(),
          phone: state.form.phone.trim(),
          brand: state.form.brand.trim(),
          model: state.form.model.trim(),
          plate: state.form.plate.trim(),
          company: state.form.company.trim(),
          source: "site",
        }),
      });
      state.lastBooking = booking;
      fillDialog(booking);
      const dialog = $("#done-dialog");
      if (typeof dialog.showModal === "function") dialog.showModal();
      toast(`Запись ${booking.public_id} создана`);
      resetClient(true);
      if (state.adminBookings.length) loadAdmin(true);
    } catch (err) {
      toast(err.message);
    } finally {
      btn.textContent = original;
      updateSubmitState();
    }
  }

  async function refreshShift() {
    try {
      const stats = await api("/api/stats");
      renderShift(stats);
    } catch (err) {
      /* тихо: смена не критична для записи */
    }
  }

  function renderShift(stats) {
    const load = Math.max(0, Math.min(100, stats.load || 0));
    $("#shift-load").textContent = `${load}%`;
    const fill = $("#loadbar-fill");
    fill.style.transform = `scaleX(${load / 100})`;
    const free = Math.max(0, 4 - stats.total);
    $("#shift-note").textContent = `${stats.total} ${plural(stats.total, ["запись", "записи", "записей"])} на сегодня · ${stats.active} в работе или впереди`;
    const masters = state.bootstrap.masters;
    $("#masters").innerHTML = masters
      .map((m) => `<li><span class="post">${esc(m.post.replace("Пост ", "П"))}</span><span class="mname">${esc(m.name)}</span></li>`)
      .join("");
    void free;
  }

  /* ── Админка ─────────────────────────────────────────── */

  async function loadAdmin(silent = false) {
    try {
      const [data, stats, events, tomorrow] = await Promise.all([
        api(`/api/bookings?day=${state.adminDate}`),
        api(`/api/stats?day=${state.adminDate}`),
        api("/api/events?limit=24"),
        api(`/api/bookings?day=${addDays(state.adminDate, 1)}`),
      ]);
      state.adminBookings = data.bookings;
      state.adminTomorrow = tomorrow.bookings;
      state.events = events.events;
      renderAdminHead();
      renderKpis(stats);
      renderBoard(data.bookings);
      renderFeed(events.events);
      renderReminders(tomorrow.bookings);
      renderFleets();
      $("#sync-time").textContent = `обновлено ${clock()}`;
      if (!silent) void 0;
    } catch (err) {
      toast(err.message);
    }
  }

  function renderAdminHead() {
    $("#admin-date-label").textContent = dayLabel(state.adminDate);
    $("#admin-weekday").textContent = weekday(state.adminDate);
  }

  function renderKpis(stats) {
    const items = [
      { label: "Записей", value: stats.total, sub: `${stats.active} активных · ${stats.corporate} корпоративных` },
      { label: "Загрузка постов", value: `${stats.load}%`, sub: "4 поста · 9:00–21:00" },
      { label: "Средний чек", value: stats.avg_check ? money(stats.avg_check) : "—", sub: "по прайсу, до работ" },
      { label: "Неявки", value: stats.no_show, sub: stats.no_show ? "слоты освободились" : "все пришли" },
    ];
    $("#kpis").innerHTML = items
      .map((k) => `
        <div class="kpi">
          <div class="kpi-label">${k.label}</div>
          <div class="kpi-value">${k.value}</div>
          <div class="kpi-sub">${k.sub}</div>
        </div>`)
      .join("");
  }

  const COLUMNS = [
    { status: "new", label: "Записан", next: "confirmed", action: "Подтвердить" },
    { status: "confirmed", label: "Подтверждён", next: "in_work", action: "В работу" },
    { status: "in_work", label: "В работе", next: "ready", action: "Готов" },
    { status: "ready", label: "Готов к выдаче", next: "done", action: "Выдать" },
  ];

  const SOURCE_LABELS = { site: "сайт", telegram: "tg", phone: "звонок" };

  function cardHtml(b) {
    const col = COLUMNS.find((c) => c.status === b.status);
    const car = [b.brand, b.model].filter(Boolean).join(" ") || "Авто не указано";
    const statusColor = `var(--status-${b.status === "in_work" ? "work" : b.status})`;
    return `
      <article class="bcard${b.status === "done" ? " is-done" : ""}" style="--st:${statusColor}">
        <div class="bcard-top">
          <span class="bcard-time">${esc(b.time)}</span>
          <span class="source-tag">${SOURCE_LABELS[b.source] || esc(b.source)}</span>
        </div>
        <div class="bcard-car">${esc(car)}</div>
        ${b.plate ? `<div class="bcard-plate">${esc(b.plate)}</div>` : ""}
        <div class="bcard-service">${esc(b.service_name)}</div>
        <div class="bcard-client">${esc(b.name)} · ${esc(b.phone)}</div>
        ${b.is_corporate && b.company ? `<div class="bcard-client">${esc(b.company)}</div>` : ""}
        <div class="bcard-master">${esc(b.master_name || "мастер не назначен")} · ${esc(b.post || "")}</div>
        ${col ? `
          <div class="bcard-actions">
            <button class="bcard-action" type="button" data-status="${col.next}" data-id="${b.id}">${col.action}</button>
            ${b.status === "new" || b.status === "confirmed"
              ? `<button class="bcard-skip" type="button" data-skip="${b.id}" title="Клиент не приехал">не приехал</button>`
              : ""}
          </div>` : ""}
        <div class="bcard-actions bcard-actions2">
          <button class="bcard-action bcard-card" type="button" data-card="${b.id}">Карточка клиенту</button>
        </div>
      </article>`;
  }

  function renderBoard(bookings) {
    const byStatus = (status) => bookings.filter((b) => b.status === status);
    const html = COLUMNS.map((col) => {
      const items = byStatus(col.status);
      return `
        <section class="board-col">
          <div class="board-head">
            <span class="dot" style="background:var(--status-${col.status === "in_work" ? "work" : col.status})"></span>
            <span class="blabel">${col.label}</span>
            <span class="bcount">${items.length}</span>
          </div>
          <div class="board-cards">
            ${items.map(cardHtml).join("") || '<p class="board-empty">Пусто</p>'}
          </div>
        </section>`;
    }).join("");

    const done = bookings.filter((b) => b.status === "done" || b.status === "no_show");
    const doneHtml = done.length
      ? `<div class="board-done">
           <div class="board-done-head">Выдано и закрыто сегодня · ${done.length}</div>
           <div class="board-done-list">
             ${done.map((b) => `<span class="done-chip${b.status === "no_show" ? " is-miss" : ""}">${b.time} · ${esc([b.brand, b.model].filter(Boolean).join(" ") || b.name)}${b.status === "no_show" ? " · не приехал" : ""}</span>`).join("")}
           </div>
         </div>`
      : "";

    $("#board").innerHTML = html + doneHtml;
  }

  function renderFeed(events) {
    const box = $("#feed");
    const items = events.filter((e) => e.kind === "notify" || e.kind === "reminder" || e.kind === "created");
    if (!items.length) {
      box.innerHTML = '<p class="board-empty">Пока тихо</p>';
      return;
    }
    box.innerHTML = items
      .slice(0, 12)
      .map((e) => `
        <div class="feed-item">
          <div class="feed-meta">
            <span>${esc((e.created_at || "").slice(11, 16))}${e.public_id ? " · " + esc(e.public_id) : ""}</span>
            <span class="channel${e.channel === "telegram" || e.channel === "max" ? "" : " is-system"}">${e.channel === "telegram" ? "TG" : e.channel === "max" ? "MAX" : "SYS"}</span>
          </div>
          <div class="feed-text">${esc(e.text)}</div>
        </div>`)
      .join("");
  }

  function renderReminders(bookings) {
    const box = $("#reminders");
    const items = bookings.filter((b) => (b.status === "new" || b.status === "confirmed") && !b.remind_day);
    $("#remind-count").textContent = items.length ? String(items.length) : "0";
    if (!items.length) {
      box.innerHTML = '<p class="board-empty">Все напоминания на завтра отправлены</p>';
      return;
    }
    box.innerHTML = items
      .slice(0, 6)
      .map((b) => `
        <div class="reminder-item">
          <div class="reminder-info">
            <div class="reminder-name">${esc(b.name)}</div>
            <div class="reminder-meta">${esc(b.time)} · ${esc(b.service_name)}</div>
          </div>
          <button class="remind-btn" type="button" data-remind="${b.id}">Напомнить</button>
        </div>`)
      .join("");
  }

  function renderFleets() {
    const box = $("#fleets");
    if (!state.bootstrap) return;
    box.innerHTML = state.bootstrap.fleets
      .map((f) => `
        <div class="fleet">
          <div class="fleet-name">${esc(f.company)}</div>
          <div class="fleet-meta">${f.cars} ${plural(f.cars, ["авто", "авто", "авто"])} · ${esc(f.contact)} · ${esc(f.phone)}</div>
          <div class="fleet-due">${f.due ? `${f.due} на этой неделе` : "по графику"}</div>
        </div>`)
      .join("");
  }

  function bookingById(id) {
    return [...state.adminBookings, ...(state.adminTomorrow || [])].find((b) => b.id === id) || null;
  }

  function msgText(b, kind) {
    const car = [b.brand, b.model].filter(Boolean).join(" ") || "автомобиль";
    const address = (state.bootstrap && state.bootstrap.company && state.bootstrap.company.address) || "Москва, ул. Садовники, 11А";
    const servicePhone = (state.bootstrap && state.bootstrap.company && state.bootstrap.company.phone) || "8 (499) 647-89-46";
    const [hh, mm] = b.time.split(":").map(Number);
    const endMin = hh * 60 + mm + (b.duration || 60);
    const end = `${String(Math.floor(endMin / 60)).padStart(2, "0")}:${String(endMin % 60).padStart(2, "0")}`;
    const master = b.master_name ? `, мастер ${b.master_name}` : "";
    if (kind === "day") {
      return `Здравствуйте, ${b.name}! Напоминаем: завтра в ${b.time} у вас запись — ${b.service_name}${master}. Авто: ${car}. Адрес: ${address}. Если планы изменились — напишите нам. Автоклуб8, ${servicePhone}`;
    }
    const texts = {
      new: `${b.name}, спасибо за заявку! Мы получили её: ${b.date} в ${b.time} — ${b.service_name}${master}. Авто: ${car}. Подтвердим в ближайшее время. Автоклуб8`,
      confirmed: `${b.name}, здравствуйте! Ваша запись подтверждена: ${b.date} в ${b.time} — ${b.service_name}${master}. Авто: ${car}. Ждём вас по адресу: ${address}. Автоклуб8`,
      in_work: `${b.name}, ваш автомобиль ${car} сейчас в работе: ${b.service_name}${master}. Ориентировочно до ${end}. Сообщим, когда будет готов. Автоклуб8`,
      ready: `${b.name}, автомобиль ${car} готов! Можно забирать: ${address}. Благодарим за ожидание. Автоклуб8`,
      done: `${b.name}, спасибо за визит! Если останутся вопросы — напишите нам. Автоклуб8`,
      no_show: `${b.name}, вы не приехали на запись ${b.date} в ${b.time}. Слот освобождён. Запишем вас заново — напишите нам. Автоклуб8`,
    };
    return texts[kind] || `${b.name}, статус вашей записи ${b.date} в ${b.time} (${b.service_name}) обновлён: ${kind}. Автоклуб8`;
  }

  function showPreview(b, kind) {
    $("#msg-text").textContent = msgText(b, kind);
    $("#msg-time").textContent = clock();
    $("#msg-note").textContent = "Демо: сообщение не отправлено — токен не подключён.";
    $("#msg-dialog").showModal();
  }

  async function changeStatus(id, status) {
    try {
      await api(`/api/bookings/${id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      const messages = {
        confirmed: "Статус подтверждения добавлен",
        in_work: "Статус «в работе» добавлен",
        ready: "Статус «готов к выдаче» добавлен",
        done: "Запись закрыта",
        no_show: "Отмечено: клиент не приехал",
      };
      toast(messages[status] || "Статус обновлён");
      const b = bookingById(id);
      if (b) showPreview(b, status);
      await loadAdmin(true);
      loadBotFeed();
    } catch (err) {
      toast(err.message);
    }
  }

  async function sendReminder(id) {
    try {
      await api(`/api/bookings/${id}/remind`, {
        method: "POST",
        body: JSON.stringify({ kind: "day" }),
      });
      toast("Напоминание добавлено в ленту");
      const b = bookingById(id);
      if (b) showPreview(b, "day");
      await loadAdmin(true);
      loadBotFeed();
    } catch (err) {
      toast(err.message);
    }
  }

  /* ── Бот ─────────────────────────────────────────────── */

  const BOT_SERVICES = ["to", "diagnostika", "shinomontazh", "shod-razval", "tormoza", "podveska"];

  function botSay(text, chips = []) {
    const chat = $("#chat");
    const el = document.createElement("div");
    el.className = "msg";
    el.innerHTML = `${esc(text)}<span class="msg-time">${clock()}</span>`;
    if (chips.length) {
      const kb = document.createElement("div");
      kb.className = "keyboard";
      kb.innerHTML = chips
        .map((c) => `<button class="chip" type="button" data-bot-action="${esc(c.action)}" data-bot-value="${esc(c.value ?? "")}">${esc(c.label)}</button>`)
        .join("");
      el.appendChild(kb);
    }
    chat.appendChild(el);
    chat.scrollTop = chat.scrollHeight;
  }

  function botUser(text) {
    const chat = $("#chat");
    const el = document.createElement("div");
    el.className = "msg is-user";
    el.innerHTML = `${esc(text)}<span class="msg-time">${clock()}</span>`;
    chat.appendChild(el);
    chat.scrollTop = chat.scrollHeight;
  }

  function dateChips() {
    return [0, 1, 2].map((n) => {
      const day = addDays(todayISO(), n);
      return { action: "date", value: day, label: relDay(day) };
    });
  }

  function startBot() {
    const chat = $("#chat");
    chat.innerHTML = "";
    state.bot = { step: "service", service: null, date: null, time: null, phone: "", name: "", busy: false };
    const services = state.bootstrap.services.filter((s) => BOT_SERVICES.includes(s.slug));
    botSay(
      "Здравствуйте! Это Автоклуб8 на Садовниках, 11А.\nЗапишу на сервис за минуту — без звонка. Что нужно сделать?",
      services.map((s) => ({ action: "service", value: s.slug, label: s.name }))
    );
  }

  async function onBotChip(action, value) {
    const bot = state.bot;
    if (bot.busy) return;

    if (action === "restart") {
      startBot();
      return;
    }

    if (action === "service") {
      const service = state.bootstrap.services.find((s) => s.slug === value);
      if (!service) return;
      bot.service = service;
      bot.step = "date";
      botUser(service.name);
      botSay(
        `${service.name} — ${service.price_from == null ? "стоимость по запросу" : "от " + money(service.price_from)}. На когда записать?`,
        dateChips()
      );
      return;
    }

    if (action === "date") {
      bot.date = value;
      bot.step = "slot";
      botUser(relDay(value));
      try {
        const data = await api(`/api/slots?day=${value}&service=${encodeURIComponent(bot.service.slug)}`);
        const free = data.slots.filter((s) => s.available).slice(0, 8);
        if (!free.length) {
          botSay("На этот день свободного времени нет. Выберите другую дату.", dateChips());
          bot.step = "date";
          return;
        }
        botSay(
          `${relDay(value)}. Свободное время:`,
          free.map((s) => ({ action: "time", value: s.time, label: s.time }))
        );
      } catch (err) {
        botSay(err.message, dateChips());
        bot.step = "date";
      }
      return;
    }

    if (action === "time") {
      bot.time = value;
      bot.step = "phone";
      botUser(value);
      botSay(`Записал на ${relDay(bot.date)}, ${value}.\nНапишите номер телефона — пришлю подтверждение.`);
      $("#chat-text").focus();
      return;
    }

    if (action === "confirm") {
      bot.busy = true;
      botUser("Подтвердить");
      try {
        const booking = await api("/api/bookings", {
          method: "POST",
          body: JSON.stringify({
            service: bot.service.slug,
            date: bot.date,
            time: bot.time,
            name: bot.name,
            phone: bot.phone,
            source: "telegram",
          }),
        });
        bot.step = "done";
        botSay(
          `Готово! Запись ${booking.public_id}.\n${booking.service_name}, ${relDay(booking.date)} в ${booking.time}.\nМастер — ${booking.master_name}.\nАдрес: Москва, ул. Садовники, 11А.\n\nНапомню за день и за 2 часа.`,
          [{ action: "restart", value: "", label: "Записать ещё" }]
        );
        toast(`Бот создал запись ${booking.public_id}`);
        refreshShift();
        loadBotFeed();
        if (state.adminBookings.length) loadAdmin(true);
      } catch (err) {
        botSay(`Не получилось: ${err.message}. Попробуйте ещё раз.`, [
          { action: "confirm", value: "", label: "Повторить" },
          { action: "restart", value: "", label: "Начать заново" },
        ]);
      } finally {
        bot.busy = false;
      }
      return;
    }

    if (action === "edit") {
      bot.step = "date";
      botSay("Хорошо, выберите другую дату.", dateChips());
    }
  }

  async function onChatSubmit(event) {
    event.preventDefault();
    const input = $("#chat-text");
    const text = input.value.trim();
    if (!text) return;
    const bot = state.bot;
    input.value = "";

    if (bot.step === "phone") {
      const clean = digits(text);
      if (clean.length < 10) {
        botUser(text);
        botSay("В номере не хватает цифр. Напишите, например: +7 900 123-45-67");
        return;
      }
      bot.phone = text;
      bot.step = "name";
      botUser(text);
      botSay("Как вас зовут? Администратор будет знать, кого встречать.");
      return;
    }

    if (bot.step === "name") {
      if (text.length < 2) {
        botUser(text);
        botSay("Напишите имя — хотя бы пару букв.");
        return;
      }
      bot.name = text;
      bot.step = "confirm";
      botUser(text);
      botSay(
        `Проверьте запись:\n${bot.service.name}\n${relDay(bot.date)} в ${bot.time}\n${bot.phone}\nСтоимость — ${bot.service.price_from == null ? "по запросу" : "от " + money(bot.service.price_from)}`,
        [
          { action: "confirm", value: "", label: "Подтвердить" },
          { action: "edit", value: "", label: "Изменить дату" },
        ]
      );
      return;
    }

    botUser(text);
    botSay("Пользуйтесь кнопками выше — так быстрее. Или нажмите «Сбросить», чтобы начать заново.");
  }

  async function loadBotFeed() {
    try {
      const data = await api("/api/events?limit=40");
      const items = data.events.filter((e) => e.kind === "notify" || e.kind === "reminder");
      const box = $("#bot-feed");
      if (!items.length) {
        box.innerHTML = '<p class="board-empty">Пока нет исходящих</p>';
        return;
      }
      box.innerHTML = items
        .slice(0, 8)
        .map((e) => `
          <div class="feed-item">
            <div class="feed-meta">
              <span>${esc((e.created_at || "").slice(11, 16))}${e.public_id ? " · " + esc(e.public_id) : ""}</span>
              <span class="channel">${e.channel === "max" ? "MAX" : "TG"}</span>
            </div>
            <div class="feed-text">${esc(e.text)}</div>
          </div>`)
        .join("");
    } catch (err) {
      /* лента не критична */
    }
  }

  /* ── Переключение экранов ────────────────────────────── */

  function setView(view) {
    state.view = view;
    $$(".switch-btn").forEach((btn) => {
      const active = btn.dataset.view === view;
      btn.classList.toggle("is-active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });
    $$("[data-view-panel]").forEach((panel) => {
      const active = panel.dataset.viewPanel === view;
      panel.hidden = !active;
      panel.classList.toggle("is-active", active);
    });

    if (view === "admin") loadAdmin();
    if (view === "bot") {
      if (!state.botStarted) {
        state.botStarted = true;
        startBot();
      }
      loadBotFeed();
    }
    window.scrollTo({ top: 0, behavior: "auto" });
  }

  /* ── События ─────────────────────────────────────────── */

  function bindEvents() {
    $$(".switch-btn").forEach((btn) => {
      btn.addEventListener("click", () => setView(btn.dataset.view));
    });

    document.addEventListener("click", (event) => {
      const serviceBtn = event.target.closest("[data-slug]");
      if (serviceBtn) {
        selectService(serviceBtn.dataset.slug);
        return;
      }

      const dateBtn = event.target.closest("[data-date]");
      if (dateBtn) {
        state.date = dateBtn.dataset.date;
        state.time = null;
        renderDates();
        updateSummary();
        loadSlots();
        return;
      }

      const timeBtn = event.target.closest("[data-time]");
      if (timeBtn && !timeBtn.disabled) {
        state.time = timeBtn.dataset.time;
        renderSlots();
        updateSummary();
        $("#step-3").scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }

      const statusBtn = event.target.closest("[data-status]");
      if (statusBtn) {
        changeStatus(Number(statusBtn.dataset.id), statusBtn.dataset.status);
        return;
      }

      const skipBtn = event.target.closest("[data-skip]");
      if (skipBtn) {
        changeStatus(Number(skipBtn.dataset.skip), "no_show");
        return;
      }

      const cardBtn = event.target.closest("[data-card]");
      if (cardBtn) {
        const b = bookingById(Number(cardBtn.dataset.card));
        if (b) showPreview(b, b.status);
        return;
      }

      const remindBtn = event.target.closest("[data-remind]");
      if (remindBtn) {
        sendReminder(Number(remindBtn.dataset.remind));
        return;
      }

      const botChip = event.target.closest("[data-bot-action]");
      if (botChip) {
        onBotChip(botChip.dataset.botAction, botChip.dataset.botValue);
      }
    });

    const brandEl = $("#car-brand");
    brandEl.addEventListener("change", () => {
      const brand = brandEl.value;
      state.form.brand = brand;
      renderCarModels(brand);
      updateSummary();
    });
    const brandFilter = $("#brand-filter");
    if (brandFilter) {
      brandFilter.addEventListener("input", applyBrandFilter);
    }
    const modelEl = $("#car-model");
    modelEl.addEventListener("change", () => {
      state.form.model = modelEl.value;
      updateSummary();
    });
    ["car-plate", "name", "phone", "company"].forEach((id) => {
      const el = document.getElementById(id);
      const onEdit = () => {
        const key = { "car-plate": "plate", name: "name", phone: "phone", company: "company" }[id];
        let value = el.value;
        if (id === "car-plate") {
          value = value.toUpperCase();
          el.value = value;
        }
        if (id === "phone") {
          applyPhoneMask(el);
          value = el.value;
        }
        state.form[key] = value;
        updateSummary();
        updateSubmitState();
      };
      el.addEventListener("input", onEdit);
      el.addEventListener("change", onEdit);
    });

    $("#corporate").addEventListener("change", (event) => {
      state.corporate = event.target.checked;
      $("#corp-fields").hidden = !state.corporate;
      if (!state.corporate) {
        state.form.company = "";
        $("#company").value = "";
      }
    });

    $("#submit-booking").addEventListener("click", submitBooking);

    $("#prev-day").addEventListener("click", () => {
      state.adminDate = addDays(state.adminDate, -1);
      loadAdmin();
    });
    $("#next-day").addEventListener("click", () => {
      state.adminDate = addDays(state.adminDate, 1);
      loadAdmin();
    });
    $("#today-btn").addEventListener("click", () => {
      state.adminDate = todayISO();
      loadAdmin();
    });

    $("#bot-reset").addEventListener("click", startBot);
    $("#chat-form").addEventListener("submit", onChatSubmit);

    const openPanel = $("#open-panel");
    if (openPanel) {
      openPanel.addEventListener("click", () => window.open("/panel", "_blank"));
    }

    const dialog = $("#done-dialog");
    $("#done-close").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener("close", () => {
      state.lastBooking = null;
      updateSummary();
    });

    const msgDialog = $("#msg-dialog");
    $("#msg-close").addEventListener("click", () => msgDialog.close());
    msgDialog.addEventListener("click", (event) => {
      if (event.target === msgDialog) msgDialog.close();
    });
  }

  /* ── Старт ───────────────────────────────────────────── */

  async function init() {
    bindEvents();
    try {
      state.bootstrap = await api("/api/bootstrap");
    } catch (err) {
      toast("Сервер демо не отвечает. Запустите run.ps1");
      return;
    }
    renderCarBrands();
    renderCarModels("");
    applyPhoneMask($("#phone"));
    state.form.phone = $("#phone").value;
    renderServices();
    renderDates();
    updateSummary();
    loadSlots();
    renderShift(state.bootstrap.stats);

    state.pollTimer = setInterval(() => {
      if (state.view === "admin") loadAdmin(true);
      if (state.view === "bot") loadBotFeed();
    }, 12000);
  }

  document.addEventListener("DOMContentLoaded", init);
})();
