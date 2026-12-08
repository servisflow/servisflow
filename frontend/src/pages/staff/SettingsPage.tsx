import { useEffect, useState } from "react";
import { useOutletContext } from "react-router";
import { errorMessage } from "../../api/client";
import { fetchSettings, type SettingsOut } from "../../api/settings";
import { Banner } from "../../components/Banner/Banner";
import { Tabs } from "../../components/Tabs/Tabs";
import styles from "./SettingsPage.module.css";
import { ShopSettingsForm } from "./ShopSettingsForm";
import type { StaffContext } from "./StaffLayout";
import { StaffSection } from "./StaffSection";

/**
 * Sekmeler: UC-01'in iki bölümü (Figma S17, S17b). "Paketler ve kontrol
 * maddeleri" sekmesi UC-12 ile, e-Arşiv kartı UC-09 ile eklenir.
 */
const TABS = [
  { id: "service", label: "Servis ve fatura" },
  { id: "staff", label: "Personel" },
] as const;
type SettingsTab = (typeof TABS)[number]["id"];

/**
 * Ayarlar (FR-02; Figma S17, S17b): servis bilgileri, varsayılanlar ve
 * personel. Yalnız yönetici açar; yetkiyi sunucu da denetler (ADR-009). Oturum
 * ve yönlendirme personel kabuğundadır (StaffLayout). Sayfa adı üst çubukta
 * görünür; h1 yalnız ekran okuyucu içindir.
 */
export function SettingsPage() {
  const { me } = useOutletContext<StaffContext>();
  const [tab, setTab] = useState<SettingsTab>("service");
  const allowed = me.permissions.includes("manage_settings");
  return (
    <div className={styles.page}>
      <h1 className={styles.visuallyHidden}>Ayarlar</h1>
      {!allowed && (
        <Banner tone="danger">Bu sayfayı yalnız servis sahibi açabilir.</Banner>
      )}
      {allowed && (
        <Tabs label="Ayarlar" tabs={TABS} value={tab} onChange={setTab}>
          {tab === "service" ? <ShopSettingsSection /> : <StaffSection />}
        </Tabs>
      )}
    </div>
  );
}

type Loaded =
  | { kind: "loading" }
  | { kind: "ready"; settings: SettingsOut | null }
  | { kind: "failed"; message: string };

function ShopSettingsSection() {
  const [loaded, setLoaded] = useState<Loaded>({ kind: "loading" });

  useEffect(() => {
    let active = true;
    fetchSettings().then(
      (settings) => active && setLoaded({ kind: "ready", settings }),
      (error: unknown) =>
        active && setLoaded({ kind: "failed", message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, []);

  return (
    <div aria-busy={loaded.kind === "loading"}>
      {loaded.kind === "failed" && (
        <Banner tone="danger">{loaded.message}</Banner>
      )}
      {loaded.kind === "ready" && (
        <ShopSettingsForm initial={loaded.settings} />
      )}
    </div>
  );
}
