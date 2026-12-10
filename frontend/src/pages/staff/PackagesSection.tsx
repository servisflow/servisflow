import { Pencil, Plus } from "lucide-react";
import { useEffect, useId, useState, type FormEvent } from "react";
import {
  createCheckItem,
  fetchCheckItems,
  fetchPackages,
  setPackageActive,
  updateCheckItem,
  type CheckItemOut,
  type PackageOut,
} from "../../api/catalog";
import { ApiError, errorMessage } from "../../api/client";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import { Chip } from "../../components/Chip/Chip";
import { Dialog } from "../../components/Dialog/Dialog";
import { IconButton } from "../../components/IconButton/IconButton";
import { Table, TableCell } from "../../components/Table/Table";
import { TextArea } from "../../components/TextArea/TextArea";
import { TextField } from "../../components/TextField/TextField";
import { LINE_KIND_LABELS } from "../../labels";
import { PackageDialog } from "./PackageDialog";
import styles from "./PackagesSection.module.css";
import { formatDecimal, formatKurus } from "./workOrderFormat";

/** "İşçilik 1 sa · Motor yağı 4 lt · Yağ filtresi" */
function summaryOf(pkg: PackageOut) {
  return pkg.lines
    .map((line) =>
      line.kind === "labor"
        ? `İşçilik ${formatDecimal(line.quantity)} sa`
        : line.quantity === "1"
          ? line.description
          : `${line.description} ${formatDecimal(line.quantity)} ${line.unit}`,
    )
    .join(" · ");
}

function PackageDetail({ pkg }: { pkg: PackageOut }) {
  return (
    <section className={styles.card} aria-labelledby="paket-ayrinti">
      <h3 id="paket-ayrinti" className={styles.cardTitle}>
        {`Paket: ${pkg.name}`}
      </h3>
      <p className={styles.note}>
        Kalemler · fiyatlar varsayılandır, iş emrinde değiştirilebilir
      </p>
      <Table caption={`${pkg.name} kalemleri`} hideCaption>
        <thead>
          <tr>
            <TableCell kind="header">Kalem</TableCell>
            <TableCell kind="header">Tür</TableCell>
            <TableCell kind="header" align="end">
              Miktar
            </TableCell>
            <TableCell kind="header" align="end">
              Birim fiyat
            </TableCell>
            <TableCell kind="header" align="end">
              KDV
            </TableCell>
          </tr>
        </thead>
        <tbody>
          {pkg.lines.map((line, index) => (
            <tr key={index}>
              <TableCell>{line.description}</TableCell>
              <TableCell>{LINE_KIND_LABELS[line.kind]}</TableCell>
              <TableCell align="end">
                {`${formatDecimal(line.quantity)} ${line.unit}`}
              </TableCell>
              <TableCell align="end">
                {`${formatDecimal(line.unit_price_try)} ₺`}
              </TableCell>
              <TableCell align="end">{`%${line.vat_rate}`}</TableCell>
            </tr>
          ))}
        </tbody>
      </Table>
      <p className={styles.total}>
        <span>Paket toplamı (KDV dahil)</span>
        <strong>{formatKurus(pkg.total_kurus)}</strong>
      </p>
      <p className={styles.note}>
        {
          'Paket Açık durumdaki iş emrine eklenirse kalemler onaylı başlar; sonradan eklenirse her kalem "Önerildi" başlar ve müşteri onayı ister.'
        }
      </p>
    </section>
  );
}

