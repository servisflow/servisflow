import { Car, Search } from "lucide-react";
import { useEffect, useId, useState, type FormEvent } from "react";
import { Link } from "react-router";
import {
  createAppointment,
  updateAppointment,
  type AppointmentOut,
} from "../../api/appointments";
import { ApiError, errorMessage } from "../../api/client";
import { searchVehicles } from "../../api/vehicles";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { DateTimeField } from "../../components/DateTimeField/DateTimeField";
import { Dialog } from "../../components/Dialog/Dialog";
import { Select } from "../../components/Select/Select";
import { TextArea } from "../../components/TextArea/TextArea";
import { TextField } from "../../components/TextField/TextField";
import styles from "./AppointmentsPage.module.css";
import pageStyles from "./StaffPage.module.css";
import { clockOf, dayOf, TIME_OPTIONS, weekdayName } from "./appointmentDates";

/** Seçilen araç: aramadan ya da değiştirilen randevudan. */
type Picked = { id: number; title: string; detail: string };

type Errors = {
  vehicle_id?: string;
  starts_at?: string;
  note?: string;
  general?: string;
  existingId?: number;
};

function errorsOf(error: unknown): Errors {
  if (!(error instanceof ApiError)) {
    return { general: errorMessage(error) };
  }
  if (error.existingId !== undefined && error.field === "starts_at") {
    return { general: error.message, existingId: error.existingId };
  }
  if (
    error.field === "vehicle_id" ||
    error.field === "starts_at" ||
    error.field === "note"
  ) {
    return { [error.field]: error.message };
  }
  return { general: error.message };
}

