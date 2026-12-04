import { KeyRound, Plus, Search, Settings } from "lucide-react";
import { Link, useOutletContext } from "react-router";
import { Button } from "../../components/Button/Button";
import { canManageVehicles, type StaffContext } from "./StaffLayout";
import styles from "./StaffPage.module.css";

/**
 * Personelin ilk ekranı. Danışman ve yönetici buradan araç arar ya da yeni araç
 * kaydeder (UC-02). Ayar yetkisi olan ayarlara, herkes parola ekranına gider
 * (FR-02). Role göre ilk ekranlar (atölye panosu, işlerim) UC-04 ve UC-05
 * dallarında gelir.
 */
export function HomePage() {
  const { me, openSearch } = useOutletContext<StaffContext>();
  return (
    <section className={styles.panel} aria-labelledby="home-title">
      <h1 id="home-title" className={styles.title}>
        Hoş geldiniz, {me.full_name}
      </h1>
      {canManageVehicles(me) && (
        <>
          <p className={styles.muted}>
            Aracı plaka, şasi numarasının son 6 hanesi, telefon ya da müşteri
            adıyla bulun. Kısayol: Ctrl K.
          </p>
          <div className={styles.actions}>
            <Button icon={Search} label="Araç ara" onClick={openSearch} />
            <Link to="/araclar/yeni" className={styles.linkButton}>
              <Plus className={styles.linkIcon} aria-hidden />
              Yeni araç kaydı
            </Link>
          </div>
        </>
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
    </section>
  );
}
