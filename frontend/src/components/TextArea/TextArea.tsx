import { CircleExclamationPoint } from "lucide-react";
import { useId, type TextareaHTMLAttributes } from "react";
import styles from "./TextArea.module.css";

type TextAreaProps = Omit<
  TextareaHTMLAttributes<HTMLTextAreaElement>,
  "className" | "style"
> & {
  label: string;
  helper?: string;
  errorText?: string;
};

/**
 * Çok satırlı metin girişi; TextField ile aynı etiket, yardım ve hata düzeni.
 * Hata ikon ve metinle verilir ve aria-describedby ile alana bağlanır.
 */
export function TextArea({
  label,
  helper,
  errorText,
  id,
  rows = 4,
  ...rest
}: TextAreaProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const messageId = `${inputId}-message`;
  const message = errorText ?? helper;
  return (
    <div className={styles.field}>
      <label className={styles.label} htmlFor={inputId}>
        {label}
      </label>
      <textarea
        {...rest}
        id={inputId}
        rows={rows}
        className={styles.input}
        aria-invalid={errorText ? true : undefined}
        aria-describedby={message ? messageId : undefined}
      />
      {message && (
        <p id={messageId} className={errorText ? styles.error : styles.helper}>
          {errorText && (
            <CircleExclamationPoint className={styles.errorIcon} aria-hidden />
          )}
          {message}
        </p>
      )}
    </div>
  );
}
