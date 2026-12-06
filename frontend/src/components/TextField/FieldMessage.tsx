import { CircleX } from "lucide-react";
import styles from "./FieldMessage.module.css";

type FieldMessageProps = {
  /** Alanın aria-describedby ile bağlandığı kimlik; yalnız ileti taşır. */
  id: string;
  errorText: string | undefined;
  helper: string | undefined;
  /** Sağdaki sayaç ("88 / 500"); açıklamaya girmez, canlı bölge değildir. */
  counter?: string;
  disabled?: boolean;
};

/**
 * Alanın altındaki ileti satırı: yardım metni ya da onun yerini alan hata
 * (ikon ve metin), sağda isteğe bağlı sayaç. TextField, TextArea ve Select
 * aynı satırı kullanır; alan bu satırdaki iletiyi `id` ile açıklama yapar.
 */
export function FieldMessage({
  id,
  errorText,
  helper,
  counter,
  disabled = false,
}: FieldMessageProps) {
  const message = errorText || helper;
  if (!message && counter === undefined) {
    return null;
  }
  return (
    <div className={styles.row} data-disabled={disabled || undefined}>
      {message && (
        <p id={id} className={errorText ? styles.error : styles.helper}>
          {errorText && <CircleX className={styles.errorIcon} aria-hidden />}
          {message}
        </p>
      )}
      {counter !== undefined && (
        <span className={styles.counter}>{counter}</span>
      )}
    </div>
  );
}
