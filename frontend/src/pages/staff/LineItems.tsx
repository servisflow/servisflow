import { Pencil, Plus, Trash2 } from "lucide-react";
import { useState, type FormEvent } from "react";
import { ApiError, errorMessage } from "../../api/client";
import {
  addLine,
  deleteLine,
  updateLine,
  type AmountsOut,
  type LineIn,
  type LineOut,
  type WorkOrderOut,
} from "../../api/workorders";
import { ApprovalBadge } from "../../components/ApprovalBadge/ApprovalBadge";
import { Button } from "../../components/Button/Button";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { Select } from "../../components/Select/Select";
import { TextField } from "../../components/TextField/TextField";
import { LINE_KIND_LABELS } from "../../labels";
import styles from "./LineItems.module.css";
import pageStyles from "./StaffPage.module.css";
import {
  formatDecimal,
  formatKurus,
  formatQuantity,
  parseNumber,
} from "./workOrderFormat";

type Kind = LineIn["kind"];
type Apply = (detail: WorkOrderOut) => void;

const KIND_OPTIONS = (["labor", "part"] as const).map((value) => ({
  value,
  label: LINE_KIND_LABELS[value],
}));
const VAT_OPTIONS = [0, 1, 10, 20].map((rate) => ({
  value: String(rate),
  label: `%${rate}`,
}));
const LINE_FIELDS = [
  "description",
  "quantity",
  "unit",
  "unit_price_try",
] as const;
type LineField = (typeof LINE_FIELDS)[number];
type FieldErrors = Partial<Record<LineField, string>>;

/**
 * Kalemler, tutarlar ve kalem formu (FR-06). Açık iş emrine eklenen kalem
 * yüz yüze onaylıdır; sonra eklenen önerildi başlar (BR-09). Yalnız önerildi
 * kalem değiştirilir ve silinir (BR-10, BR-16). Tutarları sunucu hesaplar
 * (BR-03); ekran yalnız gösterir.
 */
export function LineItems({
  detail,
  onChange,
}: {
  detail: WorkOrderOut;
  onChange: Apply;
}) {
  const [editing, setEditing] = useState<number>();
  const [error, setError] = useState<string>();
  const editable = (line: LineOut) =>
    detail.lines_open && line.approval_status === "proposed";

  async function remove(line: LineOut) {
    setError(undefined);
    try {
      onChange(await deleteLine(line.id));
    } catch (failure) {
      setError(errorMessage(failure));
    }
  }

  return (
    <section className={pageStyles.panel} aria-labelledby="lines-title">
      <h2 id="lines-title" className={pageStyles.sectionTitle}>
        Kalemler
      </h2>
      {detail.lines.length === 0 ? (
        <p className={pageStyles.muted}>Bu iş emrinde kalem yok.</p>
      ) : (
        <ul className={styles.lines} aria-label="Kalem listesi">
          {detail.lines.map((line) =>
            editing === line.id ? (
              <li key={line.id} className={styles.line}>
                <LineForm
                  detail={detail}
                  line={line}
                  onSaved={(next) => {
                    setEditing(undefined);
                    onChange(next);
                  }}
                  onCancel={() => setEditing(undefined)}
                />
              </li>
            ) : (
              <LineRow
                key={line.id}
                line={line}
                editable={editable(line)}
                onEdit={() => setEditing(line.id)}
                onDelete={() => remove(line)}
              />
            ),
          )}
        </ul>
      )}
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
      <Totals detail={detail} />
      {detail.lines_open && editing === undefined && (
        <LineForm detail={detail} onSaved={onChange} />
      )}
    </section>
  );
}

function LineRow({
  line,
  editable,
  onEdit,
  onDelete,
}: {
  line: LineOut;
  editable: boolean;
  onEdit: () => void;
  onDelete: () => void;
}) {
  const price =
    line.unit_price_kurus === null
      ? "fiyatsız"
      : formatKurus(line.unit_price_kurus);
  return (
    <li className={styles.line}>
      <div className={styles.lineText}>
        <span className={styles.description}>{line.description}</span>
        <span className={styles.meta}>
          {`${LINE_KIND_LABELS[line.kind]} · ${formatQuantity(line.quantity_x100)} ${line.unit} × ${price} · KDV %${line.vat_rate}`}
        </span>
      </div>
      <span className={styles.amount}>
        {line.amounts ? formatKurus(line.amounts.total_kurus) : "—"}
      </span>
      <ApprovalBadge status={line.approval_status} />
      {editable && (
        <span className={styles.lineActions}>
          <Button
            variant="ghost"
            icon={Pencil}
            label="Düzenle"
            aria-label={`Düzenle: ${line.description}`}
            onClick={onEdit}
          />
          <Button
            variant="ghost"
            icon={Trash2}
            label="Sil"
            aria-label={`Sil: ${line.description}`}
            onClick={onDelete}
          />
        </span>
      )}
    </li>
  );
}

