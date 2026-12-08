import { Check } from "lucide-react";
import styles from "./Stepper.module.css";

type StepperProps = {
  /** Adım listesinin erişilebilir adı, ör. "Kabul adımları". */
  label: string;
  /** En az bir adım. */
  steps: readonly [string, ...string[]];
  /** Şu anki adımın sırası, 0'dan başlar. Aralık dışı değer en yakın adıma çekilir. */
  current: number;
  layout?: "full" | "compact";
};

type StepState = "done" | "current" | "upcoming";

/**
 * Adımlar: iş emrinin durum akışı ve kabul formunun adımları. full düzende sıralı
 * bir listedir (ol); şu anki adım aria-current="step" taşır, tamamlanan adımlar
 * görünmeyen "tamamlandı" metnini taşır, renk tek başına anlam taşımaz. Mobilde
 * compact: "Adım 3 / 6" metni ve süs amaçlı bir ilerleme çubuğu (aria-hidden);
 * anlamı metin verir. Aralık dışı `current` hata atmaz, ilk ya da son adıma çekilir.
 */
export function Stepper({
  label,
  steps,
  current,
  layout = "full",
}: StepperProps) {
  const index = Math.min(Math.max(Math.trunc(current), 0), steps.length - 1);
  if (layout === "compact") {
    return (
      <div className={styles.compact} role="group" aria-label={label}>
        <p className={styles.compactText}>
          <span className={styles.counter}>
            Adım {index + 1} / {steps.length}
          </span>{" "}
          <span className={styles.currentName}>{steps[index]}</span>
        </p>
        <div className={styles.bar} aria-hidden>
          {steps.map((_, position) => (
            <span
              key={position}
              className={styles.segment}
              data-done={position < index || undefined}
            />
          ))}
        </div>
      </div>
    );
  }
  return (
    <ol className={styles.full} aria-label={label}>
      {steps.map((step, position) => (
        <Step
          key={position}
          name={step}
          number={position + 1}
          state={stateOf(position, index)}
        />
      ))}
    </ol>
  );
}

function stateOf(position: number, current: number): StepState {
  if (position < current) {
    return "done";
  }
  return position === current ? "current" : "upcoming";
}

function Step({
  name,
  number,
  state,
}: {
  name: string;
  number: number;
  state: StepState;
}) {
  return (
    <li
      className={styles.step}
      data-state={state}
      aria-current={state === "current" ? "step" : undefined}
    >
      <span className={styles.item}>
        <span className={styles.marker} aria-hidden>
          {state === "done" ? <Check className={styles.check} /> : number}
        </span>
        <span className={styles.name}>
          {name}
          {state === "done" && (
            <span className={styles.visuallyHidden}> tamamlandı</span>
          )}
        </span>
      </span>
    </li>
  );
}
