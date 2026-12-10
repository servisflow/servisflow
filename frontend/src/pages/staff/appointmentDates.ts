/**
 * Randevu takviminin tarih hesapları (S11; BR-15, BR-19). Günler İstanbul
 * günüdür ve "YYYY-MM-DD" metniyle taşınır; gün aritmetiği UTC gece
 * yarısında yapılır, böylece tarayıcının saat dilimi sonucu değiştirmez.
 */

const ZONE = "Europe/Istanbul";
const DAY_KEY = new Intl.DateTimeFormat("en-CA", {
  timeZone: ZONE,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
});
const CLOCK = new Intl.DateTimeFormat("tr-TR", {
  timeZone: ZONE,
  hour: "2-digit",
  minute: "2-digit",
});
const WEEKDAYS = [
  "Pazar",
  "Pazartesi",
  "Salı",
  "Çarşamba",
  "Perşembe",
  "Cuma",
  "Cumartesi",
];
const SHORT_WEEKDAYS = ["Paz", "Pzt", "Sal", "Çar", "Per", "Cum", "Cmt"];

/** Takvimin varsayılan çalışma saatleri (Figma S11: 08:00–18:00). */
export const DAY_START = 8 * 60;
export const DAY_END = 18 * 60;
export const SLOT_MINUTES = 30;

/** Bir anın İstanbul günü: "2026-12-07". */
export const dayOf = (moment: Date | string) =>
  DAY_KEY.format(new Date(moment));

/** Bir anın İstanbul saati: "11:00". */
export const clockOf = (moment: Date | string) =>
  CLOCK.format(new Date(moment));

/** "11:30" → 690. */
export const minutesOf = (text: string) => {
  const [hour = 0, minute = 0] = text.split(":").map(Number);
  return hour * 60 + minute;
};

/** 690 → "11:30". */
export const clockText = (minutes: number) =>
  `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;

const utcDate = (day: string) => new Date(`${day}T00:00:00Z`);

export const addDays = (day: string, days: number) => {
  const date = utcDate(day);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
};

/** Haftanın pazartesisi. */
export const mondayOf = (day: string) => {
  const weekday = utcDate(day).getUTCDay();
  return addDays(day, weekday === 0 ? -6 : 1 - weekday);
};

export const weekdayOf = (day: string) => utcDate(day).getUTCDay();

/** "2026-12-07" → "07.12.2026". */
export const formatDay = (day: string) => day.split("-").reverse().join(".");

/** "Pazartesi · 07.12.2026". */
export const dayTitle = (day: string) =>
  `${WEEKDAYS[weekdayOf(day)]} · ${formatDay(day)}`;

/** "Pzt 07.12". */
export const shortDayTitle = (day: string) =>
  `${SHORT_WEEKDAYS[weekdayOf(day)]} ${formatDay(day).slice(0, 5)}`;

export const weekdayName = (day: string) => WEEKDAYS[weekdayOf(day)];

/**
 * Gün görünümünün satırları: 08:00–17:30, dışarıda kalan randevu varsa
 * aralık o saati de kapsayacak kadar genişler.
 */
export function slotRows(times: string[]): number[] {
  const minutes = times.map(minutesOf);
  const first = Math.min(DAY_START, ...minutes);
  const last = Math.max(DAY_END - SLOT_MINUTES, ...minutes);
  const rows = [];
  for (let at = first; at <= last; at += SLOT_MINUTES) {
    rows.push(at);
  }
  return rows;
}

/** Hafta görünümünün saat satırları: 08–17, dışarıdakiler de. */
export function hourRows(times: string[]): number[] {
  const hours = times.map((time) => Math.floor(minutesOf(time) / 60));
  const first = Math.min(DAY_START / 60, ...hours);
  const last = Math.max(DAY_END / 60 - 1, ...hours);
  const rows = [];
  for (let hour = first; hour <= last; hour += 1) {
    rows.push(hour);
  }
  return rows;
}

/** Yeni randevu penceresindeki saat seçenekleri: 07:00–21:30. */
export const TIME_OPTIONS = Array.from({ length: 30 }, (_, index) =>
  clockText(7 * 60 + index * SLOT_MINUTES),
);
