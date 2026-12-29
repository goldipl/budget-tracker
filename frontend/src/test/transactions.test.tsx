import { screen, waitFor, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { renderApp, transaction } from "./app";

const lastQuery = (requests: Request[], path: string) =>
  new URL(requests.findLast((request) => request.url.includes(path))!.url).search;

it("pokazuje transakcje z kwotą ze znakiem", async () => {
  renderApp("/", {
    "GET /api/transactions/": { body: { count: 1, results: [transaction({ category_name: null })] } },
  });
  const row = (await screen.findByText("Obiad")).closest("tr")!;
  expect(within(row).getByText("31.01.2026")).toBeInTheDocument();
  expect(within(row).getByText(/^-45,50/)).toBeInTheDocument();
  expect(within(row).getByText("—")).toBeInTheDocument();
});

it("zapisuje filtry w adresie i wysyła je do listy i podsumowania", async () => {
  const { user, requests, router } = renderApp("/?page=2");
  await user.selectOptions(await screen.findByLabelText("Kategoria"), "Jedzenie");
  await user.click(screen.getByRole("button", { name: "Filtruj" }));

  // Zmiana filtra wraca na pierwszą stronę
  await waitFor(() => expect(router.state.location.search).toBe("?category=7"));
  await waitFor(() => expect(lastQuery(requests, "/transactions/")).toBe("?category=7&page=1"));
  expect(lastQuery(requests, "/summary/")).toBe("?category=7");
  expect(await screen.findByLabelText("Kategoria")).toHaveValue("7");
});

it("zachowuje filtry przy zmianie strony", async () => {
  const { user, router } = renderApp("/?type=expense", {
    "GET /api/transactions/": { body: { count: 25, results: [transaction()] } },
  });
  await user.click(await screen.findByRole("button", { name: "Starsze →" }));
  expect(router.state.location.search).toBe("?type=expense&page=2");
  expect(await screen.findByText("Strona 2 z 2")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Starsze →" })).toBeDisabled();
});

it("pokazuje błąd filtra zwrócony przez API", async () => {
  const error = { status: 400, body: { date_to: ["Zły zakres dat."] } };
  renderApp("/?date_to=2020-01-01", { "GET /api/transactions/": error, "GET /api/summary/": error });
  expect(await screen.findByText("Zły zakres dat.")).toBeInTheDocument();
  expect(screen.getByLabelText("Do")).toHaveAttribute("aria-invalid", "true");
});

it("dodaje transakcję, zamieniając przecinek w kwocie na kropkę", async () => {
  const { user, requests, router } = renderApp("/transactions/new", {
    "POST /api/transactions/": { status: 201, body: transaction() },
  });
  await user.type(await screen.findByLabelText("Tytuł"), "Kawa");
  await user.type(screen.getByLabelText("Kwota"), "1 012,30");
  await user.click(screen.getByRole("button", { name: "Zapisz" }));

  await waitFor(() => expect(router.state.location.pathname).toBe("/"));
  const body = await requests.find((request) => request.method === "POST")!.json();
  expect(body).toMatchObject({ title: "Kawa", amount: "1012.30", type: "expense", category: null });
});

it("pokazuje błędy walidacji przy polach i nie gubi wpisanych danych", async () => {
  const { user } = renderApp("/transactions/new", {
    "POST /api/transactions/": { status: 400, body: { amount: ["Wpisz liczbę."] } },
  });
  await user.type(await screen.findByLabelText("Tytuł"), "Kawa");
  await user.click(screen.getByRole("button", { name: "Zapisz" }));

  expect(await screen.findByText("Wpisz liczbę.")).toBeInTheDocument();
  expect(screen.getByLabelText("Kwota")).toHaveAttribute("aria-invalid", "true");
  expect(screen.getByLabelText("Tytuł")).toHaveValue("Kawa");
});

it("wypełnia formularz edycji i zapisuje przez PUT", async () => {
  const { user, requests, router } = renderApp("/transactions/1", {
    "GET /api/transactions/1/": { body: transaction() },
    "PUT /api/transactions/1/": { body: transaction() },
  });
  expect(await screen.findByLabelText("Kwota")).toHaveValue("45,50");
  expect(screen.getByLabelText("Data")).toHaveValue("2026-01-31");
  expect(screen.getByLabelText("Kategoria")).toHaveValue("7");
  await user.click(screen.getByRole("button", { name: "Zapisz" }));
  await waitFor(() => expect(router.state.location.pathname).toBe("/"));
  expect(requests.some((request) => request.method === "PUT")).toBe(true);
});

it("pokazuje komunikat, gdy transakcja nie istnieje", async () => {
  renderApp("/transactions/99", { "GET /api/transactions/99/": { status: 404, body: {} } });
  expect(await screen.findByText("Nie znaleziono.")).toBeInTheDocument();
});

it("usuwa dopiero po potwierdzeniu i odświeża listę", async () => {
  let results = [transaction()];
  const { user, requests } = renderApp("/", {
    "GET /api/transactions/": () => ({ body: { count: results.length, results } }),
    "DELETE /api/transactions/1/": () => {
      results = [];
      return { status: 204 };
    },
  });
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  await user.click(await screen.findByRole("button", { name: "Usuń: Obiad" }));
  expect(requests.some((request) => request.method === "DELETE")).toBe(false);

  confirm.mockReturnValue(true);
  await user.click(screen.getByRole("button", { name: "Usuń: Obiad" }));
  expect(await screen.findByText("Brak transakcji.")).toBeInTheDocument();
});
