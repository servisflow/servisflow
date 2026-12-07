import { KeyRound, LogOut, Settings } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router";
import { logout } from "../../api/auth";
import { errorMessage } from "../../api/client";
import { Button } from "../../components/Button/Button";
import { ROLE_LABELS } from "../../labels";
import styles from "./StaffPage.module.css";
import { isSignedOut, useStaffSession } from "./useStaffSession";

/**
 * Personelin ilk ekranı. Oturum yoksa girişe, geçici parolada parola ekranına
 * yönlendirir (FR-01, FR-02). Role göre ilk ekranlar (atölye panosu, işlerim)
 * UC-04 ve UC-05 dallarında gelir.
 */
export function HomePage() {
  const navigate = useNavigate();
  const session = useStaffSession();
  const [logoutError, setLogoutError] = useState<string>();
  const [loggingOut, setLoggingOut] = useState(false);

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
  if (session.kind === "signedIn" && session.me.must_change_password) {
    return <Navigate to="/parola" replace />;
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
            <nav aria-label="Hesap" className={styles.links}>
              {session.me.permissions.includes("manage_settings") && (
                <Link to="/ayarlar" className={styles.link}>
                  <Settings className={styles.linkIcon} aria-hidden />
                  Ayarlar
                </Link>
              )}
              <Link to="/parola" className={styles.link}>
                <KeyRound className={styles.linkIcon} aria-hidden />
                Parolayı değiştir
              </Link>
            </nav>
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
