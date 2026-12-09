import { generateIdempotencyKey, getCsrfToken } from "../../static/saving/form.js";

const root = document.getElementById("trip-detail-root");
if (root) {
    const tripId = root.dataset.tripId;
    const viewerTz = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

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

    const detailStatus = document.getElementById("detail-status");

    function showStatusError(msg) {
        if (detailStatus) {
            detailStatus.hidden = false;
            detailStatus.textContent = msg;
        }
    }

    async function sendAction(url, method, payload = null) {
        if (detailStatus) {
            detailStatus.hidden = true;
            detailStatus.textContent = "";
        }
        const key = generateIdempotencyKey();
        try {
            const resp = await fetch(url, {
                method,
                credentials: "same-origin",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": getCsrfToken(),
                    "Idempotency-Key": key,
                },
                body: payload === null ? "" : JSON.stringify(payload),
            });
            if (resp.ok) {
                await loadDetail();
            } else {
                showStatusError("Не удалось выполнить действие. Повторите попытку.");
            }
        } catch {
            showStatusError("Результат сохранения неизвестен. Повторите запрос.");
        }
    }

    function renderPlaces(places) {
        const container = document.getElementById("places-list");
        container.textContent = "";
        if (!places || places.length === 0) {
            const p = document.createElement("p");
            p.textContent = "Мест пока нет";
            container.appendChild(p);
            return;
        }
        places.forEach((place, idx) => {
            const card = document.createElement("article");
            card.className = "trip-card";

            const title = document.createElement("h3");
            title.textContent = place.title;

            const v = place.visit;
            const userDate = v.userStartDate !== place.date ? `${formatDateRu(v.userStartDate)} ` : "";
            const userEnd = v.userEndTime ? `–${v.userEndTime}` : "";
            const localEnd = place.endTime ? `–${place.endTime}` : "";
            const timeP = document.createElement("p");
            timeP.textContent = `${formatDateRu(place.date)} · ${userDate}${v.userStartTime}${userEnd} (${place.startTime}${localEnd}, ${place.timeZone})`;

            card.append(title, timeP);

            if (place.description) {
                const desc = document.createElement("p");
                desc.textContent = place.description;
                card.appendChild(desc);
            }

            for (const w of place.warnings || []) {
                const warn = document.createElement("p");
                warn.className = "form-banner";
                warn.textContent =
                    w.code === "outside_period"
                        ? "Место выходит за даты поездки"
                        : `Посещение пересекается с местом «${w.placeTitle}»`;
                card.appendChild(warn);
            }

            const actions = document.createElement("div");
            actions.className = "trip-card__actions";

            const upBtn = document.createElement("button");
            upBtn.type = "button";
            upBtn.className = "secondary-button";
            upBtn.textContent = "Выше";
            upBtn.disabled = idx === 0;
            upBtn.addEventListener("click", () =>
                sendAction(`/api/v1/trips/${tripId}/places/${place.id}/move`, "POST", { direction: "up" })
            );

            const downBtn = document.createElement("button");
            downBtn.type = "button";
            downBtn.className = "secondary-button";
            downBtn.textContent = "Ниже";
            downBtn.disabled = idx === places.length - 1;
            downBtn.addEventListener("click", () =>
                sendAction(`/api/v1/trips/${tripId}/places/${place.id}/move`, "POST", { direction: "down" })
            );

            const editA = document.createElement("a");
            editA.className = "secondary-button";
            editA.href = `/trips/${tripId}/places/${place.id}/edit/`;
            editA.textContent = "Редактировать";

            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.className = "secondary-button";
            delBtn.textContent = "Удалить";
            delBtn.addEventListener("click", () => {
                if (window.confirm(`Удалить место «${place.title}»?`)) {
                    sendAction(`/api/v1/trips/${tripId}/places/${place.id}`, "DELETE");
                }
            });

            actions.append(upBtn, downBtn, editA, delBtn);
            card.appendChild(actions);
            container.appendChild(card);
        });
    }

    const CATEGORY_LABELS = {
        lodging: "проживание",
        food: "питание",
        transport: "транспорт",
        entertainment: "развлечения",
        other: "другое",
    };

    function renderExpenses(expenses) {
        const container = document.getElementById("expenses-list");
        container.textContent = "";
        if (!expenses || expenses.length === 0) {
            const p = document.createElement("p");
            p.textContent = "Расходов пока нет";
            container.appendChild(p);
            return;
        }
        for (const exp of expenses) {
            const card = document.createElement("article");
            card.className = "trip-card";

            const title = document.createElement("h3");
            title.textContent = exp.title;

            const meta = document.createElement("p");
            meta.textContent = `${CATEGORY_LABELS[exp.category] || exp.category} · ${formatRubles(exp.amountKop)}`;

            const actions = document.createElement("div");
            actions.className = "trip-card__actions";

            const editA = document.createElement("a");
            editA.className = "secondary-button";
            editA.href = `/trips/${tripId}/expenses/${exp.id}/edit/`;
            editA.textContent = "Редактировать";

            const delBtn = document.createElement("button");
            delBtn.type = "button";
            delBtn.className = "secondary-button";
            delBtn.textContent = "Удалить";
            delBtn.addEventListener("click", () => {
                if (window.confirm(`Удалить расход «${exp.title}»?`)) {
                    sendAction(`/api/v1/trips/${tripId}/expenses/${exp.id}`, "DELETE");
                }
            });

            actions.append(editA, delBtn);
            card.append(title, meta, actions);
            container.appendChild(card);
        }
    }

    async function loadDetail() {
        const resp = await fetch(`/api/v1/trips/${tripId}?viewerTz=${encodeURIComponent(viewerTz)}`, {
            credentials: "same-origin",
        });
        if (!resp.ok) {
            return;
        }
        const detail = await resp.json();
        document.getElementById("budget-value").textContent = formatRubles(detail.budgetKop);
        document.getElementById("spent-value").textContent = formatRubles(detail.spentKop);
        document.getElementById("remaining-value").textContent = formatRubles(detail.remainingKop);
        const overBanner = document.getElementById("overbudget-warning");
        if (detail.overKop && detail.overKop !== "0") {
            overBanner.hidden = false;
            overBanner.textContent = `Расходы превышают бюджет на ${formatRubles(detail.overKop)}`;
        } else {
            overBanner.hidden = true;
            overBanner.textContent = "";
        }
        renderPlaces(detail.places);
        renderExpenses(detail.expenses);
    }

    const deleteTripBtn = document.getElementById("delete-trip-btn");
    if (deleteTripBtn) {
        deleteTripBtn.addEventListener("click", async () => {
            const title = document.getElementById("trip-title")?.textContent || "";
            if (!window.confirm(`Удалить поездку «${title}» и все её места и расходы?`)) {
                return;
            }
            try {
                const resp = await fetch(`/api/v1/trips/${tripId}`, {
                    method: "DELETE",
                    credentials: "same-origin",
                    headers: {
                        "X-CSRFToken": getCsrfToken(),
                        "Idempotency-Key": generateIdempotencyKey(),
                    },
                });
                if (resp.ok) {
                    window.location.assign("/trips/");
                } else {
                    showStatusError("Не удалось удалить поездку. Повторите попытку.");
                }
            } catch {
                showStatusError("Результат удаления неизвестен. Повторите запрос.");
            }
        });
    }

    loadDetail();
}
