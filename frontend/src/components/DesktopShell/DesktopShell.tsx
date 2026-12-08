import { Plus, Search, Wrench, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { Link, NavLink } from "react-router";
import { Button } from "../Button/Button";
import { AccountMenu, type ShellAccount } from "./AccountMenu";
import styles from "./DesktopShell.module.css";

export type { ShellAccount } from "./AccountMenu";

/** Kabuk menüsündeki bir bölüm: bağlantı, görünen ad ve Lucide ikonu. */
export type NavItem = {
  to: string;
  label: string;
  icon: LucideIcon;
  /** Yalnız tam adres eşleşince seçili görünür (ana sayfa "/"). */
  end?: boolean;
};

/** Genel aramanın görünen ve erişilebilir adı (FR-03). */
export const SEARCH_LABEL = "Plaka, şasi, telefon veya müşteri ara";

type DesktopShellProps = {
  /** Üst çubuktaki sayfa adı. */
  title: string;
  /** Rol ve yetkiye göre süzülmüş menü; yalnız var olan sayfalar. */
  nav: readonly NavItem[];
  account: ShellAccount;
  /** Servisin adı; bilinmiyorsa kenar çubuğunun altında yalnız personel yazar. */
  shopName?: string;
  /** Verilirse genel arama ve "Yeni kabul" görünür; ikisi de aramayı açar. */
  onSearch?: () => void;
  children: ReactNode;
};

/**
 * Masaüstü personel ekranı (Figma Template/DesktopShell): SideNav + TopBar +
 * içerik. Kenar çubuğu 1280 px altında ikon şeridine daralır; 600 px altında
 * ekranın altına alt menü olarak iner. Yer işaretleri: menü `nav` ("Ana menü"),
 * üst çubuk `header`, içerik `main`. Seçili bölüm `aria-current="page"` ile
 * okunur; renk tek işaret değildir (kalın yazı ve ikon da değişir).
 */
export function DesktopShell({
  title,
  nav,
  account,
  shopName,
  onSearch,
  children,
}: DesktopShellProps) {
  return (
    <div className={styles.shell}>
      <div className={styles.sideNav}>
        <Link to="/" className={styles.logo}>
          <span className={styles.mark} aria-hidden>
            <Wrench className={styles.markIcon} />
          </span>
          <span className={styles.logoText}>ServisFlow</span>
        </Link>
        <nav aria-label="Ana menü" className={styles.nav}>
          {nav.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={styles.navItem}
            >
              <item.icon className={styles.navIcon} aria-hidden />
              <span className={styles.navLabel}>{item.label}</span>
            </NavLink>
          ))}
        </nav>
        <p className={styles.footer}>
          {shopName && <span className={styles.shopName}>{shopName}</span>}
          <span className={styles.user}>
            {`${account.name} · ${account.role}`}
          </span>
        </p>
      </div>
      <div className={styles.column}>
        <header className={styles.topBar}>
          <p className={styles.title}>{title}</p>
          {onSearch && <TopBarSearch onSearch={onSearch} />}
          <AccountMenu account={account} />
        </header>
        <main className={styles.main}>{children}</main>
      </div>
    </div>
  );
}

/** Genel arama tetikleyicisi (TextField görünümünde, Ctrl K) ve "Yeni kabul". */
function TopBarSearch({ onSearch }: { onSearch: () => void }) {
  return (
    <>
      <button
        type="button"
        className={styles.search}
        aria-keyshortcuts="Control+K"
        onClick={onSearch}
      >
        <Search className={styles.searchIcon} aria-hidden />
        <span className={styles.searchHint}>{SEARCH_LABEL}</span>
        <kbd className={styles.kbd} aria-hidden>
          Ctrl K
        </kbd>
      </button>
      {/* "Yeni kabul" önce aracı buldurur; kabul araç kartından başlar (FR-03, FR-05). */}
      <Button icon={Plus} label="Yeni kabul" onClick={onSearch} />
    </>
  );
}