function PackageRow({
  pkg,
  selected,
  onSelect,
  onToggle,
  onEdit,
}: {
  pkg: PackageOut;
  selected: boolean;
  onSelect: () => void;
  onToggle: () => void;
  onEdit: () => void;
}) {
  return (
    <li className={styles.package}>
      <button
        type="button"
        className={styles.packageMain}
        aria-pressed={selected}
        onClick={onSelect}
      >
        <span className={styles.packageName}>{pkg.name}</span>
        <span className={styles.note}>{summaryOf(pkg)}</span>
      </button>
      <span className={styles.packageTotal}>
        {`${formatKurus(pkg.total_kurus)} · KDV dahil`}
      </span>
      {!pkg.active && <Chip label="Pasif" tone="neutral" />}
      <Button
        variant="ghost"
        label={pkg.active ? "Pasifleştir" : "Etkinleştir"}
        onClick={onToggle}
      />
      <IconButton
        label={`${pkg.name} paketini düzenle`}
        icon={Pencil}
        variant="ghost"
        onClick={onEdit}
      />
    </li>
  );
}

/** Paket listesi; kaydedilen ya da durumu değişen paket yerinde güncellenir. */
function usePackages() {
  const [packages, setPackages] = useState<PackageOut[]>([]);
  const [selected, setSelected] = useState<number>();
  const [error, setError] = useState<string>();
  useEffect(() => {
    let active = true;
    fetchPackages(true).then(
      (rows) => active && setPackages(rows),
      (failure: unknown) => active && setError(errorMessage(failure)),
    );
    return () => {
      active = false;
    };
  }, []);
  const replace = (saved: PackageOut) => {
    setPackages((current) =>
      current.some((pkg) => pkg.id === saved.id)
        ? current.map((pkg) => (pkg.id === saved.id ? saved : pkg))
        : [...current, saved],
    );
    setSelected(saved.id);
  };
  const toggle = async (pkg: PackageOut) => {
    try {
      replace(await setPackageActive(pkg.id, !pkg.active));
    } catch (failure) {
      setError(errorMessage(failure));
    }
  };
  const shown = packages.find((pkg) => pkg.id === selected) ?? packages[0];
  return { packages, shown, error, replace, toggle, setSelected };
}

function Packages() {
  const { packages, shown, error, replace, toggle, setSelected } =
    usePackages();
  const [dialog, setDialog] = useState<PackageOut | "new" | null>(null);
  return (
    <div className={styles.column}>
      <section className={styles.card} aria-labelledby="hazir-paketler">
        <div className={styles.cardHead}>
          <div>
            <h2 id="hazir-paketler" className={styles.cardTitle}>
              Hazır paketler
            </h2>
            <p className={styles.note}>
              İş emrine tek tıkla eklenir; kalemlere açılır
            </p>
          </div>
          <Button
            variant="secondary"
            icon={Plus}
            label="Paket ekle"
            onClick={() => setDialog("new")}
          />
        </div>
        {error && <Banner tone="danger">{error}</Banner>}
        {packages.length === 0 && (
          <p className={styles.note}>Henüz paket yok.</p>
        )}
        <ul className={styles.packages}>
          {packages.map((pkg) => (
            <PackageRow
              key={pkg.id}
              pkg={pkg}
              selected={pkg.id === shown?.id}
              onSelect={() => setSelected(pkg.id)}
              onToggle={() => toggle(pkg)}
              onEdit={() => setDialog(pkg)}
            />
          ))}
        </ul>
      </section>
      {shown && <PackageDetail pkg={shown} />}
      {dialog && (
        <PackageDialog
          editing={dialog === "new" ? null : dialog}
          onClose={() => setDialog(null)}
          onSaved={(saved) => {
            setDialog(null);
            replace(saved);
          }}
        />
      )}
    </div>
  );
}

