const STATUS_LABELS = {
    current: "Текущая",
    upcoming: "Предстоящая",
    completed: "Завершённая",
};

function formatRubles(kopStr) {
    if (kopStr === null || kopStr === undefined) {
        return "Бюджет не задан";
    }
    const neg = kopStr.startsWith("-");
    const digits = neg ? kopStr.slice(1) : kopStr;
    const padded = digits.padStart(3, "0");
    const whole = padded.slice(0, -2);
    const frac = padded.slice(-2);
    const grouped = whole.replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0");
    return `${neg ? "−" : ""}${grouped},${frac}\u00a0₽`;
}

function formatDateRu(isoDate) {
    const [y, m, d] = isoDate.split("-");
    return `${d}.${m}.${y}`;
}

const listEl = document.getElementById("trips-list");
const statusEl = document.getElementById("trips-status");
const previewEl = document.getElementById("trip-preview");
const viewerTz = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

async function loadPreview(tripId) {
    previewEl.hidden = false;
    previewEl.textContent = "Загрузка…";
    try {
        const resp = await fetch(`/api/v1/trips/${tripId}?viewerTz=${encodeURIComponent(viewerTz)}`, {
            credentials: "same-origin",
        });
        if (!resp.ok) {
            previewEl.textContent = "Не удалось загрузить краткий просмотр.";
            return;
        }
        const detail = await resp.json();
        previewEl.textContent = "";
        const h2 = document.createElement("h2");
        h2.textContent = detail.title;
        const dates = document.createElement("p");
        dates.textContent = `${formatDateRu(detail.startDate)}–${formatDateRu(detail.endDate)}`;
        const budget = document.createElement("p");
        budget.textContent = `Бюджет: ${formatRubles(detail.budgetKop)} · Расходы: ${formatRubles(detail.spentKop)}`;
        const openLink = document.createElement("a");
        openLink.className = "primary-button";
        openLink.href = `/trips/${detail.id}/`;
        openLink.textContent = "Открыть поездку";
        previewEl.append(h2, dates, budget, openLink);
    } catch {
        previewEl.textContent = "Не удалось загрузить краткий просмотр.";
    }
}

async function loadTrips() {
    if (!listEl || !statusEl) {
        return;
    }
    try {
        const resp = await fetch(`/api/v1/trips?viewerTz=${encodeURIComponent(viewerTz)}`, {
            credentials: "same-origin",
        });
        if (!resp.ok) {
            statusEl.textContent = "Не удалось загрузить список поездок.";
            return;
        }
        const data = await resp.json();
        const trips = data.trips || [];
        if (trips.length === 0) {
            statusEl.textContent = "Поездок пока нет";
            listEl.textContent = "";
            return;
        }
        statusEl.hidden = true;
        listEl.textContent = "";
        for (const trip of trips) {
            const card = document.createElement("article");
            card.className = "trip-card";

            const title = document.createElement("h2");
            const link = document.createElement("a");
            link.href = `/trips/${trip.id}/`;
            link.textContent = trip.title;
            title.appendChild(link);

            const meta = document.createElement("p");
            meta.textContent = `${STATUS_LABELS[trip.status] || trip.status} · ${formatDateRu(trip.startDate)}–${formatDateRu(trip.endDate)}`;

            const money = document.createElement("p");
            money.textContent = `Бюджет: ${formatRubles(trip.budgetKop)} · Расходы: ${formatRubles(trip.spentKop)}`;

            const actions = document.createElement("div");
            actions.className = "trip-card__actions";
            const briefBtn = document.createElement("button");
            briefBtn.type = "button";
            briefBtn.className = "secondary-button";
            briefBtn.textContent = "Кратко";
            briefBtn.addEventListener("click", () => loadPreview(trip.id));

            const openA = document.createElement("a");
            openA.className = "primary-button";
            openA.href = `/trips/${trip.id}/`;
            openA.textContent = "Открыть поездку";

            actions.append(briefBtn, openA);
            card.append(title, meta, money, actions);
            listEl.appendChild(card);
        }
    } catch {
        statusEl.textContent = "Не удалось загрузить список поездок.";
    }
}

loadTrips();
