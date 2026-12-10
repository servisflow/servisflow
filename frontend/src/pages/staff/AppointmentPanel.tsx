import {
  ClipboardCheck,
  Copy,
  MessageCircle,
  Pencil,
  Trash2,
  CircleX,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";
import {
  arriveAppointment,
  deleteAppointment,
  markNoShow,
  type AppointmentOut,
} from "../../api/appointments";
import { errorMessage } from "../../api/client";
import { Button } from "../../components/Button/Button";
import { Card } from "../../components/Card/Card";
import { Chip } from "../../components/Chip/Chip";
import { Dialog } from "../../components/Dialog/Dialog";
import {
  KeyValueList,
  KeyValueRow,
} from "../../components/KeyValueRow/KeyValueRow";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import styles from "./AppointmentsPage.module.css";
import pageStyles from "./StaffPage.module.css";
import { clockOf } from "./appointmentDates";
import { lookOf } from "./appointmentLook";
import { formatDateTime } from "./workOrderFormat";

type Actions = {
  onChanged: (next: AppointmentOut) => void;
  onDeleted: () => void;
  onEdit: () => void;
};

function useAction(onError: (message: string) => void) {
  const [busy, setBusy] = useState(false);
  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    try {
      await work();
    } catch (error) {
      onError(errorMessage(error));
    } finally {
      setBusy(false);
    }
  };
  return { busy, run };
}

/** Geldi · Kabul başlat: randevu Geldi olur, kabul formu randevuyla açılır. */
function StartIntake({
  appointment,
  onError,
}: {
  appointment: AppointmentOut;
  onError: (message: string) => void;
}) {
  const navigate = useNavigate();
  const { busy, run } = useAction(onError);
  const label =
    appointment.status === "expected" ? "Geldi · Kabul başlat" : "Kabul başlat";
  return (
    <Button
      type="button"
      icon={ClipboardCheck}
      label={label}

      loading={busy}
      onClick={() =>
        run(async () => {
          await arriveAppointment(appointment.id);
          navigate(
            `/araclar/${appointment.vehicle_id}/kabul?randevu=${appointment.id}`,
          );
        })
      }
    />
  );
}

function MessageActions({ appointment }: { appointment: AppointmentOut }) {
  const [copied, setCopied] = useState<string>();
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(appointment.message);
      setCopied("Mesaj metni kopyalandı.");
    } catch {
      setCopied("Metin kopyalanamadı. Metni seçip kendiniz kopyalayın.");
    }
  };
  return (
    <>
      <div className={styles.pair}>
        <a
          href={appointment.whatsapp_url}
          target="_blank"
          rel="noopener noreferrer"
          className={pageStyles.linkButton}
        >
          <MessageCircle className={pageStyles.linkIcon} aria-hidden />
          {"WhatsApp'ta aç"}
        </a>
        <Button
          type="button"
          variant="secondary"
          icon={Copy}
          label="Metni kopyala"
          onClick={copy}
        />
      </div>
      {copied && (
        <p role="status" className={styles.hint}>
          {copied}
        </p>
      )}
    </>
  );
}

function DeleteDialog({
  appointment,
  onDeleted,
  onClose,
}: {
  appointment: AppointmentOut;
  onDeleted: () => void;
  onClose: () => void;
}) {
  const [error, setError] = useState<string>();
  const { busy, run } = useAction(setError);
  return (
    <Dialog
      open
      title="Randevuyu sil"
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" label="Vazgeç" onClick={onClose} />
          <Button
            variant="danger"
            label="Sil"
            loading={busy}
            onClick={() =>
              run(async () => {
                await deleteAppointment(appointment.id);
                onDeleted();
              })
            }
          />
        </>
      }
    >
      <p>
        {`${appointment.plate} için ${formatDateTime(appointment.starts_at)} randevusu silinsin mi? Silinen randevu geri gelmez.`}
      </p>
      {error && (
        <p role="alert" className={pageStyles.alert}>
          {error}
        </p>
      )}
    </Dialog>
  );
}

