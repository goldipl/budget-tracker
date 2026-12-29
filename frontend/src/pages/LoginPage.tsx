import type { FormEvent } from "react";

import { getFieldErrors } from "../api/client";
import { useLogin } from "../api/queries";
import { ErrorList, InputField } from "../components/fields";
import { ErrorMessage } from "../components/Status";

export function LoginPage() {
  const login = useLogin();
  const errors = getFieldErrors(login.error);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    login.mutate({
      username: String(form.get("username")),
      password: String(form.get("password")),
    });
  }

  return (
    <>
      <h1>Logowanie</h1>
      <form onSubmit={handleSubmit}>
        <ErrorList errors={errors.non_field_errors} />
        <ErrorMessage error={login.error} />
        <InputField label="Nazwa użytkownika" name="username" autoComplete="username" errors={errors.username} />
        <InputField label="Hasło" name="password" type="password" autoComplete="current-password" errors={errors.password} />
        <button type="submit" aria-busy={login.isPending} disabled={login.isPending}>Zaloguj się</button>
      </form>
      {/* Te strony zostają po stronie Django */}
      <p>
        <a href="/accounts/password-reset/">Nie pamiętasz hasła?</a> · <a href="/accounts/signup/">Załóż konto</a>
      </p>
    </>
  );
}
