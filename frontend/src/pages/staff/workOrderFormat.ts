// İş emri ekranlarının gösterim biçimleri. Tutar kuruş tamsayıdır (BR-01);
// TL'ye bölme yapılmaz, kuruş basamakları ayrılarak yazılır.

const NUMBER = new Intl.NumberFormat("tr-TR");
const ZONE = "Europe/Istanbul";

const DATE_TIME = new Intl.DateTimeFormat("tr-TR", {
  timeZone: ZONE,
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

// "2026-10-22 17:30" biçimini veren yerel ayar; datetime-local alanının değeri.
const INPUT_VALUE = new Intl.DateTimeFormat("sv-SE", {
  timeZone: ZONE,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
});

/** 468000 -> "4.680,00 ₺" */
export function formatKurus(kurus: number) {
  const sign = kurus < 0 ? "-" : "";
  const absolute = Math.abs(kurus);
  const cents = absolute % 100;
  const lira = (absolute - cents) / 100;
  return `${sign}${NUMBER.format(lira)},${String(cents).padStart(2, "0")} ₺`;
}

/** quantity_x100: 150 -> "1,5", 33 -> "0,33", 100 -> "1" */
export function formatQuantity(x100: number) {
  const cents = x100 % 100;
  const whole = NUMBER.format((x100 - cents) / 100);
  if (cents === 0) {
    return whole;
  }
  return `${whole},${String(cents).padStart(2, "0").replace(/0$/, "")}`;
}

/** Zaman İstanbul saatiyle gösterilir (BR-15). */
export const formatDateTime = (iso: string) => DATE_TIME.format(new Date(iso));

/** API'deki zamanın datetime-local alanındaki İstanbul saati: "2026-10-22T17:30". */
export const toInputValue = (iso: string) =>
  INPUT_VALUE.format(new Date(iso)).replace(" ", "T");

/** Formdaki ondalık virgülü API'nin beklediği noktaya çevirir: "0,33" -> "0.33". */
export const toDecimal = (text: string) => text.trim().replace(",", ".");
