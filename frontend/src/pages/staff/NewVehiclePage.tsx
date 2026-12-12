import { Save } from "lucide-react";
import { useState, type FormEvent } from "react";
import {
  Link,
  useNavigate,
  useOutletContext,
  useSearchParams,
} from "react-router";
import { ApiError, errorMessage } from "../../api/client";
import {
  registerVehicle,
  searchCustomers,
  type CustomerKind,
  type VehicleIn,
} from "../../api/vehicles";
import { Button } from "../../components/Button/Button";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { TextField } from "../../components/TextField/TextField";
import { CUSTOMER_KIND_LABELS } from "../../labels";
import styles from "./NewVehiclePage.module.css";
import { canManageVehicles, type StaffContext } from "./StaffLayout";
import pageStyles from "./StaffPage.module.css";
import { useDebouncedSearch } from "./useDebouncedSearch";

type OwnerMode = "new" | "existing";
type FormError = { message: string; field?: string; existingId?: number };

const OWNER_MODES = [
  { value: "new", label: "Yeni müşteri" },
  { value: "existing", label: "Kayıtlı müşteri" },
] as const;
const KINDS = (["person", "company"] as const).map((value) => ({
  value,
  label: CUSTOMER_KIND_LABELS[value],
}));
const NO_OWNER: FormError = {
  message: "Sahip olarak kayıtlı bir müşteri seçin.",
  field: "owner",
};

const text = (form: FormData, name: string) => String(form.get(name) ?? "");
const optional = (form: FormData, name: string) =>
  text(form, name).trim() || null;

function toFormError(error: unknown): FormError {
  return error instanceof ApiError
    ? {
        message: error.message,
        field: error.field,
        existingId: error.existingId,
      }
    : { message: errorMessage(error) };
}

/**
 * Hızlı araç kaydı (P4, FR-04). Plaka, marka ve model zorunludur; şasi, model
 * yılı ve renk isteğe bağlıdır. Sahip kayıtlı müşterilerden seçilir ya da yeni
 * müşteri girilir; TCKN ve VKN sorulmaz (BR-07). Kurallar sunucudadır; hata
 * ait olduğu alanın altında, aynı plaka var olan araç kartına bağlantıyla
 * gösterilir. Kayıttan sonra kabul formu bu araçla açılır. Araç yönetme yetkisi olmayan
 * personel (teknisyen) formu görmez (ADR-009).
 */
export function NewVehiclePage() {
  const { me } = useOutletContext<StaffContext>();
  if (!canManageVehicles(me)) {
    return (
      <>
        <h1 className={pageStyles.pageTitle}>Yeni araç kaydı</h1>
        <p role="alert" className={pageStyles.alert}>
          Araç kaydını yalnız danışman ve servis sahibi açabilir.
        </p>
      </>
    );
  }
  return <NewVehicleForm />;
}

