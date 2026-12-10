import type { ReactNode } from "react";
import type { FindingOut, JobLineOut } from "../../api/jobs";

/** Bulgu altındaki kalem: personel ve teknisyen görünümünün ortak alanları. */
type FindingLine = Omit<JobLineOut, "done">;
import { photoUrl } from "../../api/intake";
import { ApprovalBadge } from "../../components/ApprovalBadge/ApprovalBadge";
import { FindingIndicator } from "../../components/FindingIndicator/FindingIndicator";
import { findingLabel, LINE_KIND_LABELS } from "../../labels";
import styles from "./Findings.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatDateTime, formatQuantity } from "./workOrderFormat";

/**
 * Bulgular (S5, A2; FR-10): renk ve anlamı, not, fotoğraflar, kaydeden ve
 * bulguya bağlı önerilen kalemler. Fiyat göstermez; danışman fiyatı kalem
 * listesinde görür. `action` bulgunun altına ekran özel öğe koyar.
 */
export function Findings({
  findings,
  lines,
  action,
}: {
  findings: FindingOut[];
  lines: FindingLine[];
  action?: (finding: FindingOut) => ReactNode;
}) {
  return (
    <section className={pageStyles.panel} aria-labelledby="findings-title">
      <h2 id="findings-title" className={pageStyles.sectionTitle}>
        Bulgular
      </h2>
      {findings.length === 0 ? (
        <p className={pageStyles.muted}>Bu iş emrinde bulgu yok.</p>
      ) : (
        <ul className={styles.findings} aria-label="Bulgu listesi">
          {findings.map((finding, index) => (
            <FindingItem
              key={finding.id}
              finding={finding}
              number={index + 1}
              lines={lines.filter((line) => line.finding_id === finding.id)}
              action={action?.(finding)}
            />
          ))}
        </ul>
      )}
    </section>
  );
}

function FindingItem({
  finding,
  number,
  lines,
  action,
}: {
  finding: FindingOut;
  number: number;
  lines: FindingLine[];
  action: ReactNode;
}) {
  const title = `Bulgu ${number}`;
  return (
    <li className={styles.finding} aria-label={title}>
      <div className={styles.header}>
        <h3 className={styles.title}>{title}</h3>
        <FindingIndicator level={finding.color} />
      </div>
      {finding.check_item_name && (
        <p className={pageStyles.muted}>
          {`Kontrol maddesi: ${finding.check_item_name}`}
        </p>
      )}
      {finding.note && <p className={styles.note}>{finding.note}</p>}
      <p className={pageStyles.muted}>
        {`${finding.staff_name} · ${formatDateTime(finding.created_at)}`}
      </p>
      {finding.photo_ids.length > 0 && (
        <ul className={styles.photos} aria-label={`${title} fotoğrafları`}>
          {finding.photo_ids.map((photoId, index) => (
            <li key={photoId}>
              <img
                src={photoUrl(photoId)}
                alt={`${title} (${findingLabel(finding.color)}) fotoğraf ${index + 1}`}
                className={styles.image}
              />
            </li>
          ))}
        </ul>
      )}
      {lines.length > 0 && (
        <ul className={styles.lines} aria-label={`${title} kalemleri`}>
          {lines.map((line) => (
            <li key={line.id} className={styles.line}>
              <span className={styles.lineText}>
                <span className={styles.description}>{line.description}</span>
                <span className={pageStyles.muted}>
                  {`${LINE_KIND_LABELS[line.kind]} · ${formatQuantity(line.quantity_x100)} ${line.unit}`}
                </span>
              </span>
              <ApprovalBadge status={line.approval_status} />
            </li>
          ))}
        </ul>
      )}
      {action}
    </li>
  );
}
