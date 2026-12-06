import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import styles from "./EmptyState.module.css";

type EmptyStateProps = {
  icon: LucideIcon;
  title: string;
  description?: string;
  /** Sonraki adım; genellikle bir Button (default: primary, compact: secondary). */
  action?: ReactNode;
  size?: "default" | "compact";
  headingLevel?: 2 | 3;
};

/**
 * Boş durum: liste boş, arama sonuç vermedi ya da ilk kullanım. Durumu bir
 * başlıkla söyler ve sonraki adımı sunar. Başlık sayfanın başlık sırasına girer
 * (headingLevel); ikon süstür (aria-hidden), anlamı başlık ve açıklama taşır.
 */
export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  size = "default",
  headingLevel = 2,
}: EmptyStateProps) {
  const Heading = headingLevel === 3 ? "h3" : "h2";
  return (
    <div className={styles.emptyState} data-size={size}>
      <div className={styles.iconWrap}>
        <Icon className={styles.icon} aria-hidden />
      </div>
      <Heading className={styles.title}>{title}</Heading>
      {description && <p className={styles.description}>{description}</p>}
      {action}
    </div>
  );
}
