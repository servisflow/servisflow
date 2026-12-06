import { findingLabel, type FindingColor } from "../../labels";
import styles from "./FindingIndicator.module.css";

type FindingIndicatorProps = {
  level: FindingColor;
  /** subtle: renkli zemin ve iç boşluk; plain: yalnız nokta ve etiket. */
  appearance?: "plain" | "subtle";
};

/**
 * Teknisyen bulgusunun aciliyeti: renkli nokta ve etiket. Renk tek başına
 * kullanılmaz; rengin adı ve anlamı her zaman yanında yazar, nokta ekran
 * okuyucudan gizlidir (BR-13, NFR-10).
 */
export function FindingIndicator({
  level,
  appearance = "subtle",
}: FindingIndicatorProps) {
  return (
    <span
      className={styles.indicator}
      data-level={level}
      data-appearance={appearance}
    >
      <span className={styles.dot} aria-hidden />
      {findingLabel(level)}
    </span>
  );
}
