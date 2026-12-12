/** Atölye panosu süzgeçleri (FR-24): plaka, usta ve söz verilen gün. */
import { addDays, dayOf, mondayOf } from "./appointmentDates";

export type DateFilter = "all" | "today" | "week";

export type FilterableCard = {
  plate: string;
  technician_name: string | null;
  promised_at: string | null;
  late: boolean;
};

export type BoardFilters = {
  plate: string;
  technician: string; // "" hepsi, "-" atanmamış
  date: DateFilter;
};

const plateKey = (text: string) =>
  text.toLocaleUpperCase("tr-TR").replace(/[^0-9A-ZÇĞİÖŞÜ]/g, "");

/**
 * Bugün: söz verilen zaman bugün ya da geçmiş (gecikmiş). Bu hafta: haftanın
 * pazarına kadar. Söz verilen zamanı olmayan kart gün süzgecinde görünmez.
 */
function inDate(card: FilterableCard, date: DateFilter, now: Date) {
  if (date === "all") return true;
  if (!card.promised_at) return false;
  const day = dayOf(card.promised_at);
  const today = dayOf(now);
  const last = date === "today" ? today : addDays(mondayOf(today), 6);
  return day <= last;
}

export function matches(
  card: FilterableCard,
  filters: BoardFilters,
  now: Date,
) {
  const plate = plateKey(filters.plate);
  if (plate && !plateKey(card.plate).includes(plate)) return false;
  if (filters.technician === "-" && card.technician_name !== null) return false;
  if (
    filters.technician &&
    filters.technician !== "-" &&
    card.technician_name !== filters.technician
  ) {
    return false;
  }
  return inDate(card, filters.date, now);
}
