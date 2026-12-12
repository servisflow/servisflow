import { ClipboardCheck, FileText } from "lucide-react";
import { useState, type FormEvent } from "react";
import {
  Link,
  useNavigate,
  useOutletContext,
  useParams,
  useSearchParams,
} from "react-router";
import type { MeOut } from "../../api/auth";
import { ApiError, errorMessage } from "../../api/client";
import { createIntake } from "../../api/intake";
import type { VehicleCard } from "../../api/vehicles";
import { Button } from "../../components/Button/Button";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { PhotoTile } from "../../components/PhotoTile/PhotoTile";
import { TextArea } from "../../components/TextArea/TextArea";
import { TextField } from "../../components/TextField/TextField";
import { PHOTO_ANGLE_LABELS, type IntakeAngle } from "../../labels";
import styles from "./IntakePage.module.css";
import type { StaffContext } from "./StaffLayout";
import pageStyles from "./StaffPage.module.css";
import { formatDate, formatKm, useVehicleCard } from "./useVehicleCard";

type FormError = { message: string; field?: string; existingId?: number };
type Photos = Record<IntakeAngle, File[]>;

const REQUIRED: IntakeAngle[] = ["front", "rear", "left", "right"];
/** Sunucunun gerekçe sınırıyla aynı (BR-08). */
const KM_REASON_MAX = 200;
const NO_PHOTOS: Photos = {
  front: [],
  rear: [],
  left: [],
  right: [],
  damage: [],
};
const DECLARATION =
  "Aracı yukarıdaki kilometre, şikâyet ve fotoğraflardaki durumuyla teslim ettim." +
  " Bilgilerin doğru olduğunu onaylıyorum.";

/** Kabul eylemi bu izinle görünür (ADR-009; yalnız görünüm, asıl denetim sunucuda). */
const canCreateIntake = (me: MeOut) => me.permissions.includes("create_intake");

function toFormError(error: unknown): FormError {
  return error instanceof ApiError
    ? {
        message: error.message,
        field: error.field,
        existingId: error.existingId,
      }
    : { message: errorMessage(error) };
}

/** Sunucunun eksik açı mesajıyla aynı; dosyalar boşuna yüklenmesin diye önce burada. */
function missingPhotos(photos: Photos): FormError | undefined {
  const missing = REQUIRED.filter((angle) => photos[angle].length === 0);
  if (missing.length === 0) {
    return undefined;
  }
  const names = missing.map((angle) => PHOTO_ANGLE_LABELS[angle].toLowerCase());
  return {
    message: `Zorunlu fotoğraflar eksik: ${names.join(", ")}.`,
    field: "photos",
  };
}

function intakeForm(form: FormData, photos: Photos, lowKm: boolean) {
  const data = new FormData();
  for (const name of ["km_in", "complaint", "handed_over_by"]) {
    data.set(name, String(form.get(name) ?? ""));
  }
  data.set("declaration_accepted", String(form.get("declaration") === "on"));
  if (lowKm) {
    data.set("km_reason", String(form.get("km_reason") ?? ""));
  }
  for (const [angle, files] of Object.entries(photos)) {
    for (const file of files) {
      data.append(`photo_${angle}`, file);
    }
  }
  return data;
}

/**
 * Dijital araç kabulü (S4, UC-03, FR-05). Giriş km'si, şikâyet, ön, arka, sol
 * ve sağ fotoğrafları (hasar isteğe bağlı), teslim edenin adı ve beyan. Km son
 * okumadan düşükse gerekçe alanı açılır (BR-08). Kaydedince teslim zamanını
 * sistem atar, belge kilitlenir ve Açık iş emri açılır. Açık iş emri olan
 * araçta form yerine o iş emrine bağlantı görünür.
 */
export function IntakePage() {
  const { me } = useOutletContext<StaffContext>();
  const { id = "" } = useParams();
  if (!canCreateIntake(me)) {
    return (
      <>
        <h1 className={pageStyles.pageTitle}>Araç kabulü</h1>
        <p role="alert" className={pageStyles.alert}>
          Araç kabulünü yalnız danışman ve servis sahibi yapabilir.
        </p>
      </>
    );
  }
  return <IntakeLoader id={id} />;
}