function AmountRows({
  title,
  amounts,
}: {
  title: string;
  amounts: AmountsOut;
}) {
  return (
    <>
      <div className={styles.total}>
        <dt>{`${title} · matrah`}</dt>
        <dd>{formatKurus(amounts.net_kurus)}</dd>
      </div>
      <div className={styles.total}>
        <dt>{`${title} · KDV`}</dt>
        <dd>{formatKurus(amounts.vat_kurus)}</dd>
      </div>
    </>
  );
}

/** İş emri toplamı yalnız onaylı kalemlerdir; önerilen ve ertelenen ayrıdır (BR-09). */
function Totals({ detail }: { detail: WorkOrderOut }) {
  const { approved, proposed, deferred, unpriced } = detail.totals;
  return (
    <dl className={styles.totals} aria-label="Tutarlar">
      <AmountRows title="Onaylı" amounts={approved} />
      <div className={styles.grandTotal}>
        <dt>İş emri toplamı</dt>
        <dd>{formatKurus(approved.total_kurus)}</dd>
      </div>
      {proposed.total_kurus > 0 && (
        <div className={styles.total}>
          <dt>Önerilen (onay bekliyor, toplama girmez)</dt>
          <dd>{formatKurus(proposed.total_kurus)}</dd>
        </div>
      )}
      {unpriced > 0 && (
        <div className={styles.total}>
          <dt>Fiyatı girilmemiş öneri</dt>
          <dd>{`${unpriced} kalem`}</dd>
        </div>
      )}
      {deferred.total_kurus > 0 && (
        <div className={styles.total}>
          <dt>Ertelenen (toplama girmez)</dt>
          <dd>{formatKurus(deferred.total_kurus)}</dd>
        </div>
      )}
    </dl>
  );
}

type FormState = {
  kind: Kind;
  description: string;
  quantity: string;
  unit: string;
  price: string;
  vat: string;
};

/**
 * Türün fiyat varsayılanı: düzenlenen kalemin kendi türünde kalemin fiyatı,
 * işçilikte servis ayarındaki saat ücreti, parçada boş (BR-03).
 */
function defaultPrice(detail: WorkOrderOut, kind: Kind, line?: LineOut) {
  if (line?.kind === kind) {
    const kurus = line.unit_price_kurus;
    return kurus === null ? "" : String((kurus - (kurus % 100)) / 100);
  }
  return kind === "labor"
    ? (detail.defaults.hourly_rate_try?.toString() ?? "")
    : "";
}

function initialState(detail: WorkOrderOut, line?: LineOut): FormState {
  if (line) {
    return {
      kind: line.kind,
      description: line.description,
      quantity: formatQuantity(line.quantity_x100),
      unit: line.kind === "part" ? line.unit : "",
      price: defaultPrice(detail, line.kind, line),
      vat: String(line.vat_rate),
    };
  }
  return {
    kind: "labor",
    description: "",
    quantity: "",
    unit: "",
    price: defaultPrice(detail, "labor"),
    vat: String(detail.defaults.vat_rate ?? 20),
  };
}

type Parsed =
  | { body: LineIn; errors?: undefined }
  | { body?: undefined; errors: FieldErrors };

/** Formu istek gövdesine çevirir; belirsiz sayı yazımı alan hatası olur. */
function toBody(state: FormState): Parsed {
  const quantity = parseNumber(state.quantity);
  const price = parseNumber(state.price);
  if (!quantity.ok || !price.ok) {
    const errors: FieldErrors = {};
    if (!quantity.ok) errors.quantity = quantity.error;
    if (!price.ok) errors.unit_price_try = price.error;
    return { errors };
  }
  return {
    body: {
      kind: state.kind,
      description: state.description,
      quantity: quantity.value,
      unit: state.kind === "part" ? state.unit : null,
      unit_price_try: price.value,
      vat_rate: Number(state.vat),
    },
  };
}

/** Okunan tutar kaydetmeden önce alanın altında görünür: "1.000" -> 1.000 TL. */
function readBack(price: string) {
  const parsed = parseNumber(price);
  return parsed.ok && parsed.value !== ""
    ? `Okunan tutar: ${formatDecimal(parsed.value)} TL`
    : undefined;
}

