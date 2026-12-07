import { useEffect, useState, type FormEvent } from "react";
import { useOutletContext } from "react-router";
import { errorMessage } from "../../api/client";
import {
  fetchSettings,
  saveSettings,
  type SettingsOut,
} from "../../api/settings";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { Card } from "../../components/Card/Card";
import { Select } from "../../components/Select/Select";
import { Tabs } from "../../components/Tabs/Tabs";
import { TextArea } from "../../components/TextArea/TextArea";
import { TextField } from "../../components/TextField/TextField";
import { NoticeLine, type Notice } from "./NoticeLine";
import styles from "./SettingsPage.module.css";
import type { StaffContext } from "./StaffLayout";
import { StaffSection } from "./StaffSection";

const VAT_OPTIONS = [0, 1, 10, 20].map((rate) => ({
  value: String(rate),
  label: `%${rate}`,
}));

/**
 * Sekmeler: UC-01'in iki bölümü (Figma S17, S17b). "Paketler ve kontrol
 * maddeleri" sekmesi UC-12 ile, e-Arşiv kartı UC-09 ile eklenir.
 */
const TABS = [
  { id: "service", label: "Servis ve fatura" },
  { id: "staff", label: "Personel" },
] as const;
type SettingsTab = (typeof TABS)[number]["id"];

/** Kayıtlı telefonu okunur yazar: 2125550000 -> 0212 555 00 00. */
export const formatPhone = (phone: string) =>
  `0${phone.slice(0, 3)} ${phone.slice(3, 6)} ${phone.slice(6, 8)} ${phone.slice(8)}`;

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

/**
 * Servis bilgileri ve varsayılanlar tek formdur; "Değişiklikleri kaydet" ikisini
 * birlikte gönderir. Alanlar denetimsizdir: "Vazgeç" formu son kayıtlı
 * değerlere döndürür.
 */
function ShopSettingsForm({ initial }: { initial: SettingsOut | null }) {
  const [saved, setSaved] = useState(initial);
  const [notice, setNotice] = useState<Notice>();
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true);
    setNotice(undefined);
    try {
      setSaved(
        await saveSettings({
          name: String(form.get("name")),
          phone: String(form.get("phone")),
          address: String(form.get("address")),
          hourly_rate_try: String(form.get("hourly_rate")),
          default_vat_rate: Number(form.get("vat")),
          promise_default: saved?.promise_default ?? "none",
        }),
      );
      setNotice({ kind: "success", text: "Servis bilgileri kaydedildi." });
    } catch (error) {
      setNotice({ kind: "error", text: errorMessage(error) });
    }
    setSaving(false);
  }

  return (
    <form
      className={styles.form}
      onSubmit={handleSubmit}
      onReset={() => setNotice(undefined)}
    >
      <NoticeLine notice={notice} />
      <div className={styles.columns}>
        <div className={styles.column}>
          <Card title="Servis bilgileri" padding="lg">
            <div className={styles.fields}>
              <div className={styles.pair}>
                <TextField
                  label="Servis adı"
                  name="name"
                  defaultValue={saved?.name}
                  required
                />
                <TextField
                  label="Telefon"
                  name="phone"
                  type="tel"
                  helper="Ör. 0212 555 00 00"
                  defaultValue={saved ? formatPhone(saved.phone) : undefined}
                  required
                />
              </div>
              <TextArea
                label="Adres"
                name="address"
                rows={3}
                defaultValue={saved?.address}
                required
              />
            </div>
          </Card>
          <Card
            title="Varsayılanlar"
            subtitle="Yeni kalemlere yazılır; kayıtlı kalemler değişmez"
            padding="lg"
          >
            <div className={styles.pair}>
              <TextField
                label="Saat ücreti"
                name="hourly_rate"
                inputMode="numeric"
                pattern="[0-9]+"
                title="Tam TL yazın, ör. 1500. Kuruş girilmez."
                helper="Tam TL · 1 – 1.000.000 ₺"
                defaultValue={saved?.hourly_rate_try}
                required
              />
              {/* React, select'in varsayılanını ilk çizimden sonra değiştirmez;
                  kayıttan sonra "Vazgeç" yeni değere dönsün diye yeniden kurulur. */}
              <Select
                key={saved?.default_vat_rate}
                label="KDV oranı"
                name="vat"
                options={VAT_OPTIONS}
                helper="%0, %1, %10 ya da %20"
                defaultValue={String(saved?.default_vat_rate ?? 20)}
              />
            </div>
          </Card>
        </div>
        <div className={styles.aside}>
          <Banner tone="info" title="Bu sayfayı yalnız servis sahibi açar">
            Danışman ve teknisyen ayarları göremez.
          </Banner>
        </div>
      </div>
      <div className={styles.actions}>
        <Button type="reset" variant="secondary" label="Vazgeç" />
        <Button type="submit" label="Değişiklikleri kaydet" loading={saving} />
      </div>
    </form>
  );
}
