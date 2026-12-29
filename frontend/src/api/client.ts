import createClient from "openapi-fetch";

import type { components, paths } from "./schema";

type Schemas = components["schemas"];
export type Category = Schemas["Category"];
export type Summary = Schemas["Summary"];
export type TransactionRequest = Schemas["TransactionRequest"];
// Pola z wartością domyślną są opcjonalne w żądaniu, ale w odpowiedzi są zawsze
export type Transaction = Required<Schemas["Transaction"]>;

/** Klient zna wszystkie adresy, parametry i odpowiedzi ze schematu OpenAPI. */
export const client = createClient<paths>({
  baseUrl: window.location.origin,
  // Funkcja zamiast samego fetch, żeby testy mogły go podmienić
  fetch: (request) => globalThis.fetch(request),
});

function readCookie(name: string) {
  const cookie = document.cookie.split("; ").find((item) => item.startsWith(`${name}=`));
  return cookie ? decodeURIComponent(cookie.slice(name.length + 1)) : "";
}

client.use({
  onRequest({ request }) {
    if (request.method !== "GET") {
      // Obca strona może wysłać żądanie z naszym ciasteczkiem, ale nie może go odczytać.
      // Powtórzenie tokenu w nagłówku dowodzi, że żądanie pochodzi od nas.
      request.headers.set("X-CSRFToken", readCookie("csrftoken"));
    }
    return request;
  },
});

export type FieldErrors = Record<string, string[] | undefined>;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    /** Błędy walidacji z Django: { pole: [komunikaty] } */
    readonly fields: FieldErrors,
  ) {
    super(`Błąd serwera (${status}).`);
  }
}

/** Zwraca dane albo rzuca ApiError, bo tak TanStack Query rozpoznaje niepowodzenie. */
export async function unwrap<T>(
  request: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await request;
  if (!response.ok) {
    const fields = response.status === 400 && error && typeof error === "object" ? error : {};
    throw new ApiError(response.status, fields as FieldErrors);
  }
  return data as T;
}

export function getFieldErrors(error: unknown): FieldErrors {
  return error instanceof ApiError ? error.fields : {};
}
