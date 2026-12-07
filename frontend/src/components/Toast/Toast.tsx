import { CircleCheck, CircleX, Info, X } from "lucide-react";
import {
  useEffect,
  useEffectEvent,
  useState,
  type FocusEvent,
  type ReactNode,
} from "react";
import styles from "./Toast.module.css";

type Tone = "neutral" | "success" | "danger";

/** Ton ikonla ve ekran okuyucu için sözle de verilir; renk tek işaret değildir. */
const TONES = {
  neutral: { icon: Info, word: undefined },
  success: { icon: CircleCheck, word: "Başarılı:" },
  danger: { icon: CircleX, word: "Hata:" },
} as const;

type ToastProps = {
  message: string;
  tone?: Tone;
  action?: { label: string; onClick: () => void };
  onClose: () => void;
  /** Kendiliğinden kapanma süresi (ms). */
  duration?: number;
};

/**
 * Bildirim alanı: Toast'ları ekranın altında (mobilde ortada, masaüstünde
 * sağda) toplar. Erişilebilirlik: "Bildirimler" adlı bir bölgedir; içindeki
 * liste `aria-live="polite"` olduğundan eklenen bildirim okunur. Alan her zaman
 * çizilmelidir, yoksa ilk bildirim duyurulmaz.
 */
export function ToastRegion({ children }: { children?: ReactNode }) {
  return (
    <div role="region" aria-label="Bildirimler" className={styles.region}>
      <ol className={styles.list} aria-live="polite">
        {children}
      </ol>
    </div>
  );
}

/**
 * Kısa geri bildirim: bir eylemin sonucu, gerekirse "Geri al". `duration` ms
 * sonra kendiliğinden kapanır; kalıcı hatalar için Banner kullanılır.
 * ToastRegion içinde kullanılır. Erişilebilirlik: süre, fare üstündeyken ya da
 * odak içindeyken durur ve çıkınca baştan başlar (WCAG 2.2.1); "Kapat" düğmesi
 * vardır; başarı ve hata tonu görünmeyen bir sözle de okunur.
 */
export function Toast({
  message,
  tone = "neutral",
  action,
  onClose,
  duration = 6000,
}: ToastProps) {
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const paused = hovered || focused;
  const expire = useEffectEvent(onClose);
  const { icon: Icon, word } = TONES[tone];

  useEffect(() => {
    if (paused) {
      return;
    }
    const timer = setTimeout(expire, duration);
    return () => clearTimeout(timer);
    // Aynı bildirim yeni mesajla çizilince süre baştan başlar.
  }, [paused, duration, message, tone]);

  function onBlur(event: FocusEvent<HTMLLIElement>) {
    if (!event.currentTarget.contains(event.relatedTarget)) {
      setFocused(false);
    }
  }

  return (
    <li
      className={styles.toast}
      data-tone={tone}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={onBlur}
    >
      <Icon className={styles.icon} aria-hidden />
      <p className={styles.message}>
        {word && <span className={styles.visuallyHidden}>{word} </span>}
        {message}
      </p>
      {action && (
        <button
          type="button"
          className={styles.action}
          onClick={() => {
            action.onClick();
            onClose();
          }}
        >
          {action.label}
        </button>
      )}
      <button
        type="button"
        className={styles.close}
        aria-label="Kapat"
        onClick={onClose}
      >
        <X className={styles.icon} aria-hidden />
      </button>
    </li>
  );
}
