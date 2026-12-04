import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { login, requestCaptcha, type CaptchaOut } from "../../api/auth";
import { ApiError, errorMessage } from "../../api/client";
import { Button } from "../../components/Button/Button";
import { TextField } from "../../components/TextField/TextField";
import styles from "./StaffPage.module.css";

type Captcha = { token: string; question: string };

const toCaptcha = (out: CaptchaOut): Captcha | undefined =>
  out.required && out.token && out.question
    ? { token: out.token, question: out.question }
    : undefined;

/**
 * Personel girişi (FR-01). Sunucunun mesajı olduğu gibi gösterilir (ADR-007).
 * Reddedilen girişten sonra sunucuya CAPTCHA gerekip gerekmediği sorulur; soru
 * tek kullanımlıktır, her denemeden sonra yenisi alınır.
 */
export function LoginPage() {
  const navigate = useNavigate();
  const [error, setError] = useState<string>();
  const [submitting, setSubmitting] = useState(false);
  const [captcha, setCaptcha] = useState<Captcha>();

  async function refreshCaptcha(username: string) {
    try {
      setCaptcha(toCaptcha(await requestCaptcha(username)));
    } catch {
      setCaptcha(undefined);
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const username = String(form.get("username"));
    setSubmitting(true);
    setError(undefined);
    try {
      const me = await login({
        username,
        password: String(form.get("password")),
        captcha_token: captcha?.token,
        captcha_answer: captcha && String(form.get("captcha")),
      });
      await navigate(me.must_change_password ? "/parola" : "/");
    } catch (caught) {
      setError(errorMessage(caught));
      if (caught instanceof ApiError && caught.status === 401) {
        await refreshCaptcha(username);
      }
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
        {captcha && (
          <TextField
            key={captcha.token}
            label="Robot doğrulaması"
            name="captcha"
            helper={captcha.question}
            inputMode="numeric"
            autoComplete="off"
            required
          />
        )}
        <Button type="submit" label="Giriş yap" loading={submitting} />
      </form>
    </main>
  );
}
