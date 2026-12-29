import type { Summary } from "../api/client";
import { formatMoney } from "../lib/format";

export function Totals({ summary }: { summary: Summary }) {
  return (
    <div className="grid">
      <article>Przychody<br /><strong className="income">{formatMoney(summary.income)}</strong></article>
      <article>Wydatki<br /><strong className="expense">{formatMoney(summary.expenses)}</strong></article>
      <article>Saldo<br /><strong className={signClass(summary.balance)}>{formatMoney(summary.balance)}</strong></article>
    </div>
  );
}

export function signClass(amount: string) {
  return amount.startsWith("-") ? "expense" : "income";
}
