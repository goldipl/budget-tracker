import { screen, waitFor } from "@testing-library/react";
import { expect, it } from "vitest";

import { renderApp, transaction } from "./app";

const anonymous = { status: 403, body: { detail: "Brak dostępu." } };

it("po zalogowaniu pokazuje stronę, na którą wszedł użytkownik", async () => {
  document.cookie = "csrftoken=abc123";
  const { user, requests } = renderApp("/categories", {
    "GET /api/auth/me/": anonymous,
    "POST /api/auth/login/": { body: { username: "ala", is_staff: false } },
  });

  await user.type(await screen.findByLabelText("Nazwa użytkownika"), "ala");
  await user.type(screen.getByLabelText("Hasło"), "tajne");
  await user.click(screen.getByRole("button", { name: "Zaloguj się" }));

  expect(await screen.findByRole("heading", { name: "Kategorie" })).toBeInTheDocument();
  const login = requests.find((request) => request.method === "POST")!;
  expect(login.headers.get("X-CSRFToken")).toBe("abc123");
  expect(await login.json()).toEqual({ username: "ala", password: "tajne" });
});

it("pokazuje błąd przy złym haśle", async () => {
  const { user } = renderApp("/", {
    "GET /api/auth/me/": anonymous,
    "POST /api/auth/login/": { status: 400, body: { non_field_errors: ["Nieprawidłowe hasło."] } },
  });
  await user.click(await screen.findByRole("button", { name: "Zaloguj się" }));
  expect(await screen.findByText("Nieprawidłowe hasło.")).toBeInTheDocument();
});

it("po wylogowaniu wraca do logowania i ukrywa dane", async () => {
  const { user } = renderApp("/", {
    "GET /api/transactions/": { body: { count: 1, results: [transaction()] } },
    "POST /api/auth/logout/": { status: 204 },
  });
  await screen.findByText("Obiad");
  await user.click(screen.getByRole("button", { name: "Wyloguj (ala)" }));
  expect(await screen.findByRole("heading", { name: "Logowanie" })).toBeInTheDocument();
  expect(screen.queryByText("Obiad")).not.toBeInTheDocument();
});

it("po wygaśnięciu sesji prosi o ponowne logowanie", async () => {
  let loggedIn = true;
  renderApp("/", {
    "GET /api/auth/me/": () => (loggedIn ? { body: { username: "ala", is_staff: false } } : anonymous),
    "GET /api/transactions/": () => {
      loggedIn = false;
      return anonymous;
    },
  });
  await waitFor(() => expect(screen.getByRole("heading", { name: "Logowanie" })).toBeInTheDocument());
});
