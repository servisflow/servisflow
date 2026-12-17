/** Rapor ekranının dönemleri ve süre metinleri (S12, BR-15, BR-27). */
import { addDays, dayOf, formatDay, mondayOf } from "./appointmentDates";

export type Period = "today" | "week" | "month";

export const PERIODS = [
  { value: "today", label: "Bugün" },
  { value: "week", label: "Bu hafta" },
  { value: "month", label: "Bu ay" },
] as const;

const PERIOD_NAME: Record<Period, string> = {
  today: "bugün",
  week: "bu hafta",
  month: "bu ay",
};

export const periodName = (period: Period) => PERIOD_NAME[period];

/** Dönemin İstanbul günleri: [başlangıç, bitiş], ikisi de dahil. */
export function periodRange(period: Period, now: Date): [string, string] {
  const today = dayOf(now);
  if (period === "today") {
    return [today, today];
  }
  if (period === "week") {
    const monday = mondayOf(today);
    return [monday, addDays(monday, 6)];
  }
  const first = `${today.slice(0, 8)}01`;
  const nextMonth = addDays(first, 32);
  return [first, addDays(`${nextMonth.slice(0, 8)}01`, -1)];
}

export const rangeText = ([start, end]: [string, string]) =>
  start === end ? formatDay(start) : `${formatDay(start)} – ${formatDay(end)}`;

/** 2592 dk → "1,8 gün"; 150 dk → "2 sa 30 dk"; 45 → "45 dk"; 0 → "< 1 dk". */
export function durationText(minutes: number): string {
  if (minutes >= 24 * 60) {
    const tenths = Math.round(minutes / 144);
    return `${Math.floor(tenths / 10)},${tenths % 10} gün`.replace(",0 ", " ");
  }
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  if (minutes < 1) return "< 1 dk";
  if (hours === 0) return `${rest} dk`;
  return rest === 0 ? `${hours} sa` : `${hours} sa ${rest} dk`;
}

/** Gecikme: bir günden uzunsa gün, değilse saat ve dakika. */
export function lateText(minutes: number): string {
  if (minutes >= 24 * 60) {
    return `${Math.floor(minutes / (24 * 60))} gün`;
  }
  return durationText(minutes);
}

/** Saat (x100) → "6,5 sa". */
export const hoursText = (x100: number) =>
  `${(x100 / 100).toLocaleString("tr-TR", { maximumFractionDigits: 1 })} sa`;
