import { ArrowLeft } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router";
import { errorMessage } from "../../api/client";
import {
  fetchSettings,
  saveSettings,
  type SettingsOut,
} from "../../api/settings";
import { Button } from "../../components/Button/Button";
import { Select } from "../../components/Select/Select";
import { TextField } from "../../components/TextField/TextField";
import { NoticeLine, type Notice } from "./NoticeLine";
import styles from "./SettingsPage.module.css";
import { StaffSection } from "./StaffSection";
import { useStaffSession } from "./useStaffSession";

const VAT_OPTIONS = [0, 1, 10, 20].map((rate) => ({
  value: String(rate),
  label: `%${rate}`,
}));

/** Kayıtlı telefonu okunur yazar: 2125550000 -> 0212 555 00 00. */
export const formatPhone = (phone: string) =>
  `0${phone.slice(0, 3)} ${phone.slice(3, 6)} ${phone.slice(6, 8)} ${phone.slice(8)}`;

/**
 * Ayarlar (P11, FR-02): servis bilgileri, varsayılanlar ve personel. Yalnız
 * yönetici açar; yetkiyi sunucu da denetler (ADR-009). Figma tasarımı yok;
 * ekran tasarım sistemi bileşenleri ve token'larıyla kuruldu.
 */
export function SettingsPage() {
  const session = useStaffSession();
  if (session.kind === "signedOut") {
    return <Navigate to="/giris" replace />;
  }
  if (session.kind === "signedIn" && session.me.must_change_password) {
    return <Navigate to="/parola" replace />;
  }
  const allowed =
    session.kind === "signedIn" &&
    session.me.permissions.includes("manage_settings");
  return (
    <main className={styles.page} aria-busy={session.kind === "loading"}>
      <header className={styles.header}>
        <h1 className={styles.title}>Ayarlar</h1>
        <Link to="/" className={styles.link}>
          <ArrowLeft className={styles.linkIcon} aria-hidden />
          Ana sayfa
        </Link>
      </header>
      {session.kind === "failed" && (
        <p role="alert" className={styles.alert}>
          {session.message}
        </p>
      )}
      {session.kind === "signedIn" && !allowed && (
        <p role="alert" className={styles.alert}>
          Bu sayfayı yalnız yönetici açabilir.
        </p>
      )}
      {allowed && (
        <>
          <ShopSettingsSection />
          <StaffSection />
        </>
      )}
    </main>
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
    <section
      className={styles.section}
      aria-labelledby="servis-bilgileri"
      aria-busy={loaded.kind === "loading"}
    >
      <h2 id="servis-bilgileri" className={styles.sectionTitle}>
        Servis bilgileri
      </h2>
      {loaded.kind === "failed" && (
        <p role="alert" className={styles.alert}>
          {loaded.message}
        </p>
      )}
      {loaded.kind === "ready" && (
        <ShopSettingsForm initial={loaded.settings} />
      )}
    </section>
  );
}

function ShopSettingsForm({ initial }: { initial: SettingsOut | null }) {
  const [notice, setNotice] = useState<Notice>();
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true);
    setNotice(undefined);
    try {
      await saveSettings({
        name: String(form.get("name")),
        phone: String(form.get("phone")),
        address: String(form.get("address")),
        hourly_rate_try: String(form.get("hourly_rate")),
        default_vat_rate: Number(form.get("vat")),
      });
      setNotice({ kind: "success", text: "Servis bilgileri kaydedildi." });
    } catch (error) {
      setNotice({ kind: "error", text: errorMessage(error) });
    }
    setSaving(false);
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      <NoticeLine notice={notice} />
      <div className={styles.grid}>
        <TextField
          label="Servis adı"
          name="name"
          defaultValue={initial?.name}
          required
        />
        <TextField
          label="Telefon"
          name="phone"
          type="tel"
          helper="Ör. 0212 555 00 00"
          defaultValue={initial ? formatPhone(initial.phone) : undefined}
          required
        />
        <TextField
          label="Adres"
          name="address"
          defaultValue={initial?.address}
          required
        />
        <TextField
          label="Varsayılan saat ücreti (TL)"
          name="hourly_rate"
          inputMode="numeric"
          pattern="[0-9]+"
          title="Tam TL yazın, ör. 1500. Kuruş girilmez."
          helper="Tam TL, 1–1.000.000."
          defaultValue={initial?.hourly_rate_try}
          required
        />
        <Select
          label="Varsayılan KDV oranı"
          name="vat"
          options={VAT_OPTIONS}
          defaultValue={String(initial?.default_vat_rate ?? 20)}
        />
      </div>
      <div className={styles.actions}>
        <Button type="submit" label="Kaydet" loading={saving} />
      </div>
    </form>
  );
}