/** Kalem ekleme ya da önerilen kalemi düzenleme formu. */
function LineForm({
  detail,
  line,
  onSaved,
  onCancel,
}: {
  detail: WorkOrderOut;
  line?: LineOut;
  onSaved: Apply;
  onCancel?: () => void;
}) {
  const [state, setState] = useState(() => initialState(detail, line));
  const [errors, setErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string>();
  const [saving, setSaving] = useState(false);
  const set = (patch: Partial<FormState>) =>
    setState((current) => ({ ...current, ...patch }));

  async function submit(event: FormEvent) {
    event.preventDefault();
    setFormError(undefined);
    const { body, errors: invalid } = toBody(state);
    setErrors(invalid ?? {});
    if (!body) {
      return;
    }
    setSaving(true);
    try {
      const next = line
        ? await updateLine(line.id, body)
        : await addLine(detail.id, body);
      if (!line) {
        setState(initialState(next));
      }
      onSaved(next);
    } catch (failure) {
      const field = failure instanceof ApiError ? failure.field : undefined;
      if (field && (LINE_FIELDS as readonly string[]).includes(field)) {
        setErrors({ [field]: errorMessage(failure) });
      } else {
        setFormError(errorMessage(failure));
      }
    } finally {
      setSaving(false);
    }
  }

  const title = line ? "Kalemi düzenle" : "Kalem ekle";
  const note =
    detail.status === "open"
      ? "Açık iş emrine eklenen kalem müşterinin kabulde istediği iştir; onaylı eklenir."
      : "Eklenen kalem önerildi durumunda başlar; müşterinin onayı gerekir.";
  return (
    <form
      className={styles.form}
      aria-label={title}
      onSubmit={submit}
      noValidate
    >
      <h3 className={styles.formTitle}>{title}</h3>
      {!line && <p className={pageStyles.muted}>{note}</p>}
      <LineFields
        name={line ? `kind-${line.id}` : "kind-new"}
        priceFor={(kind) => defaultPrice(detail, kind, line)}
        state={state}
        errors={errors}
        set={set}
      />
      {formError && (
        <p role="alert" className={pageStyles.alert}>
          {formError}
        </p>
      )}
      <div className={pageStyles.actions}>
        <Button
          type="submit"
          icon={line ? undefined : Plus}
          label={line ? "Kaydet" : "Kalemi ekle"}
          loading={saving}
        />
        {onCancel && (
          <Button variant="secondary" label="Vazgeç" onClick={onCancel} />
        )}
      </div>
    </form>
  );
}

function LineFields({
  name,
  priceFor,
  state,
  errors,
  set,
}: {
  name: string;
  priceFor: (kind: Kind) => string;
  state: FormState;
  errors: FieldErrors;
  set: (patch: Partial<FormState>) => void;
}) {
  const labor = state.kind === "labor";
  // Bir türün fiyatı öbür türe taşınmaz; parça fiyatı saat ücreti olmaz.
  const changeKind = (kind: Kind) => set({ kind, price: priceFor(kind) });
  return (
    <>
      <SegmentedControl
        legend="Kalem türü"
        name={name}
        options={KIND_OPTIONS}
        value={state.kind}
        onChange={changeKind}
      />
      <div className={styles.fields}>
        <TextField
          label={labor ? "Açıklama" : "Parça adı"}
          value={state.description}
          maxLength={200}
          errorText={errors.description}
          onChange={(event) => set({ description: event.target.value })}
        />
        <TextField
          label={labor ? "Süre (saat)" : "Miktar"}
          inputMode="decimal"
          value={state.quantity}
          errorText={errors.quantity}
          onChange={(event) => set({ quantity: event.target.value })}
        />
        {!labor && (
          <TextField
            label="Birim"
            placeholder="adet"
            value={state.unit}
            maxLength={20}
            errorText={errors.unit}
            onChange={(event) => set({ unit: event.target.value })}
          />
        )}
        <TextField
          label={labor ? "Saat ücreti (TL)" : "Birim fiyat (TL)"}
          inputMode="numeric"
          value={state.price}
          helper={readBack(state.price)}
          errorText={errors.unit_price_try}
          onChange={(event) => set({ price: event.target.value })}
        />
        <Select
          label="KDV oranı"
          options={VAT_OPTIONS}
          value={state.vat}
          onChange={(event) => set({ vat: event.target.value })}
        />
      </div>
    </>
  );
}
