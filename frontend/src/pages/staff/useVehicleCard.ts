import { useEffect, useState } from "react";
import { errorMessage } from "../../api/client";
import { fetchVehicleCard, type VehicleCard } from "../../api/vehicles";

export type LoadedCard =
  | { kind: "loading"; id: string }
  | { kind: "loaded"; id: string; card: VehicleCard }
  | { kind: "failed"; id: string; message: string };

const DATE = new Intl.DateTimeFormat("tr-TR", {
  timeZone: "Europe/Istanbul",
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
});
const NUMBER = new Intl.NumberFormat("tr-TR");

/** Tarih İstanbul saatiyle gösterilir (BR-15). */
export const formatDate = (iso: string) => DATE.format(new Date(iso));
export const formatKm = (km: number) => `${NUMBER.format(km)} km`;

/** Araç kartını yükler; başka bir araca geçilince eski kart gösterilmez. */
export function useVehicleCard(id: string): LoadedCard {
  return useVehicleCardState(id).loaded;
}

/** Kart ve yeniden yükleme (plaka, sahip ya da teklif değişince). */
export function useVehicleCardState(id: string) {
  const [loaded, setLoaded] = useState<LoadedCard>({ kind: "loading", id });
  const [version, setVersion] = useState(0);
  useEffect(() => {
    let active = true;
    fetchVehicleCard(id).then(
      (card) => active && setLoaded({ kind: "loaded", id, card }),
      (error: unknown) =>
        active &&
        setLoaded({ kind: "failed", id, message: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [id, version]);
  const current: LoadedCard =
    loaded.id === id ? loaded : { kind: "loading", id };
  return { loaded: current, reload: () => setVersion((n) => n + 1) };
}
