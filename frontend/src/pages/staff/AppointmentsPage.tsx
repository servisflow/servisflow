import { CalendarDays, ChevronLeft, ChevronRight, Plus } from "lucide-react";
import { useEffect, useState } from "react";
import { fetchCalendar, type AppointmentOut } from "../../api/appointments";
import { errorMessage } from "../../api/client";
import { Banner } from "../../components/Banner/Banner";
import { Button } from "../../components/Button/Button";
import { EmptyState } from "../../components/EmptyState/EmptyState";
import { IconButton } from "../../components/IconButton/IconButton";
import { SegmentedControl } from "../../components/SegmentedControl/SegmentedControl";
import { AppointmentDialog } from "./AppointmentDialog";
import { AppointmentPanel } from "./AppointmentPanel";
import styles from "./AppointmentsPage.module.css";
import pageStyles from "./StaffPage.module.css";
import {
  addDays,
  clockOf,
  clockText,
  dayOf,
  dayTitle,
  formatDay,
  hourRows,
  minutesOf,
  mondayOf,
  shortDayTitle,
  slotRows,
  SLOT_MINUTES,
} from "./appointmentDates";
import { lookOf, summaryOf } from "./appointmentLook";

type Mode = "day" | "week";
type Loaded =
  | { kind: "loading" }
  | { kind: "loaded"; items: AppointmentOut[] }
  | { kind: "failed"; message: string };

const MODES = [
  { value: "day", label: "Gün" },
  { value: "week", label: "Hafta" },
] as const;

function useCalendar(start: string, days: number) {
  const key = `${start}/${days}`;
  const [state, setState] = useState<{ key: string; value: Loaded }>({
    key,
    value: { kind: "loading" },
  });
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    fetchCalendar(start, days).then(
      (items) => active && setState({ key, value: { kind: "loaded", items } }),
      (error: unknown) =>
        active &&
        setState({
          key,
          value: { kind: "failed", message: errorMessage(error) },
        }),
    );
    return () => {
      active = false;
    };
  }, [key, start, days, version]);
  const value: Loaded = state.key === key ? state.value : { kind: "loading" };
  return { value, reload: () => setVersion((n) => n + 1) };
}

/** Randevu satırı ya da hücre kartı; seçili olan `aria-pressed` taşır. */
function AppointmentButton({
  appointment,
  now,
  selected,
  compact,
  onSelect,
}: {
  appointment: AppointmentOut;
  now: Date;
  selected: boolean;
  compact: boolean;
  onSelect: () => void;
}) {
  const look = lookOf(appointment, now);
  const Icon = look.icon;
  return (
    <button
      type="button"
      className={compact ? styles.cell : styles.item}
      data-tone={look.tone}
      aria-pressed={selected}
      onClick={onSelect}
    >
      <span className={styles.time}>{clockOf(appointment.starts_at)}</span>
      <span
        className={styles.plate}
        data-struck={appointment.status === "no_show" || undefined}
      >
        {appointment.plate}
      </span>
      {!compact && (
        <span className={styles.detail}>
          {[appointment.vehicle, appointment.customer_name, appointment.note]
            .filter(Boolean)
            .join(" · ")}
        </span>
      )}
      <span className={styles.state}>
        <Icon className={styles.stateIcon} aria-hidden />
        {compact ? look.short : look.label}
      </span>
    </button>
  );
}

