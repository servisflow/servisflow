import { Clock } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router";
import type { BoardCardOut } from "../../api/workorders";
import { LicensePlate } from "../../components/LicensePlate/LicensePlate";
import styles from "./BoardPage.module.css";
import { formatDateTime } from "./workOrderFormat";

export type CardData = Pick<
  BoardCardOut,
  | "work_order_id"
  | "number"
  | "plate"
  | "plate_foreign"
  | "brand"
  | "model"
  | "model_year"
  | "promised_at"
  | "late"
>;

/**
 * İş kartı (S1, S7). Kartın tamamı tıklanır, ama bağlantının adı yalnız iş
 * emri numarasıdır (görünen metinle aynı ad, WCAG 2.5.3). Plaka, araç,
 * `children` ve zaman bağlantının açıklamasıdır; "gecikti" de orada okunur
 * (BR-15, NFR-10). Altbilgi satırında numara solda, `footerEnd` sağdadır.
 */
export function WorkOrderCard({
  card,
  to,
  children,
  footerEnd,
}: {
  card: CardData;
  to: string;
  children?: ReactNode;
  footerEnd?: ReactNode;
}) {
  const vehicle = [card.brand, card.model, card.model_year]
    .filter(Boolean)
    .join(" ");
  const details = `card-${card.work_order_id}-details`;
  return (
    <div className={styles.card} data-late={card.late || undefined}>
      <LicensePlate
        plate={card.plate}
        region={card.plate_foreign ? "foreign" : "tr"}
      />
      <span className={styles.vehicle}>{vehicle}</span>
      <span id={details} className={styles.details}>
        <span className={styles.visuallyHidden}>
          {`${card.plate}, ${vehicle}.`}
        </span>
        <span className={card.late ? styles.late : styles.time}>
          <Clock className={styles.icon} aria-hidden />
          {card.promised_at
            ? `Söz: ${formatDateTime(card.promised_at)}`
            : "Söz verilen zaman yok"}
          {card.late && " · gecikti"}
        </span>
        {children}
      </span>
      <span className={styles.footer}>
        <Link to={to} className={styles.cardLink} aria-describedby={details}>
          {`İş emri ${card.number}`}
        </Link>
        {footerEnd}
      </span>
    </div>
  );
}
