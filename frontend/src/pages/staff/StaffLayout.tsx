import {
  CalendarDays,
  Car,
  ChartColumn,
  ClipboardCheck,
  ClipboardList,
  ReceiptText,
  SlidersVertical,
  SquareKanban,
  Users,
} from "lucide-react";
import { useCallback, useEffect, useState, type ReactNode } from "react";
import { Navigate, Outlet, useMatches, useNavigate } from "react-router";
import { logout, type MeOut } from "../../api/auth";
import { errorMessage } from "../../api/client";
import {
  DesktopShell,
  type NavItem,
  type ShellAccount,
} from "../../components/DesktopShell/DesktopShell";
import { StaffMobileShell } from "../../components/StaffMobileShell/StaffMobileShell";
import { ROLE_LABELS } from "../../labels";
import { SearchDialog } from "./SearchDialog";
import styles from "./StaffLayout.module.css";
import pageStyles from "./StaffPage.module.css";
import {
  isSignedOut,
  useStaffSession,
  type StaffSession,
} from "./useStaffSession";
import { clearJobCache } from "../../sync/manager";

/** Personel sayfalarının ortak bağlamı: oturumdaki personel ve aramayı açma. */
export type StaffContext = { me: MeOut; openSearch: () => void };

/** Personel rotasının kabuktaki adı; ana sayfanın adı role göre değişir. */
export type StaffRouteHandle = { title: string | ((me: MeOut) => string) };

/** Arama, araç kaydı ve araç kartı bu izinle açılır (ADR-009; yalnız görünüm). */
export const canManageVehicles = (me: MeOut) =>
  me.permissions.includes("manage_vehicles");

/** Panoyu gören personelin ilk ekranı pano, diğerlerinin İşlerim'dir (FR-08, FR-09). */
export const canViewBoard = (me: MeOut) =>
  me.permissions.includes("view_board");

/**
 * Masaüstü menüsü: her bölüm, sayfası uygulamada olduğunda ve personelin izni
 * varsa görünür (rol ve yetki matrisi, gereksinimler Bölüm 3). Sonraki use
 * case'ler kendi satırlarını ekler.
 */
const DESKTOP_NAV: readonly (NavItem & { permission: string })[] = [
  {
    to: "/",
    end: true,
    label: "Atölye panosu",
    icon: SquareKanban,
    permission: "view_board",
  },
  {
    to: "/is-emirleri",
    label: "İş emirleri",
    icon: ClipboardList,
    permission: "manage_work_order",
  },
  {
    to: "/araclar",
    label: "Araçlar",
    icon: Car,
    permission: "manage_vehicles",
  },
  {
    to: "/musteriler",
    label: "Müşteriler",
    icon: Users,
    permission: "manage_vehicles",
  },
  {
    to: "/randevular",
    label: "Randevular",
    icon: CalendarDays,
    permission: "manage_appointments",
  },
  {
    to: "/faturalar",
    label: "Faturalar",
    icon: ReceiptText,
    permission: "issue_invoice",
  },
  {
    to: "/raporlar",
    label: "Raporlar",
    icon: ChartColumn,
    permission: "view_reports",
  },
  {
    to: "/ayarlar",
    label: "Ayarlar",
    icon: SlidersVertical,
    permission: "manage_settings",
  },
];

/**
 * Teknisyenin alt menüsü (Figma S7, S21): İşlerim ve salt okunur, fiyatsız
 * Pano (kullanıcı kararı, 07.12.2026); "Profil" kabukta.
 */
const MOBILE_NAV: readonly NavItem[] = [
  { to: "/", end: true, label: "İşlerim", icon: ClipboardCheck },
  { to: "/pano", label: "Pano", icon: SquareKanban },
];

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

/** Ctrl K (Mac'te Cmd K) genel aramayı açar (FR-03). */
function useSearchShortcut(enabled: boolean, open: () => void) {
  useEffect(() => {
    if (!enabled) {
      return;
    }
    function onKeyDown(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        open();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [enabled, open]);
}

/** Çıkış: oturum zaten bittiyse (401) de girişe döner; diğer hatada mesaj kalır. */
function useLogout() {
  const navigate = useNavigate();
  const [error, setError] = useState<string>();
  const [loggingOut, setLoggingOut] = useState(false);

  async function run() {
    setLoggingOut(true);
    setError(undefined);
    try {
      await logout();
      // İşlerin telefondaki kopyası çıkışta silinir (ADR-019).
      await clearJobCache().catch(() => undefined);
      await navigate("/giris", { replace: true });
    } catch (caught) {
      if (isSignedOut(caught)) {
        await navigate("/giris", { replace: true });
        return;
      }
      setError(errorMessage(caught));
      setLoggingOut(false);
    }
  }

  return { run, error, loggingOut };
}

/**
 * Personel sayfalarının çerçevesi. Oturum yoksa girişe, geçici parolada parola
 * ekranına yönlendirir (FR-01, FR-02). Teknisyen mobil kabukta (alt menü),
 * diğer personel masaüstü kabukta (yan menü ve üst çubuk) çalışır. Üst çubukta
 * genel arama (Ctrl K, FR-03) ve "Yeni kabul" aramayı açar.
 */
export function StaffLayout() {
  const session = useStaffSession();
  const signOut = useLogout();
  const [searchOpen, setSearchOpen] = useState(false);
  const openSearch = useCallback(() => setSearchOpen(true), []);
  const searchAllowed =
    session.kind === "signedIn" && canManageVehicles(session.me);
  useSearchShortcut(searchAllowed, openSearch);

  const redirect = redirectFor(session);
  if (redirect) {
    return <Navigate to={redirect} replace />;
  }
  if (session.kind !== "signedIn") {
    return (
      <main className={styles.bare} aria-busy={session.kind === "loading"}>
        {session.kind === "failed" && (
          <p role="alert" className={pageStyles.alert}>
            {session.message}
          </p>
        )}
      </main>
    );
  }
  const me = session.me;
  const account: ShellAccount = {
    name: me.full_name,
    role: ROLE_LABELS[me.role],
    passwordHref: "/parola",
    onLogout: () => void signOut.run(),
    loggingOut: signOut.loggingOut,
    logoutError: signOut.error,
  };
  return (
    <>
      <StaffShell
        me={me}
        account={account}
        onSearch={searchAllowed ? openSearch : undefined}
      >
        <Outlet context={{ me, openSearch } satisfies StaffContext} />
      </StaffShell>
      {searchAllowed && (
        <SearchDialog open={searchOpen} onClose={() => setSearchOpen(false)} />
      )}
    </>
  );
}

/** Sayfanın kabuktaki adı: eşleşen en içteki rotanın `handle.title` değeri. */
function usePageTitle(me: MeOut) {
  const handle = useMatches().at(-1)?.handle as StaffRouteHandle | undefined;
  const title = handle?.title ?? "ServisFlow";
  return typeof title === "function" ? title(me) : title;
}

function StaffShell({
  me,
  account,
  onSearch,
  children,
}: {
  me: MeOut;
  account: ShellAccount;
  onSearch: (() => void) | undefined;
  children: ReactNode;
}) {
  const title = usePageTitle(me);
  if (me.role === "technician") {
    return (
      <StaffMobileShell title={title} nav={MOBILE_NAV} account={account}>
        {children}
      </StaffMobileShell>
    );
  }
  return (
    <DesktopShell
      title={title}
      nav={DESKTOP_NAV.filter((item) =>
        me.permissions.includes(item.permission),
      )}
      account={account}
      shopName={me.shop_name ?? undefined}
      onSearch={onSearch}
    >
      {children}
    </DesktopShell>
  );
}
