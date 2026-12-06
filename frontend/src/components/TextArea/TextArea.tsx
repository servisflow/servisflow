import { CircleExclamationPoint } from "lucide-react";
import { useId, type TextareaHTMLAttributes } from "react";
import { useFieldError } from "../TextField/useFieldError";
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
 * Hata ikon ve metinle verilir ve aria-describedby ile alana bağlanır. Alan
 * değişince hata kalkar (`useFieldError`).
 */
export function TextArea({
  label,
  helper,
  errorText,
  id,
  rows = 4,
  onChange,
  ...rest
}: TextAreaProps) {
  const { ref, error, dismiss } = useFieldError<HTMLTextAreaElement>(errorText);
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const messageId = `${inputId}-message`;
  const message = error ?? helper;
  return (
    <div className={styles.field}>
      <label className={styles.label} htmlFor={inputId}>
        {label}
      </label>
      <textarea
        {...rest}
        ref={ref}
        id={inputId}
        rows={rows}
        className={styles.input}
        aria-invalid={error ? true : undefined}
        aria-describedby={message ? messageId : undefined}
        onChange={(event) => {
          dismiss();
          onChange?.(event);
        }}
      />
      {message && (
        <p id={messageId} className={error ? styles.error : styles.helper}>
          {error && (
            <CircleExclamationPoint className={styles.errorIcon} aria-hidden />
          )}
          {message}
        </p>
      )}
    </div>
  );
}