function IntakeLoader({ id }: { id: string }) {
  const loaded = useVehicleCard(id);
  if (loaded.kind === "failed") {
    return (
      <p role="alert" className={pageStyles.alert}>
        {loaded.message}
      </p>
    );
  }
  if (loaded.kind === "loading") {
    return <p className={pageStyles.muted}>Araç bilgisi yükleniyor…</p>;
  }
  const { card } = loaded;
  const open = card.open_work_order;
  return (
    <div className={styles.page}>
      <h1 className={pageStyles.pageTitle}>Araç kabulü</h1>
      <VehicleSummary card={card} />
      {open ? (
        <div role="alert" className={pageStyles.alert}>
          <p className={styles.alertText}>
            {`Bu aracın açık iş emri var (${open.number}). Açık iş emri teslim edilmeden ya da iptal edilmeden yeni kabul başlatılamaz.`}
          </p>
          <Link to={`/is-emirleri/${open.id}`} className={pageStyles.link}>
            Açık iş emrini aç
          </Link>
        </div>
      ) : (
        <IntakeForm card={card} />
      )}
    </div>
  );
}

function VehicleSummary({ card }: { card: VehicleCard }) {
  const title = [card.brand, card.model, card.model_year]
    .filter(Boolean)
    .join(" ");
  return (
    <section className={pageStyles.panel} aria-label="Araç">
      <div className={styles.vehicle}>
        <LicensePlate
          plate={card.plate}
          size="lg"
          region={card.plate_foreign ? "foreign" : "tr"}
        />
        <div>
          <p className={styles.vehicleTitle}>{title}</p>
          <p className={pageStyles.muted}>{card.owner.full_name}</p>
        </div>
      </div>
    </section>
  );
}

function IntakeForm({ card }: { card: VehicleCard }) {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const appointmentId = params.get("randevu");
  const [km, setKm] = useState("");
  const [photos, setPhotos] = useState<Photos>(NO_PHOTOS);
  const [error, setError] = useState<FormError>();
  const [submitting, setSubmitting] = useState(false);
  // Kart açıldıktan sonra başka bir kabul daha yüksek km kaydetmiş olabilir;
  // sunucu gerekçe isterse alan açık kalır (BR-08).
  const [reasonAsked, setReasonAsked] = useState(false);
  const last = card.last_reading;
  const lowKm =
    reasonAsked || (last !== null && km.trim() !== "" && Number(km) < last.km);
  const errorFor = (field: string) =>
    error?.field === field ? error.message : undefined;
  // Yeni fotoğraf seçilince fotoğraf hatası kalkar; denetim kayıtta yeniden yapılır.
  const choose = (angle: IntakeAngle) => (files: File[]) => {
    setPhotos((current) => ({ ...current, [angle]: files }));
    setError((current) =>
      current?.field?.startsWith("photos") ? undefined : current,
    );
  };

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const missing = missingPhotos(photos);
    if (missing) {
      setError(missing);
      return;
    }
    const data = intakeForm(new FormData(event.currentTarget), photos, lowKm);
    // Randevudan başlayan kabul randevuya bağlanır (FR-05, FR-16).
    if (appointmentId) {
      data.append("appointment_id", appointmentId);
    }
    setSubmitting(true);
    setError(undefined);
    try {
      const created = await createIntake(card.id, data);
      await navigate(`/is-emirleri/${created.work_order_id}`);
    } catch (caught) {
      const failed = toFormError(caught);
      setReasonAsked((asked) => asked || failed.field === "km_reason");
      setError(failed);
      setSubmitting(false);
    }
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit} noValidate>
      {error && <ErrorBanner error={error} />}
      <div className={styles.columns}>
        <div className={styles.column}>
          <section className={pageStyles.panel} aria-labelledby="km-title">
            <h2 id="km-title" className={pageStyles.sectionTitle}>
              Giriş bilgileri
            </h2>
            <TextField
              label="Giriş km"
              name="km_in"
              type="number"
              inputMode="numeric"
              min={0}
              step={1}
              value={km}
              onChange={(event) => setKm(event.target.value)}
              helper={
                last
                  ? `Son okuma ${formatKm(last.km)} (${formatDate(last.read_at)})`
                  : "Bu aracın km kaydı yok."
              }
              errorText={errorFor("km_in")}
            />
            {lowKm && (
              <TextField
                label="Düşük km gerekçesi"
                name="km_reason"
                maxLength={KM_REASON_MAX}
                helper="Km son okumadan düşük. Örnek: gösterge değişimi."
                errorText={errorFor("km_reason")}
              />
            )}
          </section>
          <section
            className={pageStyles.panel}
            aria-labelledby="complaint-title"
          >
            <h2 id="complaint-title" className={pageStyles.sectionTitle}>
              Müşterinin şikâyeti
            </h2>
            <TextArea
              label="Şikâyet"
              name="complaint"
              helper="Müşterinin kendi sözleriyle."
              errorText={errorFor("complaint")}
            />
          </section>
        </div>
        <div className={styles.column}>
          <PhotoSection
            photos={photos}
            choose={choose}
            errorFor={errorFor}
            onClearDamage={() => choose("damage")([])}
          />
          <section
            className={pageStyles.panel}
            aria-labelledby="handover-title"
          >
            <h2 id="handover-title" className={pageStyles.sectionTitle}>
              Aracı teslim eden
            </h2>
            <TextField
              label="Teslim edenin adı"
              name="handed_over_by"
              defaultValue={card.owner.full_name}
              autoComplete="off"
              errorText={errorFor("handed_over_by")}
            />
            <p className={pageStyles.notice}>{DECLARATION}</p>
            <Checkbox label="Beyanı okudum, onaylıyorum" name="declaration" />
            {errorFor("declaration_accepted") && (
              <p className={styles.fieldError}>
                {errorFor("declaration_accepted")}
              </p>
            )}
          </section>
        </div>
      </div>
      <div className={`${pageStyles.panel} ${styles.footer}`}>
        <p className={pageStyles.muted}>
          Kaydedince teslim zamanı atanır ve kabul belgesi kilitlenir; sonradan
          değiştirilemez. İş emri Açık durumunda açılır.
        </p>
        <div className={pageStyles.actions}>
          <Link to={`/araclar/${card.id}`} className={pageStyles.linkButton}>
            Vazgeç
          </Link>
          <Button
            type="submit"
            icon={ClipboardCheck}
            label="Kabul et ve iş emri aç"
            loading={submitting}
          />
        </div>
      </div>
    </form>
  );
}

