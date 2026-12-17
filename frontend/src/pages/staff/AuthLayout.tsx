import { Wrench } from "lucide-react";
import { useId, type ReactNode } from "react";
import styles from "./AuthLayout.module.css";

type AuthLayoutProps = {
  /** Kartın başlığı; sayfanın tek h1'i. */
  title: string;
  subtitle?: string;
  busy?: boolean;
  children: ReactNode;
};

/**
 * Oturum açmadan görünen personel ekranlarının düzeni (Figma S18, S18b, S18c):
 * ortada logo ve 440 px kart. Kenar çubuğu ve üst çubuk yoktur.
 */
export function AuthLayout({
  title,
  subtitle,
  busy,
  children,
}: AuthLayoutProps) {
  const titleId = useId();
  return (
    <main className={styles.page}>
      <p className={styles.logo}>
        <span className={styles.mark} aria-hidden>
          <Wrench className={styles.markIcon} />
        </span>
        ServisFlow
      </p>
      <section
        className={styles.card}
        aria-labelledby={titleId}
        aria-busy={busy}
      >
        <h1 id={titleId} className={styles.title}>
          {title}
        </h1>
        {subtitle && <p className={styles.subtitle}>{subtitle}</p>}
        {children}
      </section>
    </main>
  );
}
