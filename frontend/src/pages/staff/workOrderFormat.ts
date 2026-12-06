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

export const NUMBER_INVALID =
  "Binlik için nokta (1.000), ondalık için virgül (1,5) kullanın.";

// Türkçe yazım: nokta yalnız 3 haneli grupları ayırır, virgül ondalıktır.
// Gruplu sayı 0 ile başlamaz: "0.500" bin değil, yanlış yazılmış yarımdır.
const TURKISH_NUMBER = /^([1-9]\d{0,2}(\.\d{3})+|\d+)(,\d+)?$/;

export type ParsedNumber =
  { ok: true; value: string } | { ok: false; error: string };

/**
 * Formdaki Türkçe sayıyı API'nin ondalık biçimine çevirir: "1.000" -> "1000",
 * "1.250,5" -> "1250.5", "0,33" -> "0.33". Nokta 3 haneli grupları ayırmıyorsa
 * ("1.5", "10.00") ya da ilk grup 0 ile başlıyorsa ("0.500") yazım belirsizdir
 * ve hata döner. Boş metin boş gider;
 * zorunluluğu ve aralığı sunucu denetler (BR-02).
 */
export function parseNumber(text: string): ParsedNumber {
  const trimmed = text.trim();
  if (trimmed === "") {
    return { ok: true, value: "" };
  }
  if (!TURKISH_NUMBER.test(trimmed)) {
    return { ok: false, error: NUMBER_INVALID };
  }
  return { ok: true, value: trimmed.replace(/\./g, "").replace(",", ".") };
}

/** API biçimindeki sayının Türkçe yazımı: "1000.5" -> "1.000,5". */
export function formatDecimal(value: string) {
  const [whole = "0", fraction] = value.split(".");
  const grouped = NUMBER.format(BigInt(whole));
  return fraction === undefined ? grouped : `${grouped},${fraction}`;
}

/**
 * Formdaki sayının okunduğu değer; kaydetmeden önce alanın altında görünür:
 * ("tutar", "1.000", "TL") -> "Okunan tutar: 1.000 TL". Boş ya da belirsiz
 * yazımda metin yoktur; hatayı gönderimde alan gösterir.
 */
export function readBack(label: string, text: string, unit?: string) {
  const parsed = parseNumber(text);
  if (!parsed.ok || parsed.value === "") {
    return undefined;
  }
  const value = formatDecimal(parsed.value);
  return `Okunan ${label}: ${unit ? `${value} ${unit}` : value}`;
}
