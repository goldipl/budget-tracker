import { useId } from "react";
import type { ComponentProps, ReactNode } from "react";

type FieldProps = { label: string; errors?: string[] };

function Field({
  id,
  label,
  errors,
  children,
}: FieldProps & { id: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={id}>{label}</label>
      {children}
      <ErrorList id={`${id}-errors`} errors={errors} />
    </div>
  );
}

/** Atrybuty, dzięki którym czytnik ekranu połączy pole z komunikatem błędu. */
function errorProps(id: string, errors?: string[]) {
  return errors ? { "aria-invalid": true, "aria-describedby": `${id}-errors` } : {};
}

export function ErrorList({ id, errors }: { id?: string; errors?: string[] }) {
  if (!errors) return null;
  return (
    <ul className="errorlist" id={id} role="alert">
      {errors.map((error) => (
        <li key={error}>{error}</li>
      ))}
    </ul>
  );
}

export function InputField({ label, errors, ...props }: FieldProps & ComponentProps<"input">) {
  const id = useId();
  return (
    <Field id={id} label={label} errors={errors}>
      <input id={id} {...errorProps(id, errors)} {...props} />
    </Field>
  );
}

export function SelectField({ label, errors, ...props }: FieldProps & ComponentProps<"select">) {
  const id = useId();
  return (
    <Field id={id} label={label} errors={errors}>
      <select id={id} {...errorProps(id, errors)} {...props} />
    </Field>
  );
}

export function TextAreaField({
  label,
  errors,
  ...props
}: FieldProps & ComponentProps<"textarea">) {
  const id = useId();
  return (
    <Field id={id} label={label} errors={errors}>
      <textarea id={id} {...errorProps(id, errors)} {...props} />
    </Field>
  );
}
