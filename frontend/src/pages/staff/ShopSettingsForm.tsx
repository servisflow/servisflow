import { useState, type FormEvent } from "react";
import { errorMessage } from "../../api/client";
import {
  saveSettings,
  type SettingsIn,
  type SettingsOut,
} from "../../api/settings";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { Card } from "../../components/Card/Card";
import { Select } from "../../components/Select/Select";
import { TextArea } from "../../components/TextArea/TextArea";
import { TextField } from "../../components/TextField/TextField";
import { NoticeLine, type Notice } from "./NoticeLine";
import styles from "./SettingsPage.module.css";
import { formatDateTime } from "./workOrderFormat";

type Saved = SettingsOut | null;

const VAT_OPTIONS = [0, 1, 10, 20].map((rate) => ({
  value: String(rate),
  label: `%${rate}`,
}));

/** Teslim sözü varsayılanı (BR-28); değerler sunucunun kod değerleridir. */
const PROMISE_OPTIONS = [
  { value: "none", label: "Yok" },
  { value: "same_day_18", label: "Aynı gün 18:00" },
  { value: "next_day_12", label: "Ertesi gün 12:00" },
  { value: "next_day_18", label: "Ertesi gün 18:00" },
] as const;

/** Kayıtlı isteğe bağlı değer; null alanı boş bırakır. */
const stored = (value: string | null | undefined) => value ?? undefined;

/** Kayıtlı telefonu okunur yazar: 2125550000 -> 0212 555 00 00. */
export const formatPhone = (phone: string) =>
  `0${phone.slice(0, 3)} ${phone.slice(3, 6)} ${phone.slice(6, 8)} ${phone.slice(8)}`;

/**
 * Formdan API gövdesi. VKN ekrana yalnız maskeli gelir (BR-20): alan maskeli
 * değeri taşıyorsa VKN değişmemiştir ve null gider; boş alan VKN'yi siler.
 */
function toSettingsIn(form: FormData, saved: Saved): SettingsIn {
  const text = (name: string) => String(form.get(name) ?? "");
  const vkn = text("vkn");
  return {
    name: text("name"),
    phone: text("phone"),
    address: text("address"),
    hourly_rate_try: text("hourly_rate"),
    default_vat_rate: Number(form.get("vat")),
    city_district: text("city_district"),
    legal_name: text("legal_name"),
    tax_office: text("tax_office"),
    vkn: saved?.vkn_masked && vkn === saved.vkn_masked ? null : vkn,
    invoice_prefix: text("invoice_prefix"),
    promise_default: text("promise_default"),
  };
}

/**
 * Servis ve fatura sekmesi (FR-02; Figma S17): servis bilgileri, varsayılanlar
 * ve fatura seri öneki tek formdur; "Değişiklikleri kaydet" hepsini birlikte
 * gönderir. Alanlar denetimsizdir: "Vazgeç" formu son kayıtlı değerlere
 * döndürür. Kayıttan sonra alanlar sunucunun yanıtıyla yeniden kurulur.
 */
export function ShopSettingsForm({ initial }: { initial: Saved }) {
  const [saved, setSaved] = useState(initial);
  const [revision, setRevision] = useState(0);
  const [notice, setNotice] = useState<Notice>();
  const [saving, setSaving] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSaving(true);
    setNotice(undefined);
    try {
      setSaved(await saveSettings(toSettingsIn(form, saved)));
      setRevision(revision + 1);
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
      <div key={revision} className={styles.columns}>
        <div className={styles.column}>
          <ServiceCard saved={saved} />
          <DefaultsCard saved={saved} />
        </div>
        <div className={styles.aside}>
          <InvoiceCard saved={saved} />
          <AccessBanner saved={saved} />
        </div>
      </div>
      <div className={styles.actions}>
        <Button type="reset" variant="secondary" label="Vazgeç" />
        <Button type="submit" label="Değişiklikleri kaydet" loading={saving} />
      </div>
    </form>
  );
}

function ServiceCard({ saved }: { saved: Saved }) {
  return (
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
        <div className={styles.pair}>
          <TextField
            label="Ticari unvan"
            name="legal_name"
            defaultValue={stored(saved?.legal_name)}
          />
          <TextField
            label="Vergi dairesi"
            name="tax_office"
            defaultValue={stored(saved?.tax_office)}
          />
        </div>
        <div className={styles.pair}>
          <TextField
            label="VKN"
            name="vkn"
            inputMode="numeric"
            autoComplete="off"
            helper="Faturada satıcı kimliği · 10 hane; kayıtlı numara maskeli görünür"
            defaultValue={stored(saved?.vkn_masked)}
          />
          <TextField
            label="İl / ilçe"
            name="city_district"
            defaultValue={stored(saved?.city_district)}
          />
        </div>
        <TextArea
          label="Açık adres"
          name="address"
          rows={3}
          defaultValue={saved?.address}
          required
        />
      </div>
    </Card>
  );
}

function DefaultsCard({ saved }: { saved: Saved }) {
  return (
    <Card
      title="Varsayılanlar"
      subtitle="Yeni kalemlere ve kabulde açılan iş emrine yazılır; kayıtlı kayıtlar değişmez"
      padding="lg"
    >
      <div className={styles.fields}>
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
          <Select
            label="KDV oranı"
            name="vat"
            options={VAT_OPTIONS}
            helper="%0, %1, %10 ya da %20"
            defaultValue={String(saved?.default_vat_rate ?? 20)}
          />
        </div>
        <div className={styles.pair}>
          {/* Salt okunur: numaralama kabulde yapılır; alan yalnız gösterir.
              Devre dışı görünüm yardım metnini okunmaz kılardı (kontrast). */}
          <TextField
            label="İş emri numarası"
            name="next_number"
            helper="Sıradaki numara · yıl başında 0001'den başlar"
            defaultValue={saved?.next_work_order_number}
            readOnly
          />
          <Select
            label="Teslim sözü varsayılanı"
            name="promise_default"
            options={PROMISE_OPTIONS}
            helper="Kabulde iş emrinin söz verilen zamanı olur"
            defaultValue={saved?.promise_default ?? "none"}
          />
        </div>
      </div>
    </Card>
  );
}

/** e-Arşiv kartı: UC-01 yalnız seri önekini yazar; entegratör ve ortam UC-09'dadır. */
function InvoiceCard({ saved }: { saved: Saved }) {
  return (
    <Card
      title="e-Arşiv fatura"
      subtitle="Fatura teslim edilen iş emrinin onaylı kalemlerinden üretilir"
      padding="lg"
    >
      <TextField
        label="Fatura seri öneki"
        name="invoice_prefix"
        autoComplete="off"
        maxLength={3}
        helper="3 harf ya da rakam · fatura no: önek + yıl + 9 hane sıra"
        defaultValue={stored(saved?.invoice_prefix)}
      />
    </Card>
  );
}

function AccessBanner({ saved }: { saved: Saved }) {
  return (
    <Banner tone="info" title="Bu sayfayı yalnız servis sahibi açar">
      Danışman ve teknisyen ayarları göremez. Ayarlar kaydedenin adıyla
      saklanır.
      {saved?.updated_by_name && saved.updated_at && (
        <>
          {" "}
          {`Son kayıt: ${saved.updated_by_name} · ${formatDateTime(saved.updated_at)}`}
        </>
      )}
    </Banner>
  );
}
