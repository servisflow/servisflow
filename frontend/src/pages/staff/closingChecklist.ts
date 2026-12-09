import type { DeliveryOut } from "../../api/delivery";
import { STATUS_LABELS } from "../../labels";
import { formatKm } from "./useVehicleCard";
import { parseNumber } from "./workOrderFormat";

/**
 * Kapanış kontrolü (KT-3): maddeler tablonun sırasıyla. Ekran yalnız gösterir;
 * asıl denetim sunucudadır ve eksik madde 400 alır (BR-14). Sıra ve anlam
 * `services/delivery.py` içindeki `ChecklistItem` ile aynıdır.
 */
export type ChecklistItem = "ready" | "no_proposed" | "km_out" | "receiver";

export type Receiver = { name: string; png: string };

export type ChecklistRow = {
  item: ChecklistItem;
  title: string;
  done: boolean;
  /** Maddenin altındaki bilgi: tamamsa değer, eksikse ne yapılacağı. */
  meta: string;
};

/** Eksik madde, eylem çubuğundaki "N kontrol eksik: ..." metninde. */
export const MISSING_LABELS: Record<ChecklistItem, string> = {
  ready: "durum Teslime hazır değil",
  no_proposed: "karar bekleyen kalem",
  km_out: "çıkış km",
  receiver: "teslim alan imzası",
};

export const KM_MAX = 2_000_000;

/**
 * Km alanının değeri; boşsa null, yazım yanlışsa NaN. Okuma ortak Türkçe sayı
 * okuyucusundadır (`parseNumber`): "0.500" gibi belirsiz yazım reddedilir.
 * Km tam sayıdır; ondalık ya da güvenli tam sayı sınırını aşan değer NaN olur
 * (aşırı uzun sayı JSON'da null'a dönüşmesin diye).
 */
export function parseKm(text: string): number | null {
  const parsed = parseNumber(text);
  if (!parsed.ok || parsed.value.includes(".")) {
    return NaN;
  }
  if (parsed.value === "") {
    return null;
  }
  const km = Number(parsed.value);
  return Number.isSafeInteger(km) ? km : NaN;
}

export function closingChecklist(
  view: DeliveryOut,
  kmOut: number | null,
  receiver: Receiver | null,
): ChecklistRow[] {
  const kmDone = kmOut !== null && kmOut >= view.km_in && kmOut <= KM_MAX;
  return [
    {
      item: "ready",
      title: "Durum Teslime hazır",
      done: view.status === "ready",
      meta: `Şu anki durum: ${STATUS_LABELS[view.status]}`,
    },
    {
      item: "no_proposed",
      title: "Tüm kalemler kararlı",
      done: view.proposed_count === 0,
      meta:
        view.proposed_count === 0
          ? `${view.approved.length} onaylandı · ${view.deferred.length} ertelendi`
          : `${view.proposed_count} önerilen kalem karar bekliyor`,
    },
    {
      item: "km_out",
      title: "Çıkış km girildi",
      done: kmDone,
      meta:
        kmDone && kmOut !== null
          ? formatKm(kmOut)
          : `Giriş km'sinden (${formatKm(view.km_in)}) küçük olamaz`,
    },
    {
      item: "receiver",
      title: "Teslim alanın adı, beyanı ve imzası",
      done: receiver !== null,
      meta: receiver === null ? "Eksik" : `${receiver.name} · imzaladı`,
    },
  ];
}
