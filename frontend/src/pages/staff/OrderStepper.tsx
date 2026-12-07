import { useEffect, useState } from "react";
import type { WorkOrderOut } from "../../api/workorders";
import { Stepper } from "../../components/Stepper/Stepper";
import { STATUS_LABELS, type Status } from "../../labels";
import styles from "./WorkOrderPage.module.css";

/** Durum akışının altı adımı (durum diyagramı); Parça bekliyor ve İptal akış dışıdır. */
const FLOW = [
  "open",
  "diagnosis",
  "awaiting_approval",
  "in_progress",
  "ready",
  "delivered",
] as const satisfies readonly Status[];
const STEPS = FLOW.map((status) => STATUS_LABELS[status]) as unknown as [
  string,
  ...string[],
];

/** Parça bekleyen iş İşlemde adımında bekler. */
const STEP_OF: Partial<Record<Status, (typeof FLOW)[number]>> = {
  awaiting_parts: "in_progress",
};

function stepOf(status: Status) {
  const step = STEP_OF[status] ?? status;
  return FLOW.findIndex((name) => name === step);
}

/**
 * İptal edilen iş emri, iptalden önceki son durumunda durmuştur. Geçmiş
 * zaman sırasıyladır; iptalden önceki son kayıt o durumdur.
 */
function stoppedAt(history: WorkOrderOut["history"]) {
  const before = history.filter((entry) => entry.to_status !== "cancelled");
  const last = before.at(-1);
  return last ? stepOf(last.to_status) : 0;
}

function useNarrow() {
  const query = "(width < 600px)";
  const supported = typeof window.matchMedia === "function";
  const [narrow, setNarrow] = useState(
    () => supported && window.matchMedia(query).matches,
  );
  useEffect(() => {
    if (!supported) {
      return;
    }
    const media = window.matchMedia(query);
    const update = () => setNarrow(media.matches);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [supported]);
  return narrow;
}

/**
 * İş emrinin durum adımları (S5). Geçerli adım iş emrinin durumundan gelir.
 * Parça bekliyor'da İşlemde geçerlidir ve durum metinle yazılır; İptal'de
 * adımlar iptalden önceki adımda durur ve "İptal" metinle yazılır (renk tek
 * bilgi kaynağı değildir, NFR-10).
 */
export function OrderStepper({ detail }: { detail: WorkOrderOut }) {
  const narrow = useNarrow();
  const cancelled = detail.status === "cancelled";
  const index = cancelled ? stoppedAt(detail.history) : stepOf(detail.status);
  const note = noteFor(detail.status, STEPS[index] ?? "");
  return (
    <section className={styles.stepper} aria-label="İş emri adımları">
      <Stepper
        label="İş emri durumu"
        steps={STEPS}
        current={index}
        layout={narrow ? "compact" : "full"}
      />
      {note && (
        <p className={styles.stepNote} data-tone={cancelled ? "danger" : ""}>
          {note}
        </p>
      )}
    </section>
  );
}

function noteFor(status: Status, step: string) {
  if (status === "awaiting_parts") {
    return `Parça bekliyor · iş ${step} adımında bekliyor`;
  }
  if (status === "cancelled") {
    return `İptal edildi · ${step} adımında durdu`;
  }
  return undefined;
}
