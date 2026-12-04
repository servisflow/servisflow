import { LogOut, Search } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, Navigate, Outlet, useNavigate } from "react-router";
import { logout, type MeOut } from "../../api/auth";
import { errorMessage } from "../../api/client";
import { Button } from "../../components/Button/Button";
import { ROLE_LABELS } from "../../labels";
import { SearchDialog } from "./SearchDialog";
import styles from "./StaffLayout.module.css";
import pageStyles from "./StaffPage.module.css";
import {
  isSignedOut,
  useStaffSession,
  type StaffSession,
} from "./useStaffSession";

/** Personel sayfalarının ortak bağlamı: oturumdaki personel ve aramayı açma. */
export type StaffContext = { me: MeOut; openSearch: () => void };

/** Arama, araç kaydı ve araç kartı bu izinle açılır (ADR-009; yalnız görünüm). */
export const canManageVehicles = (me: MeOut) =>
  me.permissions.includes("manage_vehicles");

/** Oturum yoksa giriş, geçici parolada parola ekranı (FR-01, FR-02). */
function redirectFor(session: StaffSession) {
  if (session.kind === "signedOut") {
    return "/giris";
  }
  if (session.kind === "signedIn" && session.me.must_change_password) {
    return "/parola";
  }
  return undefined;
}

/**
 * Personel sayfalarının çerçevesi. Oturum yoksa girişe, geçici parolada parola
 * ekranına yönlendirir (FR-01, FR-02).
 * Üst çubukta genel arama (Ctrl K, FR-03), personelin adı ve çıkış vardır.
 */
export function StaffLayout() {
  const navigate = useNavigate();
  const session = useStaffSession();
  const [logoutError, setLogoutError] = useState<string>();
  const [loggingOut, setLoggingOut] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const openSearch = useCallback(() => setSearchOpen(true), []);
  const searchAllowed =
    session.kind === "signedIn" && canManageVehicles(session.me);

  useEffect(() => {
    if (!searchAllowed) {
      return;
    }
    function onKeyDown(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setSearchOpen(true);
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [searchAllowed]);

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

  const redirect = redirectFor(session);
  if (redirect) {
    return <Navigate to={redirect} replace />;
  }
  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <Link to="/" className={styles.brand}>
          ServisFlow
        </Link>
        {searchAllowed && (
          <button
            type="button"
            className={styles.searchTrigger}
            aria-keyshortcuts="Control+K"
            onClick={openSearch}
          >
            <Search className={styles.icon} aria-hidden />
            <span className={styles.searchHint}>
              Plaka, şasi, telefon veya müşteri ara
            </span>
            <kbd className={styles.kbd} aria-hidden>
              Ctrl K
            </kbd>
          </button>
        )}
        {session.kind === "signedIn" && (
          <div className={styles.user}>
            <span className={styles.userText}>
              <span className={styles.name}>{session.me.full_name}</span>
              <span className={styles.role}>
                {ROLE_LABELS[session.me.role]}
              </span>
            </span>
            <Button
              variant="ghost"
              icon={LogOut}
              label="Çıkış yap"
              loading={loggingOut}
              onClick={handleLogout}
            />
          </div>
        )}
      </header>
      <main className={styles.main} aria-busy={session.kind === "loading"}>
        {session.kind === "failed" && (
          <p role="alert" className={pageStyles.alert}>
            {session.message}
          </p>
        )}
        {logoutError && (
          <p role="alert" className={pageStyles.alert}>
            {logoutError}
          </p>
        )}
        {session.kind === "signedIn" && (
          <Outlet
            context={{ me: session.me, openSearch } satisfies StaffContext}
          />
        )}
      </main>
      {searchAllowed && (
        <SearchDialog open={searchOpen} onClose={() => setSearchOpen(false)} />
      )}
    </div>
  );
}
