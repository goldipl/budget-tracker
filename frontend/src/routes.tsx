import { lazy } from "react";
import { Link } from "react-router";
import type { RouteObject } from "react-router";

import { Layout } from "./components/Layout";
import { CategoriesPage } from "./pages/CategoriesPage";
import { TransactionFormPage } from "./pages/TransactionFormPage";
import { TransactionsPage } from "./pages/TransactionsPage";

// Osobny plik z wykresami, pobierany dopiero po wejściu na tę stronę
const SummaryPage = lazy(() => import("./pages/SummaryPage"));

export const routes: RouteObject[] = [
  {
    element: <Layout />,
    children: [
      { path: "/", element: <TransactionsPage /> },
      // key: przejście z edycji do dodawania zaczyna od pustego formularza
      { path: "/transactions/new", element: <TransactionFormPage key="new" /> },
      { path: "/transactions/:id", element: <TransactionFormPage key="edit" /> },
      { path: "/categories", element: <CategoriesPage /> },
      { path: "/summary", element: <SummaryPage /> },
      {
        path: "*",
        element: (
          <p>
            Nie ma takiej strony. <Link to="/">Wróć do transakcji</Link>
          </p>
        ),
      },
    ],
  },
];
