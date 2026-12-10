import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { ApiError, errorMessage } from "../../api/client";
import {
  changeOwner,
  changePlate,
  fetchVehicleHistory,
  type VehicleHistory,
} from "../../api/vehicles";
import { Button } from "../../components/Button/Button";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { Select } from "../../components/Select/Select";
import { Table, TableCell } from "../../components/Table/Table";
import { TextField } from "../../components/TextField/TextField";
import { CUSTOMER_KIND_LABELS } from "../../labels";
import { CustomerPicker } from "./NewVehiclePage";
import pageStyles from "./StaffPage.module.css";
import { formatDate, formatKm } from "./useVehicleCard";
import styles from "./VehicleCardPage.module.css";

const SOURCE_LABELS: Record<string, string> = {
  intake: "Kabul",
  delivery: "Teslim",
};

const span = (start: string, end: string | null) =>
  `${formatDate(start)} → ${end ? formatDate(end) : "bugün"}`;

export function useVehicleHistory(id: string, version: number) {
  const [history, setHistory] = useState<VehicleHistory>();
  const [error, setError] = useState<string>();
  useEffect(() => {
    let active = true;
    fetchVehicleHistory(id).then(
      (value) => active && setHistory(value),
      (failure: unknown) => active && setError(errorMessage(failure)),
    );
    return () => {
      active = false;
    };
  }, [id, version]);
  return { history, error, setHistory };
}

function Form({
  title,
  submitLabel,
  onSubmit,
  children,
}: {
  title: string;
  submitLabel: string;
  onSubmit: () => Promise<void>;
  children: ReactNode;
}) {
  const [busy, setBusy] = useState(false);
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      await onSubmit();
    } finally {
      setBusy(false);
    }
  };
  return (
    <form className={styles.changeForm} aria-label={title} onSubmit={submit}>
      {children}
      <Button
        type="submit"
        variant="secondary"
        label={submitLabel}
        loading={busy}
      />
    </form>
  );
}

/** Plaka geçmişi ve plaka değişikliği (FR-26, BR-04). */
export function PlateHistory({
  vehicleId,
  history,
  onChanged,
}: {
  vehicleId: number;
  history: VehicleHistory;
  onChanged: (next: VehicleHistory) => void;
}) {
  const [plate, setPlate] = useState("");
  const [foreign, setForeign] = useState(false);
  const [error, setError] = useState<string>();
  return (
    <div className={styles.tabBody}>
      <ul className={styles.plates} aria-label="Plaka geçmişi">
        {history.plates.map((entry) => (
          <li
            key={`${entry.plate}-${entry.started_at}`}
            className={styles.plateRow}
          >
            <LicensePlate
              plate={entry.plate}
              region={entry.plate_foreign ? "foreign" : "tr"}
            />
            <span className={pageStyles.muted}>
              {span(entry.started_at, entry.ended_at)}
            </span>
          </li>
        ))}
      </ul>
      <Form
        title="Plakayı değiştir"
        submitLabel="Plakayı değiştir"
        onSubmit={async () => {
          setError(undefined);
          try {
            onChanged(await changePlate(vehicleId, plate, foreign));
            setPlate("");
          } catch (failure) {
            setError(errorMessage(failure));
          }
        }}
      >
        <TextField
          label="Yeni plaka"
          value={plate}
          onChange={(event) => setPlate(event.target.value)}
          errorText={error}
          helper="Eski plaka geçmişte başlangıç ve bitiş tarihiyle kalır."
        />
        <Checkbox
          label="Yabancı plaka"
          checked={foreign}
          onChange={(event) => setForeign(event.target.checked)}
        />
      </Form>
    </div>
  );
}

const KIND_OPTIONS = (["person", "company"] as const).map((value) => ({
  value,
  label: CUSTOMER_KIND_LABELS[value],
}));