function CheckItemDialog({
  editing,
  onSaved,
  onClose,
}: {
  editing: CheckItemOut | null;
  onSaved: (saved: CheckItemOut) => void;
  onClose: () => void;
}) {
  const formId = useId();
  const [name, setName] = useState(editing?.name ?? "");
  const [notes, setNotes] = useState(editing?.notes.join("\n") ?? "");
  const [errors, setErrors] = useState<{ name?: string; notes?: string }>({});
  const [saving, setSaving] = useState(false);
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    setErrors({});
    const body = {
      name,
      notes: notes.split("\n"),
      active: editing?.active ?? true,
    };
    try {
      onSaved(
        editing
          ? await updateCheckItem(editing.id, body)
          : await createCheckItem(body),
      );
    } catch (failure) {
      const field = failure instanceof ApiError ? failure.field : undefined;
      setErrors(
        field === "notes"
          ? { notes: errorMessage(failure) }
          : { name: errorMessage(failure) },
      );
    } finally {
      setSaving(false);
    }
  };
  return (
    <Dialog
      open
      title={editing ? "Maddeyi düzenle" : "Madde ekle"}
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
        aria-label={editing ? "Maddeyi düzenle" : "Madde ekle"}
      >
        <TextField
          label="Madde adı"
          value={name}
          maxLength={100}
          errorText={errors.name}
          onChange={(event) => setName(event.target.value)}
        />
        <TextArea
          label="Hazır notlar"
          helper="Her satır bir not; teknisyen bulguda seçer."
          value={notes}
          rows={4}
          errorText={errors.notes}
          onChange={(event) => setNotes(event.target.value)}
        />
      </form>
    </Dialog>
  );
}

function CheckItems() {
  const [items, setItems] = useState<CheckItemOut[]>();
  const [dialog, setDialog] = useState<CheckItemOut | "new" | null>(null);
  const [error, setError] = useState<string>();
  useEffect(() => {
    let active = true;
    fetchCheckItems(true).then(
      (rows) => active && setItems(rows),
      (failure: unknown) => active && setError(errorMessage(failure)),
    );
    return () => {
      active = false;
    };
  }, []);
  const replace = (saved: CheckItemOut) =>
    setItems((current = []) =>
      current.some((item) => item.id === saved.id)
        ? current.map((item) => (item.id === saved.id ? saved : item))
        : [...current, saved],
    );
  const toggle = async (item: CheckItemOut) => {
    try {
      replace(
        await updateCheckItem(item.id, {
          name: item.name,
          notes: item.notes,
          active: !item.active,
        }),
      );
    } catch (failure) {
      setError(errorMessage(failure));
    }
  };
  return (
    <section className={styles.card} aria-labelledby="kontrol-maddeleri">
      <div className={styles.cardHead}>
        <div>
          <h2 id="kontrol-maddeleri" className={styles.cardTitle}>
            Kontrol maddeleri
          </h2>
          <p className={styles.note}>
            Teknisyen bulgu eklerken maddeyi ve hazır notu seçer
          </p>
        </div>
        <Button
          variant="secondary"
          icon={Plus}
          label="Madde ekle"
          onClick={() => setDialog("new")}
        />
      </div>
      {error && <Banner tone="danger">{error}</Banner>}
      {items?.length === 0 && <p className={styles.note}>Henüz madde yok.</p>}
      <ul className={styles.items}>
        {items?.map((item) => (
          <li key={item.id} className={styles.item}>
            <Checkbox
              label={item.name}
              checked={item.active}
              onChange={() => toggle(item)}
            />
            <span
              className={styles.itemState}
              data-off={!item.active || undefined}
            >
              {item.active ? "Açık" : "Kapalı"}
            </span>
            <IconButton
              label={`${item.name} maddesini düzenle`}
              icon={Pencil}
              variant="ghost"
              onClick={() => setDialog(item)}
            />
          </li>
        ))}
      </ul>
      <p className={styles.note}>
        Kapalı madde yeni bulgularda görünmez; eski kayıtlar değişmez.
      </p>
      {dialog && (
        <CheckItemDialog
          editing={dialog === "new" ? null : dialog}
          onClose={() => setDialog(null)}
          onSaved={(saved) => {
            setDialog(null);
            replace(saved);
          }}
        />
      )}
    </section>
  );
}

/** S17c Ayarlar · Paketler ve kontrol maddeleri (UC-12, FR-23, BR-25). */
export function PackagesSection() {
  return (
    <div className={styles.layout}>
      <Packages />
      <CheckItems />
    </div>
  );
}