/** Araç arama: plaka, telefon ya da müşteri adı (FR-03 araması). */
function VehiclePicker({
  picked,
  onPick,
  errorText,
}: {
  picked: Picked | null;
  onPick: (vehicle: Picked | null) => void;
  errorText?: string;
}) {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<Picked[]>([]);
  useEffect(() => {
    const text = query.trim();
    if (text.length < 2) return;
    let active = true;
    const timer = setTimeout(() => {
      searchVehicles(text).then(
        (out) =>
          active &&
          setHits(
            out.hits.map((hit) => ({
              id: hit.vehicle_id,
              title: `${hit.plate} · ${[hit.brand, hit.model, hit.model_year].filter(Boolean).join(" ")}`,
              detail: `${hit.owner_name} · ${hit.owner_phone_masked}`,
            })),
          ),
        () => active && setHits([]),
      );
    }, 250);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query]);

  if (picked) {
    return (
      <div className={styles.pickedRow}>
        <PickedVehicle picked={picked} />
        <Button
          type="button"
          variant="ghost"
          label="Aracı değiştir"
          onClick={() => onPick(null)}
        />
      </div>
    );
  }
  const shown = query.trim().length >= 2 ? hits : [];
  return (
    <div className={styles.picker}>
      <TextField
        label="Araç"
        type="search"
        leadingIcon={Search}
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        helper="Plaka, telefon ya da müşteri adıyla arayın"
        errorText={errorText}
      />
      {shown.length > 0 && (
        <ul className={styles.hits} aria-label="Bulunan araçlar">
          {shown.map((hit) => (
            <li key={hit.id}>
              <button
                type="button"
                className={styles.hit}
                onClick={() => onPick(hit)}
              >
                <strong>{hit.title}</strong>
                <span>{hit.detail}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className={styles.hint}>
        Araç kayıtlı değil mi?{" "}
        <Link to="/araclar/yeni" className={pageStyles.link}>
          Hızlı araç kaydı
        </Link>
      </p>
    </div>
  );
}

/** Seçilen dilimdeki diğer randevuların sayısı (takvimde yüklüyse). */
function slotHelper(
  known: AppointmentOut[],
  day: string,
  time: string,
  ownId?: number,
) {
  const others = known.filter(
    (item) =>
      item.id !== ownId &&
      dayOf(item.starts_at) === day &&
      clockOf(item.starts_at) === time,
  ).length;
  return others === 0
    ? "Bu saatte başka randevu yok"
    : `Bu saatte ${others} randevu daha var`;
}

function initialValues(editing: AppointmentOut | null, initialDay: string) {
  if (!editing) {
    return { picked: null, day: initialDay, time: "09:00", note: "" };
  }
  const picked: Picked = {
    id: editing.vehicle_id,
    title: `${editing.plate} · ${editing.vehicle}`,
    detail: `${editing.customer_name} · ${editing.phone_masked}`,
  };
  return {
    picked: picked as Picked | null,
    day: dayOf(editing.starts_at),
    time: clockOf(editing.starts_at),
    note: editing.note ?? "",
  };
}

const save = (
  editing: AppointmentOut | null,
  vehicleId: number,
  starts_at: string,
  note: string,
) =>
  editing
    ? updateAppointment(editing.id, { starts_at, note })
    : createAppointment({ vehicle_id: vehicleId, starts_at, note });

function PickedVehicle({ picked }: { picked: Picked }) {
  return (
    <div className={styles.picked}>
      <Car className={styles.pickedIcon} aria-hidden />
      <div className={styles.pickedText}>
        <strong>{picked.title}</strong>
        <span>{picked.detail}</span>
      </div>
    </div>
  );
}

/**
 * S11 Yeni randevu ve Değiştir penceresi (FR-16, BR-19). Saat seçenekleri
 * :00 ve :30'dur; sunucu geçmiş saati ve aynı gün ikinci randevuyu reddeder.
 */
export function AppointmentDialog({
  editing,
  initialDay,
  known,
  onSaved,
  onOpenExisting,
  onClose,
}: {
  editing: AppointmentOut | null;
  initialDay: string;
  known: AppointmentOut[];
  onSaved: (saved: AppointmentOut) => void;
  onOpenExisting: (id: number) => void;
  onClose: () => void;
}) {
  const formId = useId();
  const [initial] = useState(() => initialValues(editing, initialDay));
  const [picked, setPicked] = useState(initial.picked);
  const [day, setDay] = useState(initial.day);
  const [time, setTime] = useState(initial.time);
  const [note, setNote] = useState(initial.note);
  const [errors, setErrors] = useState<Errors>({});
  const [sending, setSending] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!picked) {
      setErrors({ vehicle_id: "Aracı arayıp seçin." });
      return;
    }
    setSending(true);
    setErrors({});
    try {
      onSaved(await save(editing, picked.id, `${day}T${time}`, note));
    } catch (error) {
      setErrors(errorsOf(error));
    } finally {
      setSending(false);
    }
  };

  return (
    <Dialog
      open
      title={editing ? "Randevuyu değiştir" : "Yeni randevu"}
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" label="Vazgeç" onClick={onClose} />
          <Button
            type="submit"
            form={formId}
            label="Kaydet"
            loading={sending}
          />
        </>
      }
    >
      <form
        id={formId}
        className={styles.dialogForm}
        onSubmit={submit}
        noValidate
        aria-label={editing ? "Randevuyu değiştir" : "Yeni randevu"}
      >
        {editing && picked ? (
          <PickedVehicle picked={picked} />
        ) : (
          <VehiclePicker
            picked={picked}
            onPick={setPicked}
            errorText={errors.vehicle_id}
          />
        )}
        <div className={styles.when}>
          <DateTimeField
            kind="date"
            label="Tarih"
            value={day}
            onChange={(event) => setDay(event.target.value)}
            helper={day ? weekdayName(day) : undefined}
          />
          <Select
            label="Saat"
            options={TIME_OPTIONS.map((value) => ({ value, label: value }))}
            value={time}
            onChange={(event) => setTime(event.target.value)}
            helper={slotHelper(known, day, time, editing?.id)}
            errorText={errors.starts_at}
          />
        </div>
        <TextArea
          label="Talep"
          value={note}
          onChange={(event) => setNote(event.target.value)}
          errorText={errors.note}
          rows={3}
        />
        {errors.general && (
          <Banner tone="warning">
            <span>{errors.general}</span>
            {errors.existingId !== undefined && (
              <Button
                type="button"
                variant="ghost"
                label="Randevuyu aç"
                onClick={() => onOpenExisting(errors.existingId!)}
              />
            )}
          </Banner>
        )}
      </form>
    </Dialog>
  );
}
