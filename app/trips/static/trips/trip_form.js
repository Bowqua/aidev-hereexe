import { attachDirtyGuard, generateIdempotencyKey, submitIdempotentJson } from "../../static/saving/form.js";

export function parseRublesToKopecks(raw) {
    const trimmed = raw.trim().replace(/\s+/g, "").replace(",", ".");
    if (!trimmed) {
        return { ok: true, value: null };
    }
    if (!/^\d+(?:\.\d{1,2})?$/.test(trimmed)) {
        return { ok: false, error: "Бюджет должен быть неотрицательным числом с точностью до копейки" };
    }
    const [whole, frac = ""] = trimmed.split(".");
    const kopecks = BigInt(whole) * 100n + BigInt(frac.padEnd(2, "0"));
    return { ok: true, value: kopecks.toString() };
}

const form = document.getElementById("trip-form");
if (form) {
    const cancelBtn = document.getElementById("trip-cancel");
    const submitBtn = document.getElementById("trip-submit");
    const statusBanner = document.getElementById("form-status");
    const dirtyGuard = attachDirtyGuard(form, cancelBtn, form.dataset.cancelUrl || "/trips/");

    let currentKey = generateIdempotencyKey();
    let lastPayloadJson = "";

    const clearErrors = () => {
        form.querySelectorAll("[data-error-for]").forEach((el) => {
            el.textContent = "";
        });
        statusBanner.hidden = true;
        statusBanner.textContent = "";
    };

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        clearErrors();

        const budgetParsed = parseRublesToKopecks(form.budgetRub.value);
        if (!budgetParsed.ok) {
            form.querySelector('[data-error-for="budgetKop"]').textContent = budgetParsed.error;
            return;
        }

        const payload = {
            title: form.title.value,
            startDate: form.startDate.value,
            endDate: form.endDate.value,
            description: form.description.value,
            budgetKop: budgetParsed.value,
        };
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

        if (result.ok && result.data && result.data.id) {
            dirtyGuard.clear();
            window.location.assign(`/trips/${result.data.id}/`);
            return;
        }

        if (result.status === 422 && result.data && result.data.error && result.data.error.fields) {
            Object.entries(result.data.error.fields).forEach(([field, message]) => {
                const target = form.querySelector(`[data-error-for="${field}"]`);
                if (target) {
                    target.textContent = message;
                }
            });
            return;
        }

        statusBanner.hidden = false;
        if (result.networkError || result.status === 409) {
            statusBanner.textContent = "Результат сохранения неизвестен. Повторите запрос";
            submitBtn.textContent = "Повторить";
        } else {
            statusBanner.textContent = "Не удалось сохранить. Введённые данные сохранены в форме";
        }
    });
}
