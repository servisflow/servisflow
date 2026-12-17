import { useId, type ReactNode } from "react";
import styles from "./Card.module.css";

/** Başlık yoksa alt başlık, başlık düzeyi ve başlık eylemi de yoktur. */
type CardHeaderProps =
  | {
      title: string;
      subtitle?: string;
      headingLevel?: 2 | 3;
      action?: ReactNode;
    }
  | {
      title?: never;
      subtitle?: never;
      headingLevel?: never;
      action?: never;
    };

type CardProps = CardHeaderProps & {
  footer?: ReactNode;
  variant?: "outlined" | "subtle";
  padding?: "md" | "lg";
  children?: ReactNode;
};

/**
 * Kart: ekrandaki bir bölümü (Bulgular, Özet, Tahsilat) çerçeveler. Başlık, isteğe
 * bağlı başlık eylemi, serbest içerik (children) ve alt eylem alanı vardır. Başlık
 * verilirse kart, adı bu başlık olan bir bölümdür (section + aria-labelledby) ve
 * başlık sayfanın başlık sırasına girer (headingLevel); başlıksız kart düz bir kaptır.
 */
export function Card({
  footer,
  variant = "outlined",
  padding = "md",
  children,
  ...header
}: CardProps) {
  const headingId = useId();
  const body = (
    <>
      {children !== undefined && (
        <div className={styles.content}>{children}</div>
      )}
      {footer !== undefined && <div className={styles.footer}>{footer}</div>}
    </>
  );
  if (header.title === undefined) {
    return (
      <div
        className={styles.card}
        data-variant={variant}
        data-padding={padding}
      >
        {body}
      </div>
    );
  }
  const Heading = header.headingLevel === 3 ? "h3" : "h2";
  return (
    <section
      className={styles.card}
      data-variant={variant}
      data-padding={padding}
      aria-labelledby={headingId}
    >
      <div className={styles.header}>
        <div className={styles.titles}>
          <Heading id={headingId} className={styles.title}>
            {header.title}
          </Heading>
          {header.subtitle && (
            <p className={styles.subtitle}>{header.subtitle}</p>
          )}
        </div>
        {header.action}
      </div>
      {body}
    </section>
  );
}
