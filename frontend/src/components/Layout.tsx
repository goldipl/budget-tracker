import { Suspense } from "react";
import { NavLink, Outlet } from "react-router";

import { useLogout, useMe } from "../api/queries";
import { LoginPage } from "../pages/LoginPage";
import { ErrorMessage, Loading } from "./Status";

export function Layout() {
  const me = useMe();
  const logout = useLogout();

  if (me.isPending) return <main className="container"><Loading /></main>;
  if (me.isError) return <main className="container"><ErrorMessage error={me.error} /></main>;
  // Logowanie pokazujemy pod bieżącym adresem, więc po nim od razu widać żądaną stronę
  if (!me.data) return <main className="container"><LoginPage /></main>;

  return (
    <>
      <header className="container">
        <nav>
          <ul>
            <li><strong>💰 Budget Tracker</strong></li>
          </ul>
          <ul>
            <li><NavLink to="/" end>Transakcje</NavLink></li>
            <li><NavLink to="/summary">Podsumowanie</NavLink></li>
            <li><NavLink to="/categories">Kategorie</NavLink></li>
            {/* Zwykły link, bo to strona Django, a nie widok tej aplikacji */}
            <li><a href="/budgets/">Budżety</a></li>
            <li>
              <button className="outline secondary logout" onClick={() => logout.mutate()} disabled={logout.isPending}>
                Wyloguj ({me.data.username})
              </button>
            </li>
          </ul>
        </nav>
      </header>
      <main className="container">
        <ErrorMessage error={logout.error} />
        <Suspense fallback={<Loading />}>
          <Outlet />
        </Suspense>
      </main>
    </>
  );
}