function PhotoSection({
  photos,
  choose,
  errorFor,
  onClearDamage,
}: {
  photos: Photos;
  choose: (angle: IntakeAngle) => (files: File[]) => void;
  errorFor: (field: string) => string | undefined;
  onClearDamage: () => void;
}) {
  const done = REQUIRED.filter((angle) => photos[angle].length > 0).length;
  return (
    <section className={pageStyles.panel} aria-labelledby="photos-title">
      <div>
        <h2 id="photos-title" className={pageStyles.sectionTitle}>
          Fotoğraflar
        </h2>
        <p className={pageStyles.muted}>
          {`${done}/4 zorunlu açı tamam · hasar varsa ekleyin`}
        </p>
      </div>
      {errorFor("photos") && (
        <p className={styles.fieldError}>{errorFor("photos")}</p>
      )}
      <div className={styles.photos}>
        {REQUIRED.map((angle) => (
          <PhotoField
            key={angle}
            angle={angle}
            files={photos[angle]}
            onSelect={choose(angle)}
            errorText={errorFor(`photos.${angle}`)}
          />
        ))}
        <PhotoField
          angle="damage"
          files={photos.damage}
          onSelect={choose("damage")}
          errorText={errorFor("photos.damage")}
        />
      </div>
      {photos.damage.length > 0 && (
        <Button
          variant="ghost"
          label="Hasar fotoğraflarını kaldır"
          onClick={onClearDamage}
        />
      )}
    </section>
  );
}

function PhotoField({
  angle,
  files,
  onSelect,
  errorText,
}: {
  angle: IntakeAngle;
  files: File[];
  onSelect: (files: File[]) => void;
  errorText: string | undefined;
}) {
  const damage = angle === "damage";
  const label = PHOTO_ANGLE_LABELS[angle];
  return (
    <PhotoTile
      label={damage ? "Hasar (isteğe bağlı)" : label}
      inputLabel={damage ? "Hasar fotoğrafları" : `${label} fotoğrafı`}
      files={files}
      required={!damage}
      multiple={damage}
      errorText={errorText}
      onSelect={onSelect}
    />
  );
}

function ErrorBanner({ error }: { error: FormError }) {
  return (
    <div role="alert" className={pageStyles.alert}>
      <p className={styles.alertText}>{error.message}</p>
      {error.existingId !== undefined && (
        <Link
          to={`/is-emirleri/${error.existingId}`}
          className={pageStyles.link}
        >
          <FileText className={pageStyles.linkIcon} aria-hidden />
          Açık iş emrini aç
        </Link>
      )}
    </div>
  );
}
