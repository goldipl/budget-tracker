import { useState } from "react";
import type { FormEvent } from "react";

import { getFieldErrors } from "../api/client";
import type { Category } from "../api/client";
import { useCategories, useDeleteCategory, useSaveCategory } from "../api/queries";
import { InputField } from "../components/fields";
import { ErrorMessage, Loading } from "../components/Status";

export function CategoriesPage() {
  const categories = useCategories();
  const remove = useDeleteCategory();
  const [editedId, setEditedId] = useState<number>();

  function handleDelete(category: Category) {
    const question = `Czy na pewno usunąć kategorię „${category.name}”? Jej transakcje zostaną bez kategorii, a budżet zniknie.`;
    if (window.confirm(question)) remove.mutate(category.id);
  }

  return (
    <>
      <h1>Kategorie</h1>
      <CategoryForm label="Nowa kategoria" button="Dodaj" />
      <ErrorMessage error={categories.error ?? remove.error} />
      {categories.isPending && <Loading />}
      {categories.data?.length === 0 && <p>Brak kategorii.</p>}
      {categories.data?.map((category) => (
        <article key={category.id}>
          {editedId === category.id ? (
            <CategoryForm label="Nazwa" button="Zapisz" category={category} onDone={() => setEditedId(undefined)} />
          ) : (
            <div className="row">
              <span>{category.name}</span>
              <span>
                <button className="link" aria-label={`Edytuj: ${category.name}`} onClick={() => setEditedId(category.id)}>Edytuj</button>
                {" · "}
                <button className="link" aria-label={`Usuń: ${category.name}`} disabled={remove.isPending} onClick={() => handleDelete(category)}>Usuń</button>
              </span>
            </div>
          )}
        </article>
      ))}
    </>
  );
}

type CategoryFormProps = {
  label: string;
  button: string;
  category?: Category;
  onDone?: () => void;
};

function CategoryForm({ label, button, category, onDone }: CategoryFormProps) {
  const save = useSaveCategory();

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const name = String(new FormData(form).get("name"));
    save.mutate(
      { id: category?.id, body: { name } },
      {
        onSuccess: () => {
          form.reset();
          onDone?.();
        },
      },
    );
  }

  return (
    <form onSubmit={handleSubmit}>
      <InputField label={label} name="name" defaultValue={category?.name} errors={getFieldErrors(save.error).name} />
      <ErrorMessage error={save.error} />
      <button type="submit" disabled={save.isPending}>{button}</button>
      {onDone && <button type="button" className="secondary" onClick={onDone}>Anuluj</button>}
    </form>
  );
}
