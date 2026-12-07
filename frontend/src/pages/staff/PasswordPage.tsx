import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router";
import { changePassword, type MeOut } from "../../api/auth";
import { errorMessage } from "../../api/client";
import { Button } from "../../components/Button/Button";
import { TextField } from "../../components/TextField/TextField";
import styles from "./StaffPage.module.css";
import { isSignedOut, useStaffSession } from "./useStaffSession";

const MISMATCH = "Yeni parolalar aynı değil.";
const PASSWORD_HELPER = "8–128 karakter.";

/**
 * Parola değişimi (FR-02). Geçici parolayla giren personel buraya yönlenir ve
 * parolasını değiştirmeden başka ekran açamaz. Değişimden sonra personelin
 * bütün oturumları biter; bu tarayıcıya sunucu yeni oturum açar (ADR-016).
 */
export function PasswordPage() {
  const session = useStaffSession();
  if (session.kind === "signedOut") {
    return <Navigate to="/giris" replace />;
  }
  return (
    <main className={styles.page}>
      <section className={styles.card} aria-busy={session.kind === "loading"}>
        <h1 className={styles.title}>Parola değiştir</h1>
        {session.kind === "failed" && (
          <p role="alert" className={styles.alert}>
            {session.message}
          </p>
        )}
        {session.kind === "signedIn" && <PasswordForm me={session.me} />}
      </section>
    </main>
  );
}

function PasswordForm({ me }: { me: MeOut }) {
  const navigate = useNavigate();
  const [error, setError] = useState<string>();
  const [mismatch, setMismatch] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const newPassword = String(form.get("new"));
    const repeated = newPassword === String(form.get("repeat"));
    setMismatch(!repeated);
    setError(undefined);
    if (!repeated) {
      return;
    }
    setSubmitting(true);
    try {
      await changePassword({
        current_password: String(form.get("current")),
        new_password: newPassword,
      });
      await navigate("/", { replace: true });
    } catch (caught) {
      if (isSignedOut(caught)) {
        await navigate("/giris", { replace: true });
        return;
      }
      setError(errorMessage(caught));
      setSubmitting(false);
    }
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      {me.must_change_password && (
        <p className={styles.notice}>
          Geçici parolayla giriş yaptınız. Devam etmek için yeni bir parola
          belirleyin.
        </p>
      )}
      {error && (
        <p role="alert" className={styles.alert}>
          {error}
        </p>
      )}
      <TextField
        label="Mevcut parola"
        name="current"
        type="password"
        autoComplete="current-password"
        required
      />
      <TextField
        label="Yeni parola"
        name="new"
        type="password"
        autoComplete="new-password"
        helper={PASSWORD_HELPER}
        required
      />
      <TextField
        label="Yeni parola (tekrar)"
        name="repeat"
        type="password"
        autoComplete="new-password"
        errorText={mismatch ? MISMATCH : undefined}
        required
      />
      <Button type="submit" label="Parolayı değiştir" loading={submitting} />
      {!me.must_change_password && (
        <Link to="/" className={styles.link}>
          Ana sayfaya dön
        </Link>
      )}
    </form>
  );
}
