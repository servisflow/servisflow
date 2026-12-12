import { Plus, Trash2 } from "lucide-react";
import { useEffect, useId, useState, type FormEvent } from "react";
import { fetchCheckItems, type CheckItemOut } from "../../api/catalog";
import { syncManager } from "../../sync/manager";
import { ApiError, errorMessage } from "../../api/client";
import {
  addFinding,
  proposeLine,
  type FindingOut,
  type JobOut,
  type ProposalIn,
} from "../../api/jobs";
import { Button } from "../../components/Button/Button";
import { Chip } from "../../components/Chip/Chip";
import { PhotoTile } from "../../components/PhotoTile/PhotoTile";
import { Select } from "../../components/Select/Select";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { TextArea } from "../../components/TextArea/TextArea";
import { TextField } from "../../components/TextField/TextField";
import {
  FINDING_COLOR_LABELS,
  findingLabel,
  LINE_KIND_LABELS,
  type FindingColor,
} from "../../labels";
import styles from "./FindingForm.module.css";
import lineStyles from "./LineItems.module.css";
import pageStyles from "./StaffPage.module.css";
import { parseNumber, readBack } from "./workOrderFormat";

type Apply = (job: JobOut) => void;

const COLORS = Object.keys(FINDING_COLOR_LABELS) as FindingColor[];
// KT-2: bu renklerde not ve en az bir fotoğraf zorunludur (BR-13).
const NEEDS_EVIDENCE = new Set<FindingColor>(["soon", "urgent"]);
const FINDING_FIELDS = ["color", "check_item_id", "note", "photos"] as const;
type FindingField = (typeof FINDING_FIELDS)[number];

/** Sunucunun alan hatası alanın altına, diğer hata formun altına yazılır. */
function splitError<F extends string>(failure: unknown, fields: readonly F[]) {
  const field = failure instanceof ApiError ? failure.field : undefined;
  return field && (fields as readonly string[]).includes(field)
    ? { field: field as F, message: errorMessage(failure) }
    : { message: errorMessage(failure) };
}

/**
 * Bulgu ekle (S8; FR-10, BR-13). Renk zorunludur; sarı ve kırmızıda not ve
 * en az bir fotoğraf gerekir (KT-2). Telefonda fotoğraf kutusu kamerayı açar;
 * her çekim listeye eklenir. Asıl denetim sunucudadır.
 */
export function FindingForm({ job, onSaved }: { job: JobOut; onSaved: Apply }) {
  const [color, setColor] = useState<FindingColor>();
  const [note, setNote] = useState("");
  const [checkItem, setCheckItem] = useState("");
  const [photos, setPhotos] = useState<File[]>([]);
  const [errors, setErrors] = useState<Partial<Record<FindingField, string>>>(
    {},
  );
  const [formError, setFormError] = useState<string>();
  const [saved, setSaved] = useState(false);
  const [queued, setQueued] = useState(false);
  const [saving, setSaving] = useState(false);
  const required = color !== undefined && NEEDS_EVIDENCE.has(color);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setErrors({});
    setFormError(undefined);
    setSaved(false);
    setQueued(false);
    const data = new FormData();
    data.set("color", color ?? "");
    data.set("note", note);
    if (checkItem) data.set("check_item_id", checkItem);
    photos.forEach((photo) => data.append("photos", photo));
    setSaving(true);
    const reset = () => {
      setColor(undefined);
      setNote("");
      setCheckItem("");
      setPhotos([]);
    };
    try {
      if (!navigator.onLine) throw new ApiError(0, "Çevrimdışı");
      const next = await addFinding(job.id, data);
      reset();
      setSaved(true);
      onSaved(next);
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 0) {
        // Çevrimdışı: bulgu fotoğraflarıyla kuyruğa girer (BR-23, UC-14).
        await queueFinding(job, color, note, checkItem, photos);
        reset();
        setQueued(true);
        return;
      }
      const error = splitError(failure, FINDING_FIELDS);
      if (error.field) {
        setErrors({ [error.field]: error.message });
      } else {
        setFormError(error.message);
      }
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className={pageStyles.panel} aria-labelledby="finding-form-title">
      <h2 id="finding-form-title" className={pageStyles.sectionTitle}>
        Bulgu ekle
      </h2>
      <form
        className={styles.form}
        aria-labelledby="finding-form-title"
        onSubmit={submit}
        noValidate
      >
        <ColorPicker value={color} error={errors.color} onChange={setColor} />
        <CheckItemPicker
          value={checkItem}
          note={note}
          error={errors.check_item_id}
          onChange={setCheckItem}
          onNote={setNote}
        />
        <TextArea
          label="Not"
          helper={
            required
              ? "Sarı ve kırmızı bulguda zorunlu; en fazla 500 karakter."
              : "Yeşil bulguda isteğe bağlı; en fazla 500 karakter."
          }
          value={note}
          maxLength={500}
          rows={3}
          errorText={errors.note}
          onChange={(event) => setNote(event.target.value)}
        />
        <div className={styles.photos}>
          <PhotoTile
            label="Fotoğraflar"
            inputLabel="Bulgu fotoğrafı"
            files={photos}
            multiple
            required={required}
            errorText={errors.photos}
            onSelect={(picked) => {
              setPhotos((current) => [...current, ...picked]);
              setErrors((current) => ({ ...current, photos: undefined }));
            }}
          />
          {photos.length > 0 && (
            <Button
              variant="ghost"
              icon={Trash2}
              label="Fotoğrafları kaldır"
              onClick={() => {
                setPhotos([]);
                setErrors((current) => ({ ...current, photos: undefined }));
              }}
            />
          )}
        </div>
        {formError && (
          <p role="alert" className={pageStyles.alert}>
            {formError}
          </p>
        )}
        {saved && (
          <p role="status" className={pageStyles.muted}>
            Bulgu kaydedildi.
          </p>
        )}
        {queued && (
          <p role="status" className={pageStyles.muted}>
            Bulgu telefonda saklandı; bağlantı gelince gönderilecek.
          </p>
        )}
        <div className={pageStyles.actions}>
          <Button
            type="submit"
            icon={Plus}
            label="Bulguyu kaydet"
            loading={saving}
          />
        </div>
      </form>
    </section>
  );
}

