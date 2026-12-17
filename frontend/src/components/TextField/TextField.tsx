import type { LucideIcon } from "lucide-react";
import { useId, type InputHTMLAttributes, type ReactNode } from "react";
import { FieldMessage } from "./FieldMessage";
import styles from "./TextField.module.css";
import { useFieldError } from "./useFieldError";

type TextFieldProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "size" | "className" | "style"
> & {
  label: string;
  helper?: string;
  errorText?: string;
  /**
   * Formun o anki değerden hesapladığı hata (ör. yazım). Alan değişince
   * gizlenmez; değer düzelince form onu kaldırır. Gönderimden gelen hata
   * `errorText`'tedir ve alan değişince gizlenir.
   */
  liveErrorText?: string;
  size?: "md" | "lg";
  leadingIcon?: LucideIcon;
  trailingIcon?: LucideIcon;
  /** Alanın sonunda etkileşimli bir düğme (ör. parolayı göster); trailingIcon yerine. */
  trailingAction?: ReactNode;
};

/**
 * Tek satırlık metin girişi. Etiket her zaman görünür ve alanın erişilebilir
 * adıdır. Hata ikon ve metinle verilir, yardım metninin yerini alır ve
 * aria-describedby ile alana bağlanır; alan aria-invalid taşır. Alan değişince
 * hata kalkar (`useFieldError`). Salt okunur alan odaklanabilir, değeri
 * seçilebilir ama değiştirilemez. Masaüstünde md, mobilde lg.
 */
export function TextField({
  label,
  helper,
  errorText,
  liveErrorText,
  size = "md",
  leadingIcon: LeadingIcon,
  trailingIcon: TrailingIcon,
  trailingAction,
  id,
  disabled,
  onChange,
  ...rest
}: TextFieldProps) {
  const {
    ref,
    error: submitError,
    dismiss,
  } = useFieldError<HTMLInputElement>(errorText);
  const error = liveErrorText ?? submitError;
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const messageId = `${inputId}-message`;
  return (
    <div className={styles.field} data-size={size}>
      <label className={styles.label} htmlFor={inputId}>
        {label}
      </label>
      <div className={styles.control}>
        {LeadingIcon && (
          <LeadingIcon className={styles.leadingIcon} aria-hidden />
        )}
        <input
          {...rest}
          ref={ref}
          id={inputId}
          disabled={disabled}
          className={styles.input}
          aria-invalid={error ? true : undefined}
          aria-describedby={error || helper ? messageId : undefined}
          onChange={(event) => {
            dismiss();
            onChange?.(event);
          }}
        />
        {trailingAction ??
          (TrailingIcon && (
            <TrailingIcon className={styles.icon} aria-hidden />
          ))}
      </div>
      <FieldMessage
        id={messageId}
        errorText={error}
        helper={helper}
        disabled={disabled}
      />
    </div>
  );
}
