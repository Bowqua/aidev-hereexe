import { attachDirtyGuard, generateIdempotencyKey, getCsrfToken, submitIdempotentJson } from "../../static/saving/form.js";

const form = document.getElementById("place-form");
if (form) {
    const cancelBtn = document.getElementById("place-cancel");
    const submitBtn = document.getElementById("place-submit");
    const statusBanner = document.getElementById("form-status");
    const previewBanner = document.getElementById("place-preview-banner");
    const dirtyGuard = attachDirtyGuard(form, cancelBtn, form.dataset.cancelUrl || "/trips/");
    const viewerTz = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";

    let currentKey = generateIdempotencyKey();
    let lastPayloadJson = "";
    let chosenStartOffset = null;
    let chosenEndOffset = null;

    function buildPayload() {
        const payload = {
            title: form.title.value,
            date: form.date.value,
            timeZone: form.timeZone.value,
            startTime: form.startTime.value,
            endTime: form.endTime.value || null,
            description: form.description.value,
        };
        if (chosenStartOffset !== null) {
            payload.startOffsetMinutes = chosenStartOffset;
        }
        if (chosenEndOffset !== null) {
            payload.endOffsetMinutes = chosenEndOffset;
        }
        return payload;
    }

    async function refreshPreview() {
        if (!form.date.value || !form.startTime.value || !form.timeZone.value) {
            return;
        }
        const payload = buildPayload();
        if (form.dataset.placeId) {
            payload.placeId = form.dataset.placeId;
        }
        try {
            const resp = await fetch(
                `${form.dataset.previewUrl}?viewerTz=${encodeURIComponent(viewerTz)}`,
                {
                    method: "POST",
                    credentials: "same-origin",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRFToken": getCsrfToken(),
                    },
                    body: JSON.stringify(payload),
                }
            );
            const data = await resp.json();
            if (!resp.ok) {
                return;
            }
            const v = data.visit;
            const endPart = v.userEndTime ? `–${v.userEndTime}` : "";
            const messages = [`По вашему времени: ${v.userStartDate}, ${v.userStartTime}${endPart} (${v.viewerTz})`];
            for (const w of data.warnings || []) {
                if (w.code === "outside_period") {
                    messages.push("Место выходит за даты поездки");
                } else if (w.code === "overlap") {
                    messages.push(`Посещение пересекается с местом «${w.placeTitle}»`);
                }
            }
            previewBanner.hidden = false;
            previewBanner.textContent = messages.join(" · ");
        } catch {
            // Non-blocking preview
        }
    }

    ["date", "startTime", "endTime", "timeZone"].forEach((name) => {
        form[name].addEventListener("change", () => {
            chosenStartOffset = null;
            chosenEndOffset = null;
            refreshPreview();
        });
    });

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        form.querySelectorAll("[data-error-for]").forEach((el) => {
            el.textContent = "";
        });
        statusBanner.hidden = true;

        const payload = buildPayload();
        const payloadJson = JSON.stringify(payload);
        if (payloadJson !== lastPayloadJson) {
            currentKey = generateIdempotencyKey();
            lastPayloadJson = payloadJson;
        }

        const result = await submitIdempotentJson({
            url: form.dataset.submitUrl,
            method: form.dataset.submitMethod || "POST",
            payload,
            idempotencyKey: currentKey,
            submitButton: submitBtn,
            busyLabel: "Сохраняем…",
            idleLabel: "Сохранить",
        });

        if (result.ok) {
            dirtyGuard.clear();
            window.location.assign(form.dataset.cancelUrl || "/trips/");
            return;
        }

        if (result.status === 422 && result.data && result.data.error) {
            const err = result.data.error;
            if (err.fields) {
                Object.entries(err.fields).forEach(([field, message]) => {
                    const target = form.querySelector(`[data-error-for="${field}"]`);
                    if (target) {
                        target.textContent = message;
                    }
                });
            }
            if (err.code === "time_ambiguous" && err.options) {
                statusBanner.hidden = false;
                statusBanner.textContent = err.message;
                const renderOptions = (containerId, options, onSelect) => {
                    const container = document.getElementById(containerId);
                    if (!container || !Array.isArray(options)) {
                        return;
                    }
                    container.textContent = "";
                    container.hidden = false;
                    for (const opt of options) {
                        const btn = document.createElement("button");
                        btn.type = "button";
                        btn.className = "secondary-button";
                        const sign = opt.offsetMinutes >= 0 ? "+" : "";
                        btn.textContent = opt.userTime
                            ? `${opt.userDate} ${opt.userTime} (UTC${sign}${opt.offsetMinutes / 60})`
                            : `UTC${sign}${opt.offsetMinutes / 60}`;
                        btn.addEventListener("click", () => {
                            onSelect(opt.offsetMinutes);
                            lastPayloadJson = "";
                            refreshPreview();
                        });
                        container.appendChild(btn);
                    }
                };
                if (err.options.startOffsetMinutes) {
                    renderOptions("start-offset-options", err.options.startOffsetMinutes, (val) => {
                        chosenStartOffset = val;
                    });
                }
                if (err.options.endOffsetMinutes) {
                    renderOptions("end-offset-options", err.options.endOffsetMinutes, (val) => {
                        chosenEndOffset = val;
                    });
                }
            }
            return;
        }

        statusBanner.hidden = false;
        statusBanner.textContent =
            result.networkError || result.status === 409
                ? "Результат сохранения неизвестен. Повторите запрос"
                : "Не удалось сохранить. Введённые данные сохранены в форме";
    });
}
