const form = document.querySelector("[data-auth-form]");

if (form) {
    const submit = form.querySelector('button[type="submit"]');
    const initialLabel = submit.textContent;
    const message = form.querySelector("[data-form-error]");
    const fieldMessages = form.querySelectorAll("[data-field-error]");

    function showMessage(text) {
        message.hidden = false;
        message.textContent = text;
    }

    function showFieldErrors(fields) {
        let firstError;
        for (const fieldMessage of fieldMessages) {
            const name = fieldMessage.dataset.fieldError;
            if (fields[name]) {
                const input = form.elements.namedItem(name);
                input.setAttribute("aria-invalid", "true");
                fieldMessage.hidden = false;
                fieldMessage.textContent = fields[name];
                firstError ??= input;
            }
        }
        firstError?.focus();
    }

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (submit.disabled) {
            return;
        }

        message.hidden = true;
        for (const fieldMessage of fieldMessages) {
            fieldMessage.hidden = true;
            form.elements.namedItem(fieldMessage.dataset.fieldError).removeAttribute("aria-invalid");
        }

        const values = new FormData(form);
        const csrfToken = values.get("csrfmiddlewaretoken");
        values.delete("csrfmiddlewaretoken");
        let resultLabel = initialLabel;
        submit.disabled = true;
        submit.textContent = form.dataset.pending;
        try {
            const response = await fetch(form.action, {
                method: "POST",
                headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
                body: JSON.stringify(Object.fromEntries(values)),
            });
            if (response.ok) {
                window.location.assign(form.dataset.success);
            } else if (response.status === 401 || response.status === 422) {
                const { error } = await response.json();
                if (error.fields) {
                    showFieldErrors(error.fields);
                } else {
                    showMessage(error.message);
                }
            } else {
                showMessage(form.dataset.failure);
                resultLabel = "Повторить";
            }
        } catch {
            showMessage(form.dataset.failure);
            resultLabel = "Повторить";
        } finally {
            submit.disabled = false;
            submit.textContent = resultLabel;
        }
    });
}
