import { KeyRound, Settings } from "lucide-react";
import { Link, useOutletContext } from "react-router";
import { BoardPage } from "./BoardPage";
import { MyJobsPage } from "./MyJobsPage";
import type { StaffContext } from "./StaffLayout";
import styles from "./StaffPage.module.css";

/**
 * Personelin ilk ekranı (FR-01). Yönetici ve danışman atölye panosunu görür
 * (FR-08); panoyu göremeyen personel (teknisyen) "İşlerim"i görür (FR-09).
 * Ayar yetkisi olan ayarlara, herkes parola ekranına gider (FR-02).
 */
export function HomePage() {
  const { me, openSearch } = useOutletContext<StaffContext>();
  return (
    <>
      {me.permissions.includes("view_board") ? (
        <BoardPage openSearch={openSearch} />
      ) : (
        <MyJobsPage />
      )}
      <nav aria-label="Hesap" className={styles.links}>
        {me.permissions.includes("manage_settings") && (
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
    </>
  );
}
