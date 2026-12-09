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
        document.getElementById("remaining-value").textContent =
            detail.remainingKop === null ? "—" : formatRubles(detail.remainingKop);
    }

    loadDetail();
}
