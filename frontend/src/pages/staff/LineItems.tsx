import { Pencil, Plus, Trash2 } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { addPackage, fetchPackages, type PackageOut } from "../../api/catalog";
import { ApiError, errorMessage } from "../../api/client";
import {
  addLine,
  deleteLine,
  updateLine,
  type LineIn,
  type LineOut,
  type WorkOrderOut,
} from "../../api/workorders";
import { ApprovalBadge } from "../../components/ApprovalBadge/ApprovalBadge";
import { Button } from "../../components/Button/Button";
import { IconButton } from "../../components/IconButton/IconButton";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { Select } from "../../components/Select/Select";
import { Table, TableCell } from "../../components/Table/Table";
import { TextField } from "../../components/TextField/TextField";
import { LINE_KIND_LABELS } from "../../labels";
import styles from "./LineItems.module.css";
import pageStyles from "./StaffPage.module.css";
import {
  formatKurus,
  formatQuantity,
  parseNumber,
  readBack,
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
export const LINE_FIELDS = [
  "description",
  "quantity",
  "unit",
  "unit_price_try",
] as const;
type LineField = (typeof LINE_FIELDS)[number];
export type FieldErrors = Partial<Record<LineField, string>>;

/**
 * Kalemler ve kalem formu (FR-06). Açık iş emrine eklenen kalem yüz yüze
 * onaylıdır; sonra eklenen önerildi başlar (BR-09). Yalnız önerildi kalem
 * değiştirilir ve silinir (BR-10, BR-16). Tutarları sunucu hesaplar (BR-03);
 * ekran yalnız gösterir. Toplamlar "Özet" kartındadır (`OrderSummary`).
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
  const editedLine = detail.lines.find((line) => line.id === editing);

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
      <div>
        <h2 id="lines-title" className={pageStyles.sectionTitle}>
          Kalemler
        </h2>
        <p className={pageStyles.muted}>
          Fiyatlar KDV hariç · onay kalem bazında
        </p>
      </div>
      {detail.lines.length === 0 ? (
        <p className={pageStyles.muted}>Bu iş emrinde kalem yok.</p>
      ) : (
        <Table caption="Kalem listesi" hideCaption>
          <thead>
            <tr>
              <TableCell kind="header">Tür</TableCell>
              <TableCell kind="header">Açıklama</TableCell>
              <TableCell kind="header" align="end">
                Miktar
              </TableCell>
              <TableCell kind="header" align="end">
                Birim fiyat
              </TableCell>
              <TableCell kind="header" align="end">
                Tutar
              </TableCell>
              <TableCell kind="header">Onay</TableCell>
              <TableCell kind="header">İşlem</TableCell>
            </tr>
          </thead>
          <tbody>
            {detail.lines.map((line) => (
              <LineRow
                key={line.id}
                line={line}
                editable={editable(line)}
                onEdit={() => setEditing(line.id)}
                onDelete={() => remove(line)}
              />
            ))}
          </tbody>
        </Table>
      )}
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
      {editedLine ? (
        <LineForm
          key={editedLine.id}
          detail={detail}
          line={editedLine}
          onSaved={(next) => {
            setEditing(undefined);
            onChange(next);
          }}
          onCancel={() => setEditing(undefined)}
        />
      ) : (
        detail.lines_open && (
          <>
            <AddPackage detail={detail} onAdded={onChange} />
            <LineForm detail={detail} onSaved={onChange} />
          </>
        )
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
    <tr>
      <TableCell>
        <span className={styles.kind}>{LINE_KIND_LABELS[line.kind]}</span>
      </TableCell>
      <TableCell>{line.description}</TableCell>
      <TableCell align="end">
        {`${formatQuantity(line.quantity_x100)} ${line.unit}`}
      </TableCell>
      <TableCell align="end">{price}</TableCell>
      <TableCell align="end" secondaryText={`KDV %${line.vat_rate}`}>
        {line.amounts ? formatKurus(line.amounts.total_kurus) : "—"}
      </TableCell>
      <TableCell>
        <ApprovalBadge status={line.approval_status} />
      </TableCell>
      <TableCell>
        {editable ? (
          <span className={styles.lineActions}>
            <IconButton
              icon={Pencil}
              label={`Düzenle: ${line.description}`}
              onClick={onEdit}
            />
            <IconButton
              icon={Trash2}
              label={`Sil: ${line.description}`}
              onClick={onDelete}
            />
          </span>
        ) : (
          <span aria-hidden />
        )}
      </TableCell>
    </tr>
  );
}

export type FormState = {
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
export function toBody(state: FormState): Parsed {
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

export function LineFields({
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
          helper={
            labor
              ? readBack("süre", state.quantity, "saat")
              : readBack("miktar", state.quantity)
          }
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
          helper={readBack("tutar", state.price, "TL")}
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

/**
 * Hazır paketi iş emrine ekler (FR-23, BR-25): her paket kalemi ayrı kalem
 * olur; Açık'ta onaylı, sonra önerildi (BR-09). Aktif paket yoksa görünmez.
 */
function AddPackage({
  detail,
  onAdded,
}: {
  detail: WorkOrderOut;
  onAdded: Apply;
}) {
  const [packages, setPackages] = useState<PackageOut[]>([]);
  const [chosen, setChosen] = useState("");
  const [error, setError] = useState<string>();
  const [adding, setAdding] = useState(false);
  useEffect(() => {
    let active = true;
    fetchPackages().then(
      (rows) => active && setPackages(rows),
      () => active && setPackages([]),
    );
    return () => {
      active = false;
    };
  }, []);
  if (packages.length === 0) return null;
  const add = async () => {
    setError(undefined);
    setAdding(true);
    try {
      onAdded(await addPackage(detail.id, Number(chosen)));
      setChosen("");
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setAdding(false);
    }
  };
  return (
    <div className={styles.package}>
      <Select
        label="Hazır paket"
        options={[
          { value: "", label: "Paket seçin" },
          ...packages.map((pkg) => ({
            value: String(pkg.id),
            label: `${pkg.name} · ${formatKurus(pkg.total_kurus)} KDV dahil`,
          })),
        ]}
        value={chosen}
        onChange={(event) => setChosen(event.target.value)}
        errorText={error}
      />
      <Button
        variant="secondary"
        icon={Plus}
        label="Paketi ekle"
        disabled={chosen === ""}
        loading={adding}
        onClick={add}
      />
    </div>
  );
}