/** Sahiplik geçmişi ve sahip değişikliği: kayıtlı ya da yeni müşteri. */
export function OwnerHistory({
  vehicleId,
  history,
  onChanged,
}: {
  vehicleId: number;
  history: VehicleHistory;
  onChanged: (next: VehicleHistory) => void;
}) {
  const [mode, setMode] = useState<"existing" | "new">("existing");
  const [customer, setCustomer] = useState<number>();
  const [owner, setOwner] = useState({
    full_name: "",
    phone: "",
    kind: "person" as "person" | "company",
    contact_consent: false,
  });
  const [error, setError] = useState<string>();
  const submit = async () => {
    setError(undefined);
    if (mode === "existing" && customer === undefined) {
      setError("Kayıtlı bir müşteri seçin.");
      return;
    }
    try {
      onChanged(
        await changeOwner(vehicleId, {
          owner:
            mode === "existing" ? { customer_id: customer! } : { ...owner },
        }),
      );
    } catch (failure) {
      setError(
        failure instanceof ApiError ? failure.message : errorMessage(failure),
      );
    }
  };
  return (
    <div className={styles.tabBody}>
      <Table caption="Sahiplik geçmişi" hideCaption>
        <thead>
          <tr>
            <TableCell kind="header">Sahip</TableCell>
            <TableCell kind="header">Dönem</TableCell>
          </tr>
        </thead>
        <tbody>
          {history.owners.map((entry) => (
            <tr key={`${entry.customer_id}-${entry.started_at}`}>
              <TableCell>{entry.full_name}</TableCell>
              <TableCell>{span(entry.started_at, entry.ended_at)}</TableCell>
            </tr>
          ))}
        </tbody>
      </Table>
      <Form
        title="Sahibi değiştir"
        submitLabel="Sahibi değiştir"
        onSubmit={submit}
      >
        <SegmentedControl
          legend="Yeni sahip"
          name="owner-mode"
          options={[
            { value: "existing", label: "Kayıtlı müşteri" },
            { value: "new", label: "Yeni müşteri" },
          ]}
          value={mode}
          onChange={setMode}
        />
        {mode === "existing" ? (
          <CustomerPicker
            selected={customer}
            onSelect={setCustomer}
            errorText={error}
          />
        ) : (
          <>
            <TextField
              label="Ad soyad ya da unvan"
              value={owner.full_name}
              onChange={(event) =>
                setOwner({ ...owner, full_name: event.target.value })
              }
            />
            <TextField
              label="Telefon"
              inputMode="tel"
              value={owner.phone}
              onChange={(event) =>
                setOwner({ ...owner, phone: event.target.value })
              }
              errorText={error}
            />
            <Select
              label="Müşteri türü"
              options={KIND_OPTIONS}
              value={owner.kind}
              onChange={(event) =>
                setOwner({
                  ...owner,
                  kind: event.target.value as "person" | "company",
                })
              }
            />
            <Checkbox
              label="İletişim izni verdi"
              checked={owner.contact_consent}
              onChange={(event) =>
                setOwner({ ...owner, contact_consent: event.target.checked })
              }
            />
          </>
        )}
      </Form>
    </div>
  );
}

/** Km geçmişi: kabul ve teslim okumaları (BR-08). */
export function KmHistory({ history }: { history: VehicleHistory }) {
  if (history.readings.length === 0) {
    return <p className={pageStyles.muted}>Km okuması yok.</p>;
  }
  return (
    <Table caption="Km geçmişi" hideCaption>
      <thead>
        <tr>
          <TableCell kind="header">Tarih</TableCell>
          <TableCell kind="header" align="end">
            Km
          </TableCell>
          <TableCell kind="header">Kaynak</TableCell>
          <TableCell kind="header">İş emri</TableCell>
        </tr>
      </thead>
      <tbody>
        {history.readings.map((reading, index) => (
          <tr key={index}>
            <TableCell>{formatDate(reading.read_at)}</TableCell>
            <TableCell align="end">{formatKm(reading.km)}</TableCell>
            <TableCell>
              {SOURCE_LABELS[reading.source] ?? reading.source}
            </TableCell>
            <TableCell>{reading.work_order_number ?? "—"}</TableCell>
          </tr>
        ))}
      </tbody>
    </Table>
  );
}
