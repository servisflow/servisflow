import { STATUS_LABELS, type Status } from "../../labels";
import styles from "./StatusBadge.module.css";

/** İş emri durumu; renk tek başına kullanılmaz, yanında durumun adı yazar (BR-13, NFR-10). */
export function StatusBadge({ status }: { status: Status }) {
  return (
    <span className={styles.badge} data-status={status}>
      <span className={styles.dot} aria-hidden />
      {STATUS_LABELS[status]}
    </span>
  );
}
