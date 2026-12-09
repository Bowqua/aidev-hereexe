import { attachDirtyGuard, generateIdempotencyKey, submitIdempotentJson } from "../../static/saving/form.js";

function parseExpenseRubles(raw) {
    const trimmed = raw.trim().replace(/\s+/g, "").replace(",", ".");
    if (!trimmed || !/^\d+(?:\.\d{1,2})?$/.test(trimmed)) {
        return { ok: false, error: "Укажите сумму с точностью до копейки" };
    }
    const [whole, frac = ""] = trimmed.split(".");
    const kop = BigInt(whole) * 100n + BigInt(frac.padEnd(2, "0"));
    if (kop < 1n || kop > 1000000000n) {
        return { ok: false, error: "Сумма должна быть больше 0 и не больше 10 000 000 ₽" };
    }
    return { ok: true, value: kop.toString() };
}

const form = document.getElementById("expense-form");
if (form) {
    const cancelBtn = document.getElementById("expense-cancel");
    const submitBtn = document.getElementById("expense-submit");
    const statusBanner = document.getElementById("form-status");
    const dirtyGuard = attachDirtyGuard(form, cancelBtn, form.dataset.cancelUrl || "/trips/");

    let currentKey = generateIdempotencyKey();
    let lastPayloadJson = "";

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        form.querySelectorAll("[data-error-for]").forEach((el) => {
            el.textContent = "";
        });
        statusBanner.hidden = true;

        const parsedAmount = parseExpenseRubles(form.amountRub.value);
        if (!parsedAmount.ok) {
            form.querySelector('[data-error-for="amountKop"]').textContent = parsedAmount.error;
            return;
        }

        const payload = {
            title: form.title.value,
            amountKop: parsedAmount.value,
            category: form.category.value,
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

        if (result.ok) {
            dirtyGuard.clear();
            window.location.assign(form.dataset.cancelUrl || "/trips/");
            return;
        }
        if (result.status === 422 && result.data?.error?.fields) {
            Object.entries(result.data.error.fields).forEach(([field, msg]) => {
                const target = form.querySelector(`[data-error-for="${field}"]`);
                if (target) {
                    target.textContent = msg;
                }
            });
            return;
        }
        statusBanner.hidden = false;
        statusBanner.textContent =
            result.networkError || result.status === 409
                ? "Результат сохранения неизвестен. Повторите запрос"
                : "Не удалось сохранить. Введённые данные сохранены в форме";
    });
}
