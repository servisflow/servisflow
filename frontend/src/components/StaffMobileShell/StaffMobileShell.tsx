import { User } from "lucide-react";
import { useState, type ReactNode } from "react";
import { NavLink } from "react-router";
import { BottomSheet } from "../BottomSheet/BottomSheet";
import { AccountActions, type ShellAccount } from "../DesktopShell/AccountMenu";
import type { NavItem } from "../DesktopShell/DesktopShell";
import styles from "./StaffMobileShell.module.css";

type StaffMobileShellProps = {
  /** Mobil başlıktaki sayfa adı. */
  title: string;
  /** Alt menünün bağlantıları; "Profil" her zaman en sonda gelir. */
  nav: readonly NavItem[];
  account: ShellAccount;
  /** Başlığın sağındaki bağlam (ör. plaka ya da çalışma süresi). */
  trailing?: ReactNode;
  children: ReactNode;
};

/**
 * Personel mobil ekranı (Figma Template/StaffMobileShell, home): MobileHeader +
 * içerik + BottomNav. Teknisyen ve sahada danışman içindir. "Profil" ayrı bir
 * sayfa değildir; hesap eylemlerini ("Parolayı değiştir", "Çıkış yap") alt
 * sayfada açar. Yer işaretleri: başlık `header`, içerik `main`, alt menü `nav`
 * ("Alt menü"); seçili bölüm `aria-current="page"` ile okunur.
 */
export function StaffMobileShell({
  title,
  nav,
  account,
  trailing,
  children,
}: StaffMobileShellProps) {
  const [profileOpen, setProfileOpen] = useState(false);
  return (
    <div className={styles.shell}>
      <header className={styles.header}>
        <p className={styles.title}>{title}</p>
        {trailing}
      </header>
      <main className={styles.main}>{children}</main>
      <nav aria-label="Alt menü" className={styles.bottomNav}>
        {nav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            className={styles.tab}
          >
            <item.icon className={styles.tabIcon} aria-hidden />
            {item.label}
          </NavLink>
        ))}
        <button
          type="button"
          className={styles.tab}
          aria-haspopup="dialog"
          onClick={() => setProfileOpen(true)}
        >
          <User className={styles.tabIcon} aria-hidden />
          Profil
        </button>
      </nav>
      <BottomSheet
        open={profileOpen}
        onClose={() => setProfileOpen(false)}
        title="Profil"
      >
        <div className={styles.account}>
          <AccountActions account={account} />
        </div>
      </BottomSheet>
    </div>
  );
}
