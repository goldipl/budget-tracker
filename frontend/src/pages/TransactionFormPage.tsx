import type { FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router";

import { getFieldErrors } from "../api/client";
import type { TransactionRequest } from "../api/client";
import { useCategories, useSaveTransaction, useTransaction } from "../api/queries";
import { ErrorList, InputField, SelectField, TextAreaField } from "../components/fields";
import { ErrorMessage, Loading } from "../components/Status";
import { today } from "../lib/format";

/** Dodawanie (/transactions/new) i edycja (/transactions/:id). */
export function TransactionFormPage() {
  const params = useParams();
  const id = params.id === undefined ? undefined : Number(params.id);
  const navigate = useNavigate();
  const transaction = useTransaction(id);
  const categories = useCategories();
  const save = useSaveTransaction();

  const loadingError = categories.error ?? transaction.error;
  if (loadingError) return <ErrorMessage error={loadingError} />;
  if (!categories.data || (id !== undefined && !transaction.data)) return <Loading />;

  const initial = transaction.data;
  const errors = getFieldErrors(save.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = (name: string) => String(form.get(name));
    const body: TransactionRequest = {
      title: text("title"),
      // API oczekuje kropki, a po polsku wpisuje się przecinek
      amount: text("amount").replace(/\s/g, "").replace(",", "."),
      type: text("type") as TransactionRequest["type"],
      category: text("category") ? Number(text("category")) : null,
      date: text("date"),
      description: text("description"),
    };
    save.mutate({ id, body }, { onSuccess: () => navigate("/") });
  }

  // Formularz sam nie sprawdza danych: reguły są w Django, a tu tylko pokazujemy odpowiedź
  return (
    <>
      <h1>{id === undefined ? "Nowa transakcja" : "Edycja transakcji"}</h1>
      <form onSubmit={handleSubmit}>
        <ErrorList errors={errors.non_field_errors} />
        <ErrorMessage error={save.error} />
        <InputField label="Tytuł" name="title" defaultValue={initial?.title} errors={errors.title} />
        <InputField label="Kwota" name="amount" inputMode="decimal" defaultValue={initial?.amount.replace(".", ",")} errors={errors.amount} />
        <SelectField label="Typ" name="type" defaultValue={initial?.type ?? "expense"} errors={errors.type}>
          <option value="income">Przychód</option>
          <option value="expense">Wydatek</option>
        </SelectField>
        <SelectField label="Kategoria" name="category" defaultValue={initial?.category ?? ""} errors={errors.category}>
          <option value="">Bez kategorii</option>
          {categories.data.map((category) => (
            <option key={category.id} value={category.id}>{category.name}</option>
          ))}
        </SelectField>
        <InputField label="Data" name="date" type="date" defaultValue={initial?.date ?? today()} errors={errors.date} />
        <TextAreaField label="Opis" name="description" rows={3} defaultValue={initial?.description} errors={errors.description} />
        <button type="submit" aria-busy={save.isPending} disabled={save.isPending}>Zapisz</button>
        <Link to="/">Anuluj</Link>
      </form>
    </>
  );
}
