import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { login } from "../../api/auth";
import { errorMessage } from "../../api/client";
import { Button } from "../../components/Button/Button";
import { TextField } from "../../components/TextField/TextField";
import styles from "./StaffPage.module.css";

/** Personel girişi (FR-01). Sunucunun mesajı olduğu gibi gösterilir (ADR-007). */
export function LoginPage() {
  const navigate = useNavigate();
  const [error, setError] = useState<string>();
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSubmitting(true);
    setError(undefined);
    try {
      await login({
        username: String(form.get("username")),
        password: String(form.get("password")),
      });
      await navigate("/");
    } catch (caught) {
      setError(errorMessage(caught));
      setSubmitting(false);
    }
  }

  return (
    <main className={styles.page}>
      <form className={styles.card} onSubmit={handleSubmit}>
        <h1 className={styles.title}>ServisFlow</h1>
        {error && (
          <p role="alert" className={styles.alert}>
            {error}
          </p>
        )}
        <TextField
          label="Kullanıcı adı"
          name="username"
          autoComplete="username"
        />
        <TextField
          label="Parola"
          name="password"
          type="password"
          autoComplete="current-password"
        />
        <Button type="submit" label="Giriş yap" loading={submitting} />
      </form>
    </main>
  );
}
