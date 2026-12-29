import { QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { RouterProvider, createMemoryRouter } from "react-router";
import { vi } from "vitest";

import { createQueryClient } from "../api/queries";
import { routes } from "../routes";

type Reply = { status?: number; body?: unknown };
type Handler = Reply | ((request: Request) => Reply | Promise<Reply>);

const summary = { income: "0.00", expenses: "0.00", balance: "0.00", months: [], categories: [] };

/** Odpowiedzi, których potrzebuje prawie każdy test. Klucz: "METODA /ścieżka". */
const defaults: Record<string, Handler> = {
  "GET /api/auth/me/": { body: { username: "ala", is_staff: false } },
  "GET /api/categories/": { body: [{ id: 7, name: "Jedzenie" }] },
  "GET /api/transactions/": { body: { count: 0, next: null, previous: null, results: [] } },
  "GET /api/summary/": { body: summary },
};

/** Uruchamia całą aplikację pod podanym adresem, podmieniając tylko fetch. */
export function renderApp(path: string, handlers: Record<string, Handler> = {}) {
  const requests: Request[] = [];
  const all = { ...defaults, ...handlers };
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request.clone());
    const key = `${request.method} ${new URL(request.url).pathname}`;
    const handler = all[key];
    if (!handler) throw new Error(`Brak odpowiedzi dla ${key}`);
    const { status = 200, body } = typeof handler === "function" ? await handler(request) : handler;
    return new Response(body === undefined ? null : JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    });
  });
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  render(
    <QueryClientProvider client={createQueryClient()}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return { requests, router, user: userEvent.setup() };
}

export function transaction(changes = {}) {
  return {
    id: 1,
    title: "Obiad",
    amount: "45.50",
    type: "expense",
    category: 7,
    category_name: "Jedzenie",
    date: "2026-01-31",
    description: "",
    created_at: "2026-01-31T12:00:00+01:00",
    ...changes,
  };
}
