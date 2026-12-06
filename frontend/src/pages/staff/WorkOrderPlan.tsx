import { UserCheck, XCircle } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { ApiError, errorMessage } from "../../api/client";
import {
  assignWorkOrder,
  fetchTechnicians,
  saveSchedule,
  type TechnicianOut,
  type WorkOrderOut,
} from "../../api/workorders";
import { Button } from "../../components/Button/Button";
import { Checkbox } from "../../components/Checkbox/Checkbox";
import { Select } from "../../components/Select/Select";
import { TextArea } from "../../components/TextArea/TextArea";
import { TextField } from "../../components/TextField/TextField";
import { STATUS_LABELS, type Status } from "../../labels";
import pageStyles from "./StaffPage.module.css";
import { toInputValue } from "./workOrderFormat";
import styles from "./WorkOrderPage.module.css";

type Apply = (detail: WorkOrderOut) => void;
type PlanField = "technician_id" | "promised_at";

function useTechnicians() {
  const [technicians, setTechnicians] = useState<TechnicianOut[]>();
  const [error, setError] = useState<string>();
  useEffect(() => {
    let active = true;
    fetchTechnicians().then(
      (list) => active && setTechnicians(list),
      (failure: unknown) => active && setError(errorMessage(failure)),
    );
    return () => {
      active = false;
    };
  }, []);
  return { technicians, error };
}

/**
 * Teknisyen ataması ve söz verilen teslim zamanı (FR-06). Açık iş emrinde
 * atama iş emrini Teşhis'e, "teşhis gerekmiyor" seçilirse İşlemde'ye geçirir
 * (BR-12). Sonra plan aynı formla değiştirilir; durum değişmez.
 */
export function WorkOrderPlan({
  detail,
  onChange,
}: {
  detail: WorkOrderOut;
  onChange: Apply;
}) {
  const assigning = detail.status === "open";
  const [open, setOpen] = useState(false);
  return (
    <section className={pageStyles.panel} aria-labelledby="plan-title">
      <h2 id="plan-title" className={pageStyles.sectionTitle}>
        {assigning ? "Teknisyen ata" : "Plan"}
      </h2>
      {assigning || open ? (
        <PlanForm
          detail={detail}
          assigning={assigning}
          onSaved={(next) => {
            setOpen(false);
            onChange(next);
          }}
          onCancel={assigning ? undefined : () => setOpen(false)}
        />
      ) : (
        <div className={pageStyles.actions}>
          <Button
            variant="secondary"
            label="Planı değiştir"
            onClick={() => setOpen(true)}
          />
        </div>
      )}
    </section>
  );
}

function missingPlanFields(technician: string, promised: string) {
  const errors: Partial<Record<PlanField, string>> = {};
  if (technician === "") {
    errors.technician_id = "Teknisyen seçin.";
  }
  if (promised === "") {
    errors.promised_at = "Söz verilen zamanı girin.";
  }
  return errors;
}

/** Saat dilimsiz değer İstanbul saatidir (BR-15); sunucu öyle okur. */
function sendPlan(
  id: number,
  assigning: boolean,
  technician: string,
  promised: string,
  noDiagnosis: boolean,
) {
  const body = { technician_id: Number(technician), promised_at: promised };
  return assigning
    ? assignWorkOrder(id, { ...body, needs_diagnosis: !noDiagnosis })
    : saveSchedule(id, body);
}

const initialTechnician = (detail: WorkOrderOut) =>
  detail.technician_id === null ? "" : String(detail.technician_id);
const initialPromised = (detail: WorkOrderOut) =>
  detail.promised_at === null ? "" : toInputValue(detail.promised_at);

/** Aktif teknisyenler; liste yüklenemezse nedeni alanın altında yazar. */
function TechnicianSelect({
  value,
  error,
  onChange,
}: {
  value: string;
  error: string | undefined;
  onChange: (value: string) => void;
}) {
  const { technicians, error: loadError } = useTechnicians();
  const options = [
    { value: "", label: "Teknisyen seçin" },
    ...(technicians ?? []).map((t) => ({
      value: String(t.id),
      label: t.full_name,
    })),
  ];
  const message = error ?? loadError;
  return (
    <div className={styles.fieldWithError}>
      <Select
        label="Teknisyen"
        options={options}
        value={value}
        aria-invalid={error ? true : undefined}
        onChange={(event) => onChange(event.target.value)}
      />
      {message && (
        <p role="alert" className={styles.fieldError}>
          {message}
        </p>
      )}
    </div>
  );
}

