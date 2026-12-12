import { Plus, Trash2 } from "lucide-react";
import { useId, useState, type FormEvent } from "react";
import {
  createPackage,
  updatePackage,
  type PackageOut,
} from "../../api/catalog";
import { ApiError, errorMessage } from "../../api/client";
import type { LineIn } from "../../api/workorders";
import { Button } from "../../components/Button/Button";
import { Dialog } from "../../components/Dialog/Dialog";
import { TextField } from "../../components/TextField/TextField";
import {
  LINE_FIELDS,
  LineFields,
  toBody,
  type FieldErrors,
  type FormState,
} from "./LineItems";
import styles from "./PackagesSection.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDecimal } from "./workOrderFormat";

type Row = { key: number; state: FormState; errors: FieldErrors };

const blank = (key: number): Row => ({
  key,
  state: {
    kind: "labor",
    description: "",
    quantity: "",
    unit: "",
    price: "",
    vat: "20",
  },
  errors: {},
});

function rowsOf(pkg: PackageOut | null): Row[] {
  if (!pkg) return [blank(0)];
  return pkg.lines.map((line, key) => ({
    key,
    state: {
      kind: line.kind,
      description: line.description,
      quantity: formatDecimal(line.quantity),
      unit: line.kind === "part" ? line.unit : "",
      price: formatDecimal(line.unit_price_try),
      vat: String(line.vat_rate),
    },
    errors: {},
  }));
}

/** Sunucunun `lines.<sıra>.<alan>` hatasını satırın alanına yazar. */
function placeError(rows: Row[], error: unknown): Row[] | null {
  const field = error instanceof ApiError ? error.field : undefined;
  const match = field?.match(/^lines\.(\d+)\.(\w+)$/);
  if (!match) return null;
  const [, index, name] = match;
  if (!(LINE_FIELDS as readonly string[]).includes(name!)) return null;
  return rows.map((row, i) =>
    i === Number(index)
      ? { ...row, errors: { [name!]: errorMessage(error) } }
      : row,
  );
}

function parseRows(rows: Row[]) {
  const parsed = rows.map((row) => toBody(row.state));
  const bodies = parsed.flatMap((item) => (item.body ? [item.body] : []));
  const checked = rows.map((row, i) => ({
    ...row,
    errors: parsed[i]!.errors ?? {},
  }));
  return {
    bodies: bodies as LineIn[],
    checked,
    ok: bodies.length === rows.length,
  };
}

/**
 * Paket ekle ve düzenle penceresi (S17c, FR-23): ad ve kalem listesi; her
 * kalem iş emri kalemiyle aynı alanlar ve sınırlar (BR-02, BR-03).
 */
export function PackageDialog({
  editing,
  onSaved,
  onClose,
}: {
  editing: PackageOut | null;
  onSaved: (saved: PackageOut) => void;
  onClose: () => void;
}) {
  const formId = useId();
  const [name, setName] = useState(editing?.name ?? "");
  const [rows, setRows] = useState<Row[]>(() => rowsOf(editing));
  const [nextKey, setNextKey] = useState(rows.length);
  const [error, setError] = useState<string>();
  const [nameError, setNameError] = useState<string>();
  const [saving, setSaving] = useState(false);
  const patch = (key: number, change: Partial<FormState>) =>
    setRows((current) =>
      current.map((row) =>
        row.key === key ? { ...row, state: { ...row.state, ...change } } : row,
      ),
    );

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    const { bodies, checked, ok } = parseRows(rows);
    setRows(checked);
    setError(undefined);
    setNameError(undefined);
    if (!ok) return;
    setSaving(true);
    try {
      const body = { name, lines: bodies };
      onSaved(
        editing
          ? await updatePackage(editing.id, body)
          : await createPackage(body),
      );
    } catch (failure) {
      const placed = placeError(checked, failure);
      if (placed) setRows(placed);
      else if (failure instanceof ApiError && failure.field === "name")
        setNameError(failure.message);
      else setError(errorMessage(failure));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog
      open
      title={editing ? "Paketi düzenle" : "Paket ekle"}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" label="Vazgeç" onClick={onClose} />
          <Button type="submit" form={formId} label="Kaydet" loading={saving} />
        </>
      }
    >
      <form
        id={formId}
        className={styles.dialogForm}
        onSubmit={submit}
        noValidate
        aria-label={editing ? "Paketi düzenle" : "Paket ekle"}
      >
        <TextField
          label="Paket adı"
          value={name}
          maxLength={100}
          errorText={nameError}
          onChange={(event) => setName(event.target.value)}
        />
        <ol className={styles.lineRows}>
          {rows.map((row, index) => (
            <li key={row.key} className={styles.lineRow}>
              <div className={styles.lineHead}>
                <span>{`Kalem ${index + 1}`}</span>
                {rows.length > 1 && (
                  <Button
                    type="button"
                    variant="ghost"
                    icon={Trash2}
                    label={`Kalem ${index + 1}'i kaldır`}
                    onClick={() =>
                      setRows((current) =>
                        current.filter((item) => item.key !== row.key),
                      )
                    }
                  />
                )}
              </div>
              <LineFields
                name={`package-kind-${row.key}`}
                priceFor={() => ""}
                state={row.state}
                errors={row.errors}
                set={(change) => patch(row.key, change)}
              />
            </li>
          ))}
        </ol>
        <div>
          <Button
            type="button"
            variant="secondary"
            icon={Plus}
            label="Kalem ekle"
            onClick={() => {
              setRows((current) => [...current, blank(nextKey)]);
              setNextKey((key) => key + 1);
            }}
          />
        </div>
        {error && (
          <p role="alert" className={pageStyles.alert}>
            {error}
          </p>
        )}
      </form>
    </Dialog>
  );
}