function DayView({
  day,
  items,
  now,
  selectedId,
  onSelect,
}: {
  day: string;
  items: AppointmentOut[];
  now: Date;
  selectedId: number | null;
  onSelect: (id: number) => void;
}) {
  const rows = slotRows(items.map((item) => clockOf(item.starts_at)));
  const nowMinutes = dayOf(now) === day ? minutesOf(clockOf(now)) : null;
  return (
    <section
      className={styles.grid}
      aria-label={`${dayTitle(day)} randevuları`}
    >
      <div className={styles.gridHead}>
        <span>Saat</span>
        <span>{`${dayTitle(day)} · her satır 30 dakika`}</span>
      </div>
      <ol className={styles.rows}>
        {rows.map((start) => {
          const inSlot = items.filter(
            (item) => minutesOf(clockOf(item.starts_at)) === start,
          );
          const current =
            nowMinutes !== null &&
            nowMinutes >= start &&
            nowMinutes < start + SLOT_MINUTES;
          return (
            <li key={start} className={styles.row} data-half={start % 60 !== 0}>
              <span className={styles.rowTime}>{clockText(start)}</span>
              <div className={styles.rowItems}>
                {inSlot.map((item) => (
                  <AppointmentButton
                    key={item.id}
                    appointment={item}
                    now={now}
                    compact={false}
                    selected={item.id === selectedId}
                    onSelect={() => onSelect(item.id)}
                  />
                ))}
                {current && (
                  <span className={styles.now}>{`Şimdi ${clockOf(now)}`}</span>
                )}
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

function WeekView({
  monday,
  items,
  now,
  onSelect,
}: {
  monday: string;
  items: AppointmentOut[];
  now: Date;
  onSelect: (item: AppointmentOut) => void;
}) {
  const sunday = addDays(monday, 6);
  const days = Array.from({ length: 7 }, (_, i) => addDays(monday, i)).filter(
    (day) =>
      day !== sunday || items.some((item) => dayOf(item.starts_at) === sunday),
  );
  const hours = hourRows(items.map((item) => clockOf(item.starts_at)));
  const today = dayOf(now);
  return (
    <table className={styles.week}>
      <caption className={pageStyles.pageTitle}>Haftanın randevuları</caption>
      <thead>
        <tr>
          <th scope="col">Saat</th>
          {days.map((day) => {
            const count = items.filter(
              (item) => dayOf(item.starts_at) === day,
            ).length;
            return (
              <th key={day} scope="col" data-today={day === today}>
                <span>{shortDayTitle(day)}</span>
                <small>{`${count} randevu${day === today ? " · bugün" : ""}`}</small>
              </th>
            );
          })}
        </tr>
      </thead>
      <tbody>
        {hours.map((hour) => (
          <tr key={hour}>
            <th scope="row">{clockText(hour * 60)}</th>
            {days.map((day) => (
              <td key={day} data-today={day === today}>
                {items
                  .filter(
                    (item) =>
                      dayOf(item.starts_at) === day &&
                      Math.floor(minutesOf(clockOf(item.starts_at)) / 60) ===
                        hour,
                  )
                  .map((item) => (
                    <AppointmentButton
                      key={item.id}
                      appointment={item}
                      now={now}
                      compact
                      selected={false}
                      onSelect={() => onSelect(item)}
                    />
                  ))}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Toolbar({
  mode,
  day,
  summary,
  onMode,
  onDay,
  onNew,
}: {
  mode: Mode;
  day: string;
  summary: string | null;
  onMode: (mode: Mode) => void;
  onDay: (day: string) => void;
  onNew: () => void;
}) {
  const step = mode === "day" ? 1 : 7;
  const monday = mondayOf(day);
  const title =
    mode === "day"
      ? dayTitle(day)
      : `${formatDay(monday)} – ${formatDay(addDays(monday, 5))}`;
  const unit = mode === "day" ? "gün" : "hafta";
  return (
    <div className={styles.toolbar}>
      <SegmentedControl<Mode>
        legend="Görünüm"
        name="appointment-view"
        options={MODES}
        value={mode}
        onChange={onMode}
      />
      <IconButton
        label={`Önceki ${unit}`}
        icon={ChevronLeft}
        variant="secondary"
        onClick={() => onDay(addDays(day, -step))}
      />
      <h2 className={styles.title} aria-live="polite">
        {title}
      </h2>
      <IconButton
        label={`Sonraki ${unit}`}
        icon={ChevronRight}
        variant="secondary"
        onClick={() => onDay(addDays(day, step))}
      />
      <Button
        variant="secondary"
        label={mode === "day" ? "Bugün" : "Bu hafta"}
        onClick={() => onDay(dayOf(new Date()))}
      />
      <span className={styles.summary}>{summary}</span>
      <Button icon={Plus} label="Yeni randevu" onClick={onNew} />
    </div>
  );
}

type DialogState = { kind: "closed" } | { kind: "new" } | { kind: "edit" };

/** S11 Randevular (UC-08, FR-16): gün ve hafta görünümü, yeni randevu. */
export function AppointmentsPage() {
  const [mode, setMode] = useState<Mode>("day");
  const [day, setDay] = useState(() => dayOf(new Date()));
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [dialog, setDialog] = useState<DialogState>({ kind: "closed" });
  const start = mode === "day" ? day : mondayOf(day);
  const { value, reload } = useCalendar(start, mode === "day" ? 1 : 7);
  const now = new Date();
  const items = value.kind === "loaded" ? value.items : [];
  const selected = items.find((item) => item.id === selectedId) ?? null;

  const open = (item: AppointmentOut) => {
    setDay(dayOf(item.starts_at));
    setMode("day");
    setSelectedId(item.id);
  };

  return (
    <div className={styles.page}>
      <h1 className={pageStyles.pageTitle}>Randevular</h1>
      <Toolbar
        mode={mode}
        day={day}
        summary={value.kind === "loaded" ? summaryOf(items) : null}
        onMode={setMode}
        onDay={setDay}
        onNew={() => setDialog({ kind: "new" })}
      />
      <CalendarBody
        mode={mode}
        day={day}
        value={value}
        now={now}
        selected={selected}
        onSelect={(item) => open(item)}
        onNew={() => setDialog({ kind: "new" })}
        onRetry={reload}
        onChanged={reload}
        onDeleted={() => {
          setSelectedId(null);
          reload();
        }}
        onEdit={() => setDialog({ kind: "edit" })}
      />
      {dialog.kind !== "closed" && (
        <AppointmentDialog
          editing={dialog.kind === "edit" ? selected : null}
          initialDay={day < dayOf(now) ? dayOf(now) : day}
          known={items}
          onClose={() => setDialog({ kind: "closed" })}
          onSaved={(saved) => {
            setDialog({ kind: "closed" });
            open(saved);
            reload();
          }}
          onOpenExisting={(id) => {
            setDialog({ kind: "closed" });
            const existing = items.find((item) => item.id === id);
            if (existing) open(existing);
          }}
        />
      )}
    </div>
  );
}

function CalendarBody({
  mode,
  day,
  value,
  now,
  selected,
  onSelect,
  onNew,
  onRetry,
  onChanged,
  onDeleted,
  onEdit,
}: {
  mode: Mode;
  day: string;
  value: Loaded;
  now: Date;
  selected: AppointmentOut | null;
  onSelect: (item: AppointmentOut) => void;
  onNew: () => void;
  onRetry: () => void;
  onChanged: () => void;
  onDeleted: () => void;
  onEdit: () => void;
}) {
  if (value.kind === "loading") {
    return <p className={pageStyles.muted}>Takvim yükleniyor…</p>;
  }
  if (value.kind === "failed") {
    return (
      <Banner tone="danger" title="Takvim yüklenemedi">
        <span>{value.message}</span>
        <Button variant="ghost" label="Yeniden dene" onClick={onRetry} />
      </Banner>
    );
  }
  if (mode === "week") {
    return (
      <WeekView
        monday={mondayOf(day)}
        items={value.items}
        now={now}
        onSelect={onSelect}
      />
    );
  }
  return (
    <div className={styles.columns}>
      <div className={styles.main}>
        {value.items.length === 0 ? (
          <EmptyState
            icon={CalendarDays}
            title="Bu gün randevu yok"
            description="Telefonla ya da WhatsApp ile gelen talebi plakayla arayıp boş bir saate ekleyin."
            action={<Button icon={Plus} label="Yeni randevu" onClick={onNew} />}
          />
        ) : (
          <DayView
            day={day}
            items={value.items}
            now={now}
            selectedId={selected?.id ?? null}
            onSelect={(id) =>
              onSelect(value.items.find((item) => item.id === id)!)
            }
          />
        )}
      </div>
      {selected && (
        <AppointmentPanel
          key={selected.id}
          appointment={selected}
          now={now}
          actions={{ onChanged, onDeleted, onEdit }}
        />
      )}
    </div>
  );
}