/** Bulgu renk seçici: her seçenek rengin adını ve anlamını yazar (BR-13). */
function ColorPicker({
  value,
  error,
  onChange,
}: {
  value?: FindingColor;
  error?: string;
  onChange: (color: FindingColor) => void;
}) {
  const id = useId();
  return (
    <fieldset
      className={styles.colors}
      aria-describedby={error ? `${id}-error` : undefined}
      aria-invalid={error ? true : undefined}
    >
      <legend className={styles.legend}>Renk</legend>
      <div className={styles.options}>
        {COLORS.map((color) => (
          <label key={color} className={styles.option} data-color={color}>
            <input
              type="radio"
              name="finding-color"
              value={color}
              checked={value === color}
              onChange={() => onChange(color)}
              className={styles.radio}
            />
            <span className={styles.dot} aria-hidden />
            {findingLabel(color)}
          </label>
        ))}
      </div>
      {error && (
        <p id={`${id}-error`} className={pageStyles.alert}>
          {error}
        </p>
      )}
    </fieldset>
  );
}

const KIND_OPTIONS = (["labor", "part"] as const).map((value) => ({
  value,
  label: LINE_KIND_LABELS[value],
}));
const PROPOSAL_FIELDS = ["description", "quantity", "unit"] as const;
type ProposalField = (typeof PROPOSAL_FIELDS)[number];
type Kind = ProposalIn["kind"];

/**
 * Bulguya bağlı kalem önerisi (FR-10): işçilik (açıklama, tahmini süre) ya da
 * parça (ad, miktar, birim). Fiyat alanı yoktur; fiyatı danışman girer.
 */
export function ProposeLine({
  finding,
  title,
  onSaved,
}: {
  finding: FindingOut;
  title: string;
  onSaved: Apply;
}) {
  const [open, setOpen] = useState(false);
  if (!open) {
    return (
      <div className={pageStyles.actions}>
        <Button
          variant="secondary"
          icon={Plus}
          label="Kalem öner"
          aria-label={`Kalem öner: ${title}`}
          onClick={() => setOpen(true)}
        />
      </div>
    );
  }
  return (
    <ProposalForm
      finding={finding}
      title={title}
      onSaved={(job) => {
        setOpen(false);
        onSaved(job);
      }}
      onCancel={() => setOpen(false)}
    />
  );
}