function PlanForm({
  detail,
  assigning,
  onSaved,
  onCancel,
}: {
  detail: WorkOrderOut;
  assigning: boolean;
  onSaved: Apply;
  onCancel?: () => void;
}) {
  const [technician, setTechnician] = useState(() => initialTechnician(detail));
  const [promised, setPromised] = useState(() => initialPromised(detail));
  const [noDiagnosis, setNoDiagnosis] = useState(false);
  const [errors, setErrors] = useState<Partial<Record<PlanField, string>>>({});
  const [formError, setFormError] = useState<string>();
  const [saving, setSaving] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setFormError(undefined);
    const missing = missingPlanFields(technician, promised);
    setErrors(missing);
    if (Object.keys(missing).length > 0) {
      return;
    }
    setSaving(true);
    try {
      onSaved(
        await sendPlan(detail.id, assigning, technician, promised, noDiagnosis),
      );
    } catch (failure) {
      const field = failure instanceof ApiError ? failure.field : undefined;
      if (field === "technician_id" || field === "promised_at") {
        setErrors({ [field]: errorMessage(failure) });
      } else {
        setFormError(errorMessage(failure));
      }
      setSaving(false);
    }
  }

  return (
    <form className={styles.planForm} onSubmit={submit} noValidate>
      <div className={styles.planFields}>
        <TechnicianSelect
          value={technician}
          error={errors.technician_id}
          onChange={setTechnician}
        />
        <TextField
          label="Söz verilen teslim zamanı"
          type="datetime-local"
          value={promised}
          errorText={errors.promised_at}
          onChange={(event) => setPromised(event.target.value)}
        />
      </div>
      {assigning && (
        <Checkbox
          label="Teşhis gerekmiyor (periyodik bakım): doğrudan İşlemde'ye al"
          checked={noDiagnosis}
          onChange={(event) => setNoDiagnosis(event.target.checked)}
        />
      )}
      {formError && (
        <p role="alert" className={pageStyles.alert}>
          {formError}
        </p>
      )}
      <div className={pageStyles.actions}>
        <Button
          type="submit"
          icon={assigning ? UserCheck : undefined}
          label={assigning ? "Teknisyen ata" : "Planı kaydet"}
          loading={saving}
        />
        {onCancel && (
          <Button variant="secondary" label="Vazgeç" onClick={onCancel} />
        )}
      </div>
    </form>
  );
}

/** Geçişin düğme adı; aynı hedefe giden geçişler kaynağa göre adlanır (BR-12). */
function transitionLabel(from: Status, to: Status) {
  if (to === "awaiting_parts") {
    return "Parça bekliyor";
  }
  if (to === "ready") {
    return "İşler bitti";
  }
  if (to === "in_progress") {
    return from === "awaiting_parts" ? "Parça geldi" : "Ek iş yok, işleme al";
  }
  return STATUS_LABELS[to];
}

/**
 * Personelin bu durumdan yapabildiği geçişler (FR-07, BR-12). İptal gerekçe
 * ister; gerekçe geçmişte görünür. `onMove` geçişi sunucuya gönderir; danışman
 * ve teknisyen ekranı kendi yolunu verir.
 */
export function StatusActions({
  status,
  transitions,
  onMove,
}: {
  status: Status;
  transitions: Status[];
  onMove: (to: Status, reason?: string) => Promise<void>;
}) {
  const [cancelling, setCancelling] = useState(false);
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState<Status>();
  // Bir geçiş sürerken hiçbir geçiş düğmesi ikinci istek göndermez.
  const moving = busy !== undefined;
  const moves = transitions.filter((to) => to !== "cancelled");
  const canCancel = transitions.includes("cancelled");

  async function move(to: Status, why?: string) {
    setBusy(to);
    setError(undefined);
    try {
      await onMove(to, why);
      setCancelling(false);
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setBusy(undefined);
    }
  }

  function submitCancel(event: FormEvent) {
    event.preventDefault();
    void move("cancelled", reason);
  }

  return (
    <section className={pageStyles.panel} aria-labelledby="status-title">
      <h2 id="status-title" className={pageStyles.sectionTitle}>
        Durumu değiştir
      </h2>
      <div className={pageStyles.actions}>
        {moves.map((to) => (
          <Button
            key={to}
            variant="secondary"
            label={transitionLabel(status, to)}
            loading={busy === to}
            disabled={moving}
            onClick={() => void move(to)}
          />
        ))}
        {canCancel && !cancelling && (
          <Button
            variant="danger"
            icon={XCircle}
            label="İptal et"
            disabled={moving}
            onClick={() => setCancelling(true)}
          />
        )}
      </div>
      {cancelling && (
        <form className={styles.planForm} onSubmit={submitCancel} noValidate>
          <TextArea
            label="İptal gerekçesi"
            helper="Müşteri vazgeçti, araç iade edildi gibi; en fazla 200 karakter."
            value={reason}
            maxLength={200}
            onChange={(event) => setReason(event.target.value)}
          />
          <div className={pageStyles.actions}>
            <Button
              type="submit"
              variant="danger"
              label="İptali onayla"
              loading={busy === "cancelled"}
              disabled={moving}
            />
            <Button
              variant="secondary"
              label="Vazgeç"
              onClick={() => setCancelling(false)}
            />
          </div>
        </form>
      )}
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
    </section>
  );
}
