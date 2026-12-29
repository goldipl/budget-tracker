import type { FormEvent } from "react";
import { Link, useSearchParams } from "react-router";

import { getFieldErrors } from "../api/client";
import type { Transaction } from "../api/client";
import type { TransactionParams } from "../api/queries";
import { useCategories, useDeleteTransaction, useSummary, useTransactions } from "../api/queries";
import { InputField, SelectField } from "../components/fields";
import { ErrorMessage, Loading } from "../components/Status";
import { Totals } from "../components/Totals";
import { formatDate, formatMoney } from "../lib/format";

const PAGE_SIZE = 20; // jak PAGE_SIZE w ustawieniach Django
const FILTERS = ["date_from", "date_to", "category", "type"];

export function TransactionsPage() {
  // Filtry i strona są w adresie, a nie w useState: działa przycisk Wstecz, F5 i zakładki
  const [searchParams, setSearchParams] = useSearchParams();
  const filters = Object.fromEntries(
    FILTERS.flatMap((name) => {
      const value = searchParams.get(name);
      return value ? [[name, value]] : [];
    }),
    // Adres może wpisać użytkownik, więc wartości i tak sprawdza API
  ) as Omit<TransactionParams, "page">;
  const page = Number(searchParams.get("page")) || 1;

  const transactions = useTransactions({ ...filters, page });
  const summary = useSummary(filters);
  const remove = useDeleteTransaction();

  function goToPage(number: number) {
    setSearchParams({ ...(filters as Record<string, string>), page: String(number) });
  }

  function handleDelete(item: Transaction) {
    if (window.confirm(`Czy na pewno usunąć transakcję „${item.title}”?`)) remove.mutate(item.id);
  }

  const pageCount = Math.max(1, Math.ceil((transactions.data?.count ?? 0) / PAGE_SIZE));

  return (
    <>
      <h1>Transakcje</h1>
      {/* key: po zmianie adresu (np. Wstecz) formularz powstaje od nowa z aktualnymi wartościami */}
      <Filters
        key={JSON.stringify(filters)}
        values={filters as Record<string, string>}
        errors={getFieldErrors(transactions.error)}
        onChange={setSearchParams}
      />
      {summary.data && !summary.isError && <Totals summary={summary.data} />}
      <p><Link to="/transactions/new" className="button">Dodaj transakcję</Link></p>
      <ErrorMessage error={transactions.error ?? remove.error} />
      {transactions.isPending && <Loading />}
      {transactions.data && !transactions.isError && (
        <>
          <table aria-busy={transactions.isPlaceholderData}>
            <thead>
              <tr>
                <th>Data</th>
                <th>Tytuł</th>
                <th>Kategoria</th>
                <th className="amount">Kwota</th>
                <th>Akcje</th>
              </tr>
            </thead>
            <tbody>
              {transactions.data.results.map((item) => (
                <tr key={item.id}>
                  <td>{formatDate(item.date)}</td>
                  <td><Link to={`/transactions/${item.id}`}>{item.title}</Link></td>
                  <td>{item.category_name ?? "—"}</td>
                  <td className={`amount ${item.type}`}>
                    {formatMoney(item.type === "expense" ? `-${item.amount}` : item.amount)}
                  </td>
                  <td>
                    <button
                      className="link"
                      aria-label={`Usuń: ${item.title}`}
                      disabled={remove.isPending}
                      onClick={() => handleDelete(item)}
                    >
                      Usuń
                    </button>
                  </td>
                </tr>
              ))}
              {transactions.data.results.length === 0 && (
                <tr><td colSpan={5}>Brak transakcji.</td></tr>
              )}
            </tbody>
          </table>
          {pageCount > 1 && (
            <nav aria-label="Strony">
              <ul><li><button className="link" disabled={page <= 1} onClick={() => goToPage(page - 1)}>← Nowsze</button></li></ul>
              <ul><li>Strona {page} z {pageCount}</li></ul>
              <ul><li><button className="link" disabled={page >= pageCount} onClick={() => goToPage(page + 1)}>Starsze →</button></li></ul>
            </nav>
          )}
        </>
      )}
    </>
  );
}

type FiltersProps = {
  values: Record<string, string>;
  errors: ReturnType<typeof getFieldErrors>;
  onChange: (filters: Record<string, string>) => void;
};

function Filters({ values, errors, onChange }: FiltersProps) {
  const categories = useCategories();
  if (categories.isPending) return <Loading />;
  if (categories.isError) return <ErrorMessage error={categories.error} />;

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    // Puste filtry pomijamy. Brak page oznacza powrót na pierwszą stronę.
    onChange(
      Object.fromEntries(
        FILTERS.map((name) => [name, String(form.get(name))]).filter(([, value]) => value),
      ),
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="grid">
        <InputField label="Od" name="date_from" type="date" defaultValue={values.date_from} errors={errors.date_from} />
        <InputField label="Do" name="date_to" type="date" defaultValue={values.date_to} errors={errors.date_to} />
        <SelectField label="Kategoria" name="category" defaultValue={values.category} errors={errors.category}>
          <option value="">Wszystkie</option>
          {categories.data.map((category) => (
            <option key={category.id} value={category.id}>{category.name}</option>
          ))}
        </SelectField>
        <SelectField label="Typ" name="type" defaultValue={values.type} errors={errors.type}>
          <option value="">Wszystkie</option>
          <option value="income">Przychód</option>
          <option value="expense">Wydatek</option>
        </SelectField>
      </div>
      <button type="submit">Filtruj</button>
      <p><Link to="/">Wyczyść filtry</Link></p>
    </form>
  );
}
