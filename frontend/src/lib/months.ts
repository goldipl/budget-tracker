import type { Summary } from "../api/client";

export type ChartMonth = Pick<Summary["months"][number], "month" | "income" | "expenses">;

/**
 * Miesiące do wykresu: od najstarszego, najwyżej limit ostatnich.
 * Miesiące bez transakcji dostają zera, bo inaczej styczeń i marzec stałyby obok siebie.
 */
export function fillMonths(months: Summary["months"], limit = 12): ChartMonth[] {
  const byMonth = new Map(months.map((row) => [row.month, row]));
  // Daty RRRR-MM-DD sortują się poprawnie jako zwykły tekst
  const keys = [...byMonth.keys()].sort();
  const last = keys.at(-1);
  const filled: ChartMonth[] = [];
  for (let month = keys[0]; month && last && month <= last; month = nextMonth(month)) {
    filled.push(byMonth.get(month) ?? { month, income: "0", expenses: "0" });
  }
  return filled.slice(-limit);
}

function nextMonth(iso: string) {
  const [year = 0, month = 0] = iso.split("-").map(Number);
  return month === 12
    ? `${year + 1}-01-01`
    : `${year}-${String(month + 1).padStart(2, "0")}-01`;
}
