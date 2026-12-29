import { ApiError } from "../api/client";

export function Loading() {
  return <p aria-busy="true">Wczytywanie…</p>;
}

/** Błąd inny niż walidacja; tamte pokazują się przy polach formularza. */
export function ErrorMessage({ error }: { error: Error | null }) {
  if (!error || (error instanceof ApiError && error.status === 400)) return null;
  let message = "Nie udało się połączyć z serwerem. Spróbuj ponownie.";
  if (error instanceof ApiError) {
    message = error.status === 404 ? "Nie znaleziono." : error.message;
  }
  return (
    <p className="expense" role="alert">
      {message}
    </p>
  );
}