/** Bekleyen randevunun ikincil eylemleri: Gelmedi, Değiştir, Sil. */
function ExpectedActions({
  appointment,
  actions,
  onError,
}: {
  appointment: AppointmentOut;
  actions: Actions;
  onError: (message: string) => void;
}) {
  const { busy, run } = useAction(onError);
  const [deleting, setDeleting] = useState(false);
  return (
    <div className={styles.links}>
      {appointment.late && (
        <Button
          type="button"
          variant="ghost"
          icon={CircleX}
          label="Gelmedi"
          loading={busy}
          onClick={() =>
            run(async () => actions.onChanged(await markNoShow(appointment.id)))
          }
        />
      )}
      <Button
        type="button"
        variant="ghost"
        icon={Pencil}
        label="Değiştir"
        onClick={actions.onEdit}
      />
      <Button
        type="button"
        variant="ghost"
        icon={Trash2}
        label="Randevuyu sil"
        onClick={() => setDeleting(true)}
      />
      {deleting && (
        <DeleteDialog
          appointment={appointment}
          onDeleted={actions.onDeleted}
          onClose={() => setDeleting(false)}
        />
      )}
    </div>
  );
}

function LinkedIntake({ appointment }: { appointment: AppointmentOut }) {
  if (appointment.work_order_id === null) {
    return <>Yok</>;
  }
  return (
    <Link
      to={`/is-emirleri/${appointment.work_order_id}`}
      className={pageStyles.link}
    >
      {`İş emri ${appointment.work_order_number}`}
    </Link>
  );
}

/**
 * Seçili randevu (Figma S11 sağ sütun): araç ve müşteri, durum, zaman,
 * talep, kaydeden, bağlı kabul; Geldi · Kabul başlat, mesaj, Gelmedi,
 * Değiştir, Sil. Altında müşteriye gidecek hazır metin (K2).
 */
export function AppointmentPanel({
  appointment,
  now,
  actions,
}: {
  appointment: AppointmentOut;
  now: Date;
  actions: Actions;
}) {
  const [error, setError] = useState<string>();
  const look = lookOf(appointment, now);
  const canStart =
    appointment.status !== "no_show" && appointment.work_order_id === null;
  return (
    <div className={styles.panel}>
      <Card
        padding="lg"
        title={`Randevu · ${clockOf(appointment.starts_at)}`}
        subtitle="Seçili randevu"
      >
        <div className={styles.panelVehicle}>
          <LicensePlate
            plate={appointment.plate}
            region={appointment.plate_foreign ? "foreign" : "tr"}
          />
          <div className={styles.pickedText}>
            <strong>{appointment.vehicle}</strong>
            <span>{`${appointment.customer_name} · ${appointment.phone_masked}`}</span>
          </div>
        </div>
        <div className={styles.chipRow}>
          <Chip label={look.label} tone={look.tone} />
        </div>
        <KeyValueList>
          <KeyValueRow
            label="Zaman"
            value={formatDateTime(appointment.starts_at)}
          />
          <KeyValueRow label="Talep" value={appointment.note ?? "—"} />
          <KeyValueRow
            label="Kaydeden"
            value={`${appointment.created_by_name} · ${formatDateTime(appointment.created_at)}`}
          />
          <KeyValueRow
            label="Bağlı kabul"
            value={<LinkedIntake appointment={appointment} />}
          />
        </KeyValueList>
        {error && (
          <p role="alert" className={pageStyles.alert}>
            {error}
          </p>
        )}
        <div className={styles.actions}>
          {canStart && (
            <StartIntake appointment={appointment} onError={setError} />
          )}
          {appointment.status === "expected" && (
            <>
              <MessageActions appointment={appointment} />
              <ExpectedActions
                appointment={appointment}
                actions={actions}
                onError={setError}
              />
            </>
          )}
        </div>
      </Card>
      <Card
        padding="lg"
        title="Hazır mesaj metni"
        subtitle="WhatsApp bu metinle açılır; mesajı danışman gönderir"
      >
        <p className={styles.message}>{appointment.message}</p>
      </Card>
    </div>
  );
}
