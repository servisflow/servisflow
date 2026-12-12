import {
  CircleCheck,
  CircleX,
  Clock,
  TriangleAlert,
  type LucideIcon,
} from "lucide-react";
import type { AppointmentOut } from "../../api/appointments";

export type Tone = "info" | "success" | "warning" | "neutral";

export type Look = {
  label: string;
  short: string;
  tone: Tone;
  icon: LucideIcon;
};

/** Başlangıçtan bu yana geçen dakika; geç kalan randevunun metni için. */
export const lateMinutes = (appointment: AppointmentOut, now: Date) =>
  Math.max(
    1,
    Math.floor((now.getTime() - Date.parse(appointment.starts_at)) / 60_000),
  );

/**
 * Randevunun görünen durumu (S11 Durumlar, BR-19). "Gecikti" saklanmaz:
 * sunucunun `late` bayrağından gelir. Renk tek bilgi değildir; metin ve
 * simge de durumu söyler.
 */
export function lookOf(appointment: AppointmentOut, now: Date): Look {
  if (appointment.status === "arrived") {
    return {
      label: appointment.work_order_id ? "Geldi · kabul açıldı" : "Geldi",
      short: "Geldi",
      tone: "success",
      icon: CircleCheck,
    };
  }
  if (appointment.status === "no_show") {
    return {
      label: "Gelmedi",
      short: "Gelmedi",
      tone: "neutral",
      icon: CircleX,
    };
  }
  if (appointment.late) {
    return {
      label: `Bekleniyor · ${lateMinutes(appointment, now)} dk gecikti`,
      short: "Gecikti",
      tone: "warning",
      icon: TriangleAlert,
    };
  }
  return {
    label: "Bekleniyor",
    short: "Bekleniyor",
    tone: "info",
    icon: Clock,
  };
}

/** "7 randevu · 2 geldi · 1 gelmedi". */
export function summaryOf(appointments: AppointmentOut[]): string {
  const count = (status: AppointmentOut["status"]) =>
    appointments.filter((item) => item.status === status).length;
  return [
    `${appointments.length} randevu`,
    `${count("arrived")} geldi`,
    `${count("no_show")} gelmedi`,
  ].join(" · ");
}
