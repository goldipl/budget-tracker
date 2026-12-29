import { useSummary } from "../api/queries";
import { Charts } from "../components/Charts";
import { ErrorMessage, Loading } from "../components/Status";
import { Totals, signClass } from "../components/Totals";
import { formatMoney, formatMonth } from "../lib/format";

// Eksport domyślny, bo tego wymaga React.lazy (patrz routes.tsx)
export default function SummaryPage() {
  const summary = useSummary();
  if (summary.isPending) return <Loading />;
  if (summary.isError) return <ErrorMessage error={summary.error} />;
  const { months, categories } = summary.data;

  return (
    <>
      <h1>Podsumowanie</h1>
      <Totals summary={summary.data} />
      {months.length === 0 && <p>Brak transakcji.</p>}
      {months.length > 0 && (
        <>
          <Charts summary={summary.data} />
          <h2>Miesiące</h2>
          <table>
            <thead>
              <tr>
                <th>Miesiąc</th>
                <th className="amount">Przychody</th>
                <th className="amount">Wydatki</th>
                <th className="amount">Saldo</th>
              </tr>
            </thead>
            <tbody>
              {months.map((row) => (
                <tr key={row.month}>
                  <td>{formatMonth(row.month)}</td>
                  <td className="amount income">{formatMoney(row.income)}</td>
                  <td className="amount expense">{formatMoney(row.expenses)}</td>
                  <td className={`amount ${signClass(row.balance)}`}>{formatMoney(row.balance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
      {categories.length > 0 && (
        <>
          <h2>Kategorie</h2>
          <table>
            <thead>
              <tr>
                <th>Kategoria</th>
                <th className="amount">Wydatki</th>
              </tr>
            </thead>
            <tbody>
              {categories.map((row) => (
                <tr key={row.name}>
                  <td>{row.name}</td>
                  <td className="amount">{formatMoney(row.total)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </>
  );
}