function NewVehicleForm() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  // Form açıkken aramadan yeni plaka gelirse plaka alanları yeniden kurulur;
  // `defaultValue` yalnız ilk kurulumda okunduğu için adres değeri kazanır.
  const prefill = params.toString();
  const [ownerMode, setOwnerMode] = useState<OwnerMode>("new");
  const [kind, setKind] = useState<CustomerKind>("person");
  const [customerId, setCustomerId] = useState<number>();
  const [error, setError] = useState<FormError>();
  const [submitting, setSubmitting] = useState(false);
  const errorFor = (field: string) =>
    error?.field === field ? error.message : undefined;

  function ownerFrom(form: FormData): VehicleIn["owner"] | undefined {
    if (ownerMode === "existing") {
      return customerId === undefined ? undefined : { customer_id: customerId };
    }
    return {
      full_name: text(form, "owner_full_name"),
      phone: text(form, "owner_phone"),
      kind,
      contact_consent: form.get("contact_consent") === "on",
    };
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const owner = ownerFrom(form);
    if (owner === undefined) {
      setError(NO_OWNER);
      return;
    }
    const year = text(form, "model_year").trim();
    setSubmitting(true);
    setError(undefined);
    try {
      const created = await registerVehicle({
        plate: text(form, "plate"),
        plate_foreign: form.get("plate_foreign") === "on",
        brand: text(form, "brand"),
        model: text(form, "model"),
        vin: optional(form, "vin"),
        model_year: year ? Number(year) : null,
        color: optional(form, "color"),
        owner,
      });
      await navigate(`/araclar/${created.id}/kabul`);
    } catch (caught) {
      setError(toFormError(caught));
      setSubmitting(false);
    }
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      <h1 className={pageStyles.pageTitle}>Yeni araç kaydı</h1>
      {error && <ErrorBanner error={error} />}
      <section className={pageStyles.panel} aria-labelledby="vehicle-title">
        <h2 id="vehicle-title" className={pageStyles.sectionTitle}>
          Araç
        </h2>
        <div className={styles.grid}>
          <TextField
            key={prefill}
            label="Plaka"
            name="plate"
            defaultValue={params.get("plaka") ?? ""}
            autoComplete="off"
            required
            errorText={errorFor("plate")}
          />
          <div className={styles.checkboxCell}>
            <Checkbox
              key={prefill}
              label="Yabancı plaka"
              name="plate_foreign"
              defaultChecked={params.get("yabanci") === "1"}
            />
          </div>
          <TextField
            label="Marka"
            name="brand"
            required
            errorText={errorFor("brand")}
          />
          <TextField
            label="Model"
            name="model"
            required
            errorText={errorFor("model")}
          />
          <TextField
            label="Şasi numarası (isteğe bağlı)"
            name="vin"
            autoComplete="off"
            errorText={errorFor("vin")}
          />
          <TextField
            label="Model yılı (isteğe bağlı)"
            name="model_year"
            type="number"
            inputMode="numeric"
            step={1}
            errorText={errorFor("model_year")}
          />
          <TextField
            label="Renk (isteğe bağlı)"
            name="color"
            errorText={errorFor("color")}
          />
        </div>
      </section>
      <section className={pageStyles.panel} aria-labelledby="owner-title">
        <h2 id="owner-title" className={pageStyles.sectionTitle}>
          Sahip
        </h2>
        <SegmentedControl
          legend="Sahip kim?"
          name="owner_mode"
          options={OWNER_MODES}
          value={ownerMode}
          onChange={setOwnerMode}
        />
        {ownerMode === "new" ? (
          <div className={styles.grid}>
            <TextField
              label="Ad soyad"
              name="owner_full_name"
              autoComplete="off"
              errorText={errorFor("owner.full_name")}
            />
            <TextField
              label="Telefon"
              name="owner_phone"
              type="tel"
              inputMode="tel"
              autoComplete="off"
              helper="5 ile başlayan 10 hane; baştaki 0 isteğe bağlı."
              errorText={errorFor("owner.phone")}
            />
            <SegmentedControl
              legend="Tür"
              name="owner_kind"
              options={KINDS}
              value={kind}
              onChange={setKind}
            />
            <div className={styles.checkboxCell}>
              <Checkbox label="İletişim izni var" name="contact_consent" />
            </div>
          </div>
        ) : (
          <CustomerPicker
            selected={customerId}
            onSelect={setCustomerId}
            errorText={errorFor("owner")}
          />
        )}
      </section>
      <div className={pageStyles.actions}>
        <Button type="submit" icon={Save} label="Kaydet" loading={submitting} />
        <Link to="/" className={pageStyles.linkButton}>
          Vazgeç
        </Link>
      </div>
    </form>
  );
}

function ErrorBanner({ error }: { error: FormError }) {
  return (
    <div role="alert" className={pageStyles.alert}>
      <p className={styles.alertText}>{error.message}</p>
      {error.existingId !== undefined && (
        <Link to={`/araclar/${error.existingId}`} className={pageStyles.link}>
          Mevcut araç kartını aç
        </Link>
      )}
    </div>
  );
}

/** Kayıtlı müşteriyi ad ya da telefonla arar ve sahip olarak seçtirir (FR-04). */
export function CustomerPicker({
  selected,
  onSelect,
  errorText,
}: {
  selected: number | undefined;
  onSelect: (id: number) => void;
  errorText: string | undefined;
}) {
  const [query, setQuery] = useState("");
  const results = useDebouncedSearch(query, searchCustomers);
  const customers = results.kind === "done" ? results.result : [];
  return (
    <div className={styles.picker}>
      <TextField
        label="Müşteri ara"
        helper="Ad ya da telefon; en az 2 karakter."
        autoComplete="off"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        errorText={errorText}
      />
      {results.kind === "failed" && (
        <p role="alert" className={pageStyles.alert}>
          {results.message}
        </p>
      )}
      {results.kind === "done" && customers.length === 0 && (
        <p className={pageStyles.muted}>Bu aramayla kayıtlı müşteri yok.</p>
      )}
      {customers.length > 0 && (
        <fieldset className={styles.choices}>
          <legend className={styles.choicesLegend}>Bulunan müşteriler</legend>
          {customers.map((customer) => (
            <label key={customer.id} className={styles.choice}>
              <input
                type="radio"
                name="customer_id"
                checked={selected === customer.id}
                onChange={() => onSelect(customer.id)}
              />
              {customer.full_name} · {customer.phone_masked} ·{" "}
              {CUSTOMER_KIND_LABELS[customer.kind]}
            </label>
          ))}
        </fieldset>
      )}
    </div>
  );
}
