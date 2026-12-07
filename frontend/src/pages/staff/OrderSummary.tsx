import type { ReactNode } from "react";
import type { WorkOrderOut } from "../../api/workorders";
import styles from "./OrderSummary.module.css";
import pageStyles from "./StaffPage.module.css";
import { formatKurus } from "./workOrderFormat";

/**
 * Özet kartı (S5): iş emrinin tutarları. İş emri toplamı yalnız onaylı
 * kalemlerdir; önerilen ve ertelenen ayrıdır (BR-09). "Hepsi onaylanırsa"
 * onaylı ile önerilen toplamın toplamıdır. Tutarları sunucu hesaplar (BR-03);
 * ekran yalnız gösterir. `children` tutarların altındaki eylemlerdir (S5b:
 * "Onay iste").
 */
export function OrderSummary({
  detail,
  children,
}: {
  detail: WorkOrderOut;
  children?: ReactNode;
}) {
  const { approved, proposed, deferred, unpriced } = detail.totals;
  return (
    <section className={pageStyles.panel} aria-labelledby="summary-title">
      <h2 id="summary-title" className={pageStyles.sectionTitle}>
        Özet
      </h2>
      <dl className={styles.totals} aria-label="Tutarlar">
        <Row term="Onaylı · matrah" value={formatKurus(approved.net_kurus)} />
        <Row term="Onaylı · KDV" value={formatKurus(approved.vat_kurus)} />
        <Row
          strong
          term="İş emri toplamı"
          value={formatKurus(approved.total_kurus)}
        />
        {proposed.total_kurus > 0 && (
          <>
            <Row
              term="Önerilen (onay bekliyor, toplama girmez)"
              value={formatKurus(proposed.total_kurus)}
            />
            <Row
              strong
              term="Hepsi onaylanırsa"
              value={formatKurus(approved.total_kurus + proposed.total_kurus)}
            />
          </>
        )}
        {unpriced > 0 && (
          <Row term="Fiyatı girilmemiş öneri" value={`${unpriced} kalem`} />
        )}
        {deferred.total_kurus > 0 && (
          <Row
            term="Ertelenen (toplama girmez)"
            value={formatKurus(deferred.total_kurus)}
          />
        )}
      </dl>
      {children}
    </section>
  );
}

function Row({
  term,
  value,
  strong = false,
}: {
  term: string;
  value: string;
  strong?: boolean;
}) {
  return (
    <div className={styles.row} data-strong={strong || undefined}>
      <dt>{term}</dt>
      <dd>{value}</dd>
    </div>
  );
}