function ProposalForm({
  finding,
  title,
  onSaved,
  onCancel,
}: {
  finding: FindingOut;
  title: string;
  onSaved: Apply;
  onCancel: () => void;
}) {
  const [kind, setKind] = useState<Kind>("labor");
  const [description, setDescription] = useState("");
  const [quantity, setQuantity] = useState("");
  const [unit, setUnit] = useState("");
  const [errors, setErrors] = useState<Partial<Record<ProposalField, string>>>(
    {},
  );
  const [formError, setFormError] = useState<string>();
  const [saving, setSaving] = useState(false);
  const labor = kind === "labor";

  async function submit(event: FormEvent) {
    event.preventDefault();
    setFormError(undefined);
    const parsed = parseNumber(quantity);
    if (!parsed.ok) {
      setErrors({ quantity: parsed.error });
      return;
    }
    setErrors({});
    setSaving(true);
    try {
      onSaved(
        await proposeLine(finding.id, {
          kind,
          description,
          quantity: parsed.value === "" ? null : parsed.value,
          unit: labor ? null : unit,
        }),
      );
    } catch (failure) {
      const error = splitError(failure, PROPOSAL_FIELDS);
      if (error.field) {
        setErrors({ [error.field]: error.message });
      } else {
        setFormError(error.message);
      }
    } finally {
      setSaving(false);
    }
  }

  return (
    <form
      className={lineStyles.form}
      aria-label={`Kalem öner: ${title}`}
      onSubmit={submit}
      noValidate
    >
      <p className={pageStyles.muted}>
        Kalem önerildi durumunda başlar. Fiyatı danışman girer.
      </p>
      <SegmentedControl
        legend="Kalem türü"
        name={`kind-${finding.id}`}
        options={KIND_OPTIONS}
        value={kind}
        onChange={setKind}
      />
      <div className={lineStyles.fields}>
        <TextField
          label={labor ? "Açıklama" : "Parça adı"}
          value={description}
          maxLength={200}
          errorText={errors.description}
          onChange={(event) => setDescription(event.target.value)}
        />
        <TextField
          label={labor ? "Tahmini süre (saat)" : "Miktar"}
          inputMode="decimal"
          value={quantity}
          helper={
            labor
              ? readBack("süre", quantity, "saat")
              : readBack("miktar", quantity)
          }
          errorText={errors.quantity}
          onChange={(event) => setQuantity(event.target.value)}
        />
        {!labor && (
          <TextField
            label="Birim"
            placeholder="adet"
            value={unit}
            maxLength={20}
            errorText={errors.unit}
            onChange={(event) => setUnit(event.target.value)}
          />
        )}
      </div>
      {formError && (
        <p role="alert" className={pageStyles.alert}>
          {formError}
        </p>
      )}
      <div className={pageStyles.actions}>
        <Button type="submit" label="Öneriyi kaydet" loading={saving} />
        <Button variant="secondary" label="Vazgeç" onClick={onCancel} />
      </div>
    </form>
  );
}

/**
 * Kontrol maddesi ve hazır not (FR-23): madde isteğe bağlıdır; seçilen
 * maddenin hazır notları not alanını doldurur. Aktif madde yoksa görünmez.
 */
function CheckItemPicker({
  value,
  note,
  error,
  onChange,
  onNote,
}: {
  value: string;
  note: string;
  error?: string;
  onChange: (value: string) => void;
  onNote: (note: string) => void;
}) {
  const [items, setItems] = useState<CheckItemOut[]>([]);
  useEffect(() => {
    let active = true;
    fetchCheckItems().then(
      (rows) => active && setItems(rows),
      () => active && setItems([]),
    );
    return () => {
      active = false;
    };
  }, []);
  if (items.length === 0) return null;
  const chosen = items.find((item) => String(item.id) === value);
  return (
    <div className={styles.checkItem}>
      <Select
        label="Kontrol maddesi"
        options={[
          { value: "", label: "Seçilmedi" },
          ...items.map((item) => ({
            value: String(item.id),
            label: item.name,
          })),
        ]}
        value={value}
        errorText={error}
        onChange={(event) => onChange(event.target.value)}
      />
      {chosen && chosen.notes.length > 0 && (
        <div className={styles.presets} role="group" aria-label="Hazır notlar">
          {chosen.notes.map((preset) => (
            <Chip
              key={preset}
              kind="filter"
              label={preset}
              selected={note === preset}
              onSelectedChange={(selected) => onNote(selected ? preset : "")}
            />
          ))}
        </div>
      )}
    </div>
  );
}

/** Kuyruğa giren bulgu; sunucu KT-2'yi gönderimde denetler (KT-5 sütun 4). */
function queueFinding(
  job: JobOut,
  color: FindingColor | undefined,
  note: string,
  checkItem: string,
  photos: File[],
) {
  const fields: Record<string, string> = { color: color ?? "", note };
  if (checkItem) fields.check_item_id = checkItem;
  const summary = note.trim() || (color ? FINDING_COLOR_LABELS[color] : "");
  return syncManager.enqueue({
    workOrderId: job.id,
    assignmentId: job.assignment_id,
    kind: "finding",
    label: `Bulgu: ${summary}${photos.length ? ` · ${photos.length} fotoğraf` : ""}`,
    fields,
    photos,
  });
}
