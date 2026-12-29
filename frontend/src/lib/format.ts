const money = new Intl.NumberFormat("pl-PL", { style: "currency", currency: "PLN" });

/** Kwoty z API są tekstem. Na liczbę zamieniamy je tylko do wyświetlenia, nie do obliczeń. */
export function formatMoney(amount: string | number) {
  return money.format(Number(amount));
}

/** "2026-01-31" -> "31.01.2026". Bez new Date(), które przez strefę czasową może zmienić dzień. */
export function formatDate(iso: string) {
  return iso.split("-").reverse().join(".");
}

/** "2026-01-01" -> "01.2026" */
export function formatMonth(iso: string) {
  return formatDate(iso).slice(3);
}

/** Dzisiejsza data w strefie użytkownika jako RRRR-MM-DD. */
export function today(now = new Date()) {
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}
