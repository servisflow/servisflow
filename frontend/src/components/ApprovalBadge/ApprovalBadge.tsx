import { APPROVAL_LABELS, type ApprovalStatus } from "../../labels";
import styles from "./ApprovalBadge.module.css";

/**
 * Kalemin müşteri onay durumu; StatusBadge ile aynı biçim (nokta ve ad). Renk
 * tek başına kullanılmaz, durumun adı yazar; nokta ekran okuyucudan gizlidir
 * (BR-09, NFR-10).
 */
export function ApprovalBadge({ status }: { status: ApprovalStatus }) {
  return (
    <span className={styles.badge} data-status={status}>
      <span className={styles.dot} aria-hidden />
      {APPROVAL_LABELS[status]}
    </span>
  );
}
