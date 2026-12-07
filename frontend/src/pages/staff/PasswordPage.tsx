import { Circle, CircleCheck } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router";
import { changePassword, type MeOut } from "../../api/auth";
import { errorMessage } from "../../api/client";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { PasswordField } from "../../components/TextField/PasswordField";
import { TextField } from "../../components/TextField/TextField";
import { AuthLayout } from "./AuthLayout";
import styles from "./AuthLayout.module.css";
import { isSignedOut, useStaffSession } from "./useStaffSession";

const MISMATCH = "Yeni parolalar aynı değil.";
// Sunucunun sınırı (services/auth.py, PASSWORD_MIN ve PASSWORD_MAX).
const PASSWORD_MIN = 8;
const PASSWORD_MAX = 128;

/** Geçici parolayla gelen personel ile parolasını kendi isteğiyle değiştiren personel. */
const MODES = {
  temporary: {
    title: "Yeni parola belirleyin",
    current: "Geçici parola",
    submit: "Parolayı kaydet ve devam et",
  },
  voluntary: {
    title: "Parola değiştir",
    current: "Mevcut parola",
    submit: "Parolayı değiştir",
  },
} as const;

const modeOf = (me: MeOut) =>
  MODES[me.must_change_password ? "temporary" : "voluntary"];

/**
 * Parola değişimi (FR-02; Figma S18c). Geçici parolayla giren personel buraya
 * yönlenir ve parolasını değiştirmeden başka ekran açamaz. Değişimden sonra
 * personelin bütün oturumları biter; bu tarayıcıya sunucu yeni oturum açar
 * (ADR-016).
 */
export function PasswordPage() {
  const session = useStaffSession();
  if (session.kind === "signedOut") {
    return <Navigate to="/giris" replace />;
  }
  const title =
    session.kind === "signedIn"
      ? modeOf(session.me).title
      : MODES.voluntary.title;
  return (
    <AuthLayout title={title} busy={session.kind === "loading"}>
      {session.kind === "failed" && (
        <Banner tone="danger">{session.message}</Banner>
      )}
      {session.kind === "signedIn" && <PasswordForm me={session.me} />}
    </AuthLayout>
  );
}

function PasswordForm({ me }: { me: MeOut }) {
  const navigate = useNavigate();
  const mode = modeOf(me);
  const [error, setError] = useState<string>();
  const [mismatch, setMismatch] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [typed, setTyped] = useState({ next: "", repeat: "" });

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
        <Banner tone="info">
          Hesabınız geçici parolayla açıldı. Devam etmek için kendi parolanızı
          belirleyin.
        </Banner>
      )}
      {error && <Banner tone="danger">{error}</Banner>}
      <TextField
        label={mode.current}
        name="current"
        type="password"
        autoComplete="current-password"
        required
      />
      <PasswordField
        label="Yeni parola"
        name="new"
        autoComplete="new-password"
        required
        onChange={(event) => setTyped({ ...typed, next: event.target.value })}
      />
      <TextField
        label="Yeni parola (tekrar)"
        name="repeat"
        type="password"
        autoComplete="new-password"
        errorText={mismatch ? MISMATCH : undefined}
        required
        onChange={(event) => setTyped({ ...typed, repeat: event.target.value })}
      />
      <PasswordRules next={typed.next} repeat={typed.repeat} />
      <Button
        type="submit"
        size="lg"
        label={mode.submit}
        loading={submitting}
      />
      {!me.must_change_password && (
        <Link to="/" className={styles.link}>
          Ana sayfaya dön
        </Link>
      )}
    </form>
  );
}

/**
 * Yazdıkça karşılanan parola kuralları (Figma S18c "parola kuralları"). Kuralı
 * sunucu da denetler; liste yalnız yol gösterir. Durum renkle birlikte ikon ve
 * ekran okuyucu önekiyle verilir.
 */
function PasswordRules({ next, repeat }: { next: string; repeat: string }) {
  const rules = [
    {
      label: `${PASSWORD_MIN}–${PASSWORD_MAX} karakter`,
      met: next.length >= PASSWORD_MIN && next.length <= PASSWORD_MAX,
    },
    { label: "İki alan aynı", met: next !== "" && next === repeat },
  ];
  return (
    <ul className={styles.rules} aria-label="Parola kuralları">
      {rules.map(({ label, met }) => {
        const Icon = met ? CircleCheck : Circle;
        return (
          <li key={label} className={styles.rule} data-met={met || undefined}>
            <Icon className={styles.ruleIcon} aria-hidden />
            <span className={styles.visuallyHidden}>
              {met ? "Karşılandı: " : "Karşılanmadı: "}
            </span>
            {label}
          </li>
        );
      })}
    </ul>
  );
}
