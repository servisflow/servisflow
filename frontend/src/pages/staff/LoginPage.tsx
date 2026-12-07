import { Lock, User } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { login, requestCaptcha, type CaptchaOut } from "../../api/auth";
import { ApiError, errorMessage } from "../../api/client";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { Captcha } from "../../components/Captcha/Captcha";
import { PasswordField } from "../../components/TextField/PasswordField";
import { TextField } from "../../components/TextField/TextField";
import { AuthLayout } from "./AuthLayout";
import styles from "./AuthLayout.module.css";

type Challenge = { token: string; question: string; username: string };

const toChallenge = (
  out: CaptchaOut,
  username: string,
): Challenge | undefined =>
  out.required && out.token && out.question
    ? { token: out.token, question: out.question, username }
    : undefined;

/**
 * Personel girişi (FR-01; Figma S18, S18b). Sunucunun mesajı olduğu gibi
 * gösterilir (ADR-007). Reddedilen girişten sonra sunucuya CAPTCHA gerekip
 * gerekmediği sorulur; soru tek kullanımlıktır, her denemeden sonra ve "Yeni
 * soru" ile yenisi alınır.
 */
export function LoginPage() {
  const navigate = useNavigate();
  const [error, setError] = useState<string>();
  const [submitting, setSubmitting] = useState(false);
  const [captcha, setCaptcha] = useState<Challenge>();
  const [refreshing, setRefreshing] = useState(false);

  async function refreshCaptcha(username: string) {
    setRefreshing(true);
    try {
      setCaptcha(toChallenge(await requestCaptcha(username), username));
    } catch {
      setCaptcha(undefined);
    }
    setRefreshing(false);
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
    <AuthLayout title="Giriş yap" subtitle="Personel paneli">
      <form className={styles.form} onSubmit={handleSubmit}>
        <LoginError message={error} captcha={captcha !== undefined} />
        <TextField
          label="Kullanıcı adı"
          name="username"
          autoComplete="username"
          leadingIcon={User}
        />
        <PasswordField
          label="Parola"
          name="password"
          autoComplete="current-password"
          leadingIcon={Lock}
        />
        {captcha && (
          <Captcha
            key={captcha.token}
            question={captcha.question}
            name="captcha"
            refreshing={refreshing}
            onRefresh={() => refreshCaptcha(captcha.username)}
          />
        )}
        <Button
          type="submit"
          size="lg"
          label="Giriş yap"
          loading={submitting}
        />
      </form>
      <p className={styles.note}>
        Parolanızı unuttuysanız servis yöneticisine başvurun.
      </p>
    </AuthLayout>
  );
}

/**
 * Reddedilen girişin bandı. Mesaj hangi alanın yanlış olduğunu söylemez
 * (FR-01); bu yüzden alanlar hata kenarı almaz. CAPTCHA istenince bant soruyu
 * da yanıtlamayı söyler (Figma S18b).
 */
function LoginError({
  message,
  captcha,
}: {
  message: string | undefined;
  captcha: boolean;
}) {
  if (message === undefined) {
    return null;
  }
  return captcha ? (
    <Banner tone="danger" title={message}>
      Devam etmek için güvenlik sorusunu da yanıtlayın.
    </Banner>
  ) : (
    <Banner tone="danger">{message}</Banner>
  );
}
