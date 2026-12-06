import { findingLabel, type FindingColor } from "../../labels";
import styles from "./FindingBadge.module.css";

/** Bulgunun rengi; renk tek başına kullanılmaz, adı ve anlamı yazar (BR-13, NFR-10). */
export function FindingBadge({ color }: { color: FindingColor }) {
  return (
    <span className={styles.badge} data-color={color}>
      <span className={styles.dot} aria-hidden />
      {findingLabel(color)}
    </span>
  );
}
