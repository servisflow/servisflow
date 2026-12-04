import { LogOut } from "lucide-react";
import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { fetchMe, logout, type MeOut } from "../../api/auth";
import { ApiError, errorMessage } from "../../api/client";
import { Button } from "../../components/Button/Button";
import { ROLE_LABELS } from "../../labels";
import styles from "./StaffPage.module.css";

type Session =
  | { kind: "loading" }
  | { kind: "signedIn"; me: MeOut }
  | { kind: "signedOut" }
  | { kind: "failed"; message: string };

const isSignedOut = (error: unknown) =>
  error instanceof ApiError && error.status === 401;

/**
 * Personelin ilk ekranı. Oturum yoksa girişe yönlendirir (FR-01). Role göre ilk
 * ekranlar (atölye panosu, işlerim) UC-04 ve UC-05 dallarında gelir.
 */
export function HomePage() {
  const navigate = useNavigate();
  const [session, setSession] = useState<Session>({ kind: "loading" });
  const [logoutError, setLogoutError] = useState<string>();
  const [loggingOut, setLoggingOut] = useState(false);

  useEffect(() => {
    let active = true;
    fetchMe().then(
      (me) => active && setSession({ kind: "signedIn", me }),
      (error: unknown) =>
        active &&
        setSession(
          isSignedOut(error)
            ? { kind: "signedOut" }
            : { kind: "failed", message: errorMessage(error) },
        ),
    );
    return () => {
      active = false;
    };
  }, []);

  async function handleLogout() {
    setLoggingOut(true);
    setLogoutError(undefined);
    try {
      await logout();
      await navigate("/giris", { replace: true });
    } catch (error) {
      if (isSignedOut(error)) {
        await navigate("/giris", { replace: true });
        return;
      }
      setLogoutError(errorMessage(error));
      setLoggingOut(false);
    }
  }

  if (session.kind === "signedOut") {
    return <Navigate to="/giris" replace />;
  }
  return (
    <main className={styles.page}>
      <section className={styles.card} aria-busy={session.kind === "loading"}>
        <h1 className={styles.title}>ServisFlow</h1>
        {session.kind === "failed" && (
          <p role="alert" className={styles.alert}>
            {session.message}
          </p>
        )}
        {session.kind === "signedIn" && (
          <>
            <p className={styles.name}>{session.me.full_name}</p>
            <p className={styles.role}>{ROLE_LABELS[session.me.role]}</p>
            {logoutError && (
              <p role="alert" className={styles.alert}>
                {logoutError}
              </p>
            )}
            <Button
              variant="secondary"
              icon={LogOut}
              label="Çıkış yap"
              loading={loggingOut}
              onClick={handleLogout}
            />
          </>
        )}
      </section>
    </main>
  );
}
