import { screen, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { renderApp } from "./app";

// jsdom nie rysuje na canvasie. Dane wykresu sprawdza test fillMonths, tu ważna jest strona.
vi.mock("../components/Charts", () => ({ Charts: () => <div>wykresy</div> }));

it("pokazuje podsumowanie miesięcy i kategorii", async () => {
  renderApp("/summary", {
    "GET /api/summary/": {
      body: {
        income: "100.00",
        expenses: "150.00",
        balance: "-50.00",
        months: [{ month: "2026-02-01", income: "100.00", expenses: "150.00", balance: "-50.00" }],
        categories: [{ name: "Jedzenie", total: "150.00" }],
      },
    },
  });
  expect(await screen.findByText("wykresy")).toBeInTheDocument();
  expect(screen.getByRole("cell", { name: "02.2026" })).toBeInTheDocument();
  expect(screen.getByRole("cell", { name: "Jedzenie" })).toBeInTheDocument();
});

it("dodaje kategorię i czyści pole", async () => {
  const names = ["Jedzenie"];
  const { user } = renderApp("/categories", {
    "GET /api/categories/": () => ({ body: names.map((name, id) => ({ id, name })) }),
    "POST /api/categories/": async (request) => {
      const { name } = (await request.json()) as { name: string };
      names.push(name);
      return { status: 201, body: { id: 9, name } };
    },
  });
  const input = await screen.findByLabelText("Nowa kategoria");
  await user.type(input, "Transport");
  await user.click(screen.getByRole("button", { name: "Dodaj" }));
  expect(await screen.findByText("Transport")).toBeInTheDocument();
  await waitFor(() => expect(input).toHaveValue(""));
});

it("pokazuje błąd przy zmianie nazwy na zajętą", async () => {
  const { user } = renderApp("/categories", {
    "PUT /api/categories/7/": { status: 400, body: { name: ["Masz już kategorię o tej nazwie."] } },
  });
  await user.click(await screen.findByRole("button", { name: "Edytuj: Jedzenie" }));
  await user.click(screen.getByRole("button", { name: "Zapisz" }));
  expect(await screen.findByText("Masz już kategorię o tej nazwie.")).toBeInTheDocument();
});

it("pokazuje komunikat pod nieznanym adresem", async () => {
  renderApp("/nie-ma");
  expect(await screen.findByText(/Nie ma takiej strony/)).toBeInTheDocument();
});
