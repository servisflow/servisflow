import { Check, Clock, type LucideIcon } from "lucide-react";
import type { ApprovalStatus, Decision, FindingColor } from "../../labels";
import { ApprovalBadge } from "../ApprovalBadge/ApprovalBadge";
import { FindingIndicator } from "../FindingIndicator/FindingIndicator";
import styles from "./ApprovalItem.module.css";

/**
 * Karttaki bir ek iş kalemi. Karar bekleyen kalemde (`open`) müşterinin o anki
 * seçimi, kararı verilmiş kalemde kayıtlı durumu vardır.
 */
export type ApprovalItemLine = {
  id: number;
  description: string;
  /** Biçimlenmiş KDV dahil tutar: "2.580,00 ₺". */
  price: string;
} & (
  | { open: true; decision: Decision | undefined }
  | { open: false; status: ApprovalStatus }
);

export type ApprovalPhoto = { src: string; alt: string; caption: string };

type ApprovalItemProps = {
  /** Kartın erişilebilir adı; bulgu rengi yoksa kartın başlığı olarak da yazar. */
  label: string;
  level?: FindingColor;
  /** Başlık satırının sağındaki tutar (kalemlerin toplamı). */
  price?: string;
  note?: string | null;
  photos?: readonly ApprovalPhoto[];
  lines: readonly ApprovalItemLine[];
  onDecide?: (lineId: number, decision: Decision) => void;
};

/** Kartın görünümü: kalemlerin hepsi onaylıysa yeşil kenar, hepsi ertelendiyse soluk zemin. */
function cardState(lines: readonly ApprovalItemLine[]) {
  const outcomes = lines.map((line) =>
    line.open ? line.decision : line.status,
  );
  if (outcomes.length === 0) {
    return undefined;
  }
  if (outcomes.every((outcome) => outcome === "approved")) {
    return "approved";
  }
  return outcomes.every((outcome) => outcome === "deferred")
    ? "deferred"
    : undefined;
}

/**
 * Müşteri sayfasındaki öneri kartı (Figma Pattern/ApprovalItem; S9): bulgunun
 * rengi ve anlamı, notu, fotoğrafları ve her kalem için "Onayla" ile
 * "Şimdilik değil" düğmeleri (FR-12). Tek kalemli kartta kalemin adı başlıktır;
 * çok kalemli kartta her kalem kendi tutarı ve düğmeleriyle satırdır. Kalemsiz
 * bulgu düğmesiz görünür. Düğmeler `aria-pressed` taşır; seçim renk dışında
 * ikon ve sözle de okunur (NFR-10).
 */
export function ApprovalItem({
  label,
  level,
  price,
  note,
  photos = [],
  lines,
  onDecide,
}: ApprovalItemProps) {
  const single = lines.length === 1 ? lines[0] : undefined;
  return (
    <section
      className={styles.item}
      data-state={cardState(lines)}
      aria-label={label}
    >
      <ItemHeader label={label} level={level} price={price} />
      {single && <h2 className={styles.title}>{single.description}</h2>}
      {note && <p className={styles.note}>{note}</p>}
      {photos.length > 0 && <Photos photos={photos} />}
      {single ? (
        <LineDecision line={single} onDecide={onDecide} />
      ) : (
        lines.map((line) => (
          <div key={line.id} className={styles.line}>
            <p className={styles.lineText}>
              <span>{line.description}</span>
              <span className={styles.linePrice}>{line.price}</span>
            </p>
            <LineDecision line={line} onDecide={onDecide} />
          </div>
        ))
      )}
    </section>
  );
}

function ItemHeader({
  label,
  level,
  price,
}: Pick<ApprovalItemProps, "label" | "level" | "price">) {
  return (
    <div className={styles.header}>
      {level ? (
        <FindingIndicator level={level} appearance="plain" />
      ) : (
        <span className={styles.heading}>{label}</span>
      )}
      {price && <span className={styles.price}>{price}</span>}
    </div>
  );
}

function Photos({ photos }: { photos: readonly ApprovalPhoto[] }) {
  return (
    <ul className={styles.photos}>
      {photos.map((photo) => (
        <li key={photo.src} className={styles.photo}>
          <img src={photo.src} alt={photo.alt} className={styles.image} />
          <span className={styles.caption}>{photo.caption}</span>
        </li>
      ))}
    </ul>
  );
}

/** Karar bekleyen kalemde iki düğme, kararı verilmiş kalemde durum rozeti. */
function LineDecision({
  line,
  onDecide,
}: {
  line: ApprovalItemLine;
  onDecide: ApprovalItemProps["onDecide"];
}) {
  if (!line.open) {
    return <ApprovalBadge status={line.status} />;
  }
  const choose = (decision: Decision) => onDecide?.(line.id, decision);
  return (
    <div
      role="group"
      aria-label={`${line.description} için karar`}
      className={styles.decisions}
    >
      <DecisionButton
        kind="approved"
        icon={Check}
        label="Onayla"
        subject={line.description}
        pressed={line.decision === "approved"}
        onClick={() => choose("approved")}
      />
      <DecisionButton
        kind="deferred"
        icon={Clock}
        label="Şimdilik değil"
        subject={line.description}
        pressed={line.decision === "deferred"}
        onClick={() => choose("deferred")}
      />
    </div>
  );
}

/** Figma DecisionButton: seçili onay yeşil, seçili erteleme koyu dolgu alır. */
function DecisionButton({
  kind,
  icon: Icon,
  label,
  subject,
  pressed,
  onClick,
}: {
  kind: Decision;
  icon: LucideIcon;
  label: string;
  /** Erişilebilir ad görünen etiketle başlar, kalemin adıyla biter (WCAG 2.5.3). */
  subject: string;
  pressed: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      className={styles.decision}
      data-kind={kind}
      aria-pressed={pressed}
      aria-label={`${label}: ${subject}`}
      onClick={onClick}
    >
      <Icon className={styles.icon} aria-hidden />
      {label}
    </button>
  );
}
