import { APPROVAL_LABELS, type ApprovalStatus } from "../../labels";
import styles from "./ApprovalBadge.module.css";

/** Kalemin onay durumu; renk tek başına kullanılmaz, durumun adı yazar (BR-09, NFR-10). */
export function ApprovalBadge({ status }: { status: ApprovalStatus }) {
  return (
    <span className={styles.badge} data-status={status}>
      {APPROVAL_LABELS[status]}
    </span>
  );
}
