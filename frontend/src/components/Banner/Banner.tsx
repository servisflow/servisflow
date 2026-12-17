import {
  CircleCheck,
  CircleX,
  Info,
  TriangleAlert,
  X,
  type LucideIcon,
} from "lucide-react";
import type { ReactNode } from "react";
import { IconButton } from "../IconButton/IconButton";
import styles from "./Banner.module.css";

type BannerTone = "info" | "success" | "warning" | "danger";

type BannerProps = {
  tone: BannerTone;
  title?: string;
  /** Mesaj. */
  children: ReactNode;
  action?: { label: string; onClick: () => void };
  onClose?: () => void;
};

/** Her tonun ikonu, ekran okuyucu öneki ve canlı bölge rolü. */
const TONES: Record<
  BannerTone,
  { icon: LucideIcon; word: string; role: "alert" | "status" }
> = {
  info: { icon: Info, word: "Bilgi:", role: "status" },
  success: { icon: CircleCheck, word: "Başarılı:", role: "status" },
  warning: { icon: TriangleAlert, word: "Uyarı:", role: "alert" },
  danger: { icon: CircleX, word: "Hata:", role: "alert" },
};

/**
 * Uyarı bandı: sayfa ya da form düzeyinde kalıcı durum. Kısa onaylar için Toast
 * kullanılır. Ton yalnız renkle verilmez: her tonun ikonu ve ekran okuyucu için
 * görünmeyen bir öneki ("Uyarı:") vardır. Uyarı ve hata "alert", bilgi ve başarı
 * "status" rolündedir. İsteğe bağlı eylem bir metin düğmesi, kapatma ise "Kapat"
 * adlı bir IconButton'dır.
 */
export function Banner({
  tone,
  title,
  children,
  action,
  onClose,
}: BannerProps) {
  const { icon: Icon, word, role } = TONES[tone];
  return (
    <div className={styles.banner} data-tone={tone} role={role}>
      <Icon className={styles.icon} aria-hidden />
      <div className={styles.content}>
        <span className={styles.visuallyHidden}>{word}</span>
        {title && <p className={styles.title}>{title}</p>}
        <div className={styles.message}>{children}</div>
        {action && (
          <button
            type="button"
            className={styles.action}
            onClick={action.onClick}
          >
            {action.label}
          </button>
        )}
      </div>
      {onClose && (
        <IconButton label="Kapat" icon={X} variant="ghost" onClick={onClose} />
      )}
    </div>
  );
}
