import { CircleExclamationPoint, type LucideIcon } from "lucide-react";
import { useId, type InputHTMLAttributes } from "react";
import styles from "./TextField.module.css";

type TextFieldProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "size" | "className" | "style"
> & {
  label: string;
  helper?: string;
  errorText?: string;
  size?: "md" | "lg";
  leadingIcon?: LucideIcon;
  trailingIcon?: LucideIcon;
};

/**
 * Tek satırlık metin girişi. Etiket her zaman görünür; hata ikon ve metinle verilir
 * ve aria-describedby ile alana bağlanır. Masaüstünde md, mobilde lg.
 */
export function TextField({
  label,
  helper,
  errorText,
  size = "md",
  leadingIcon: LeadingIcon,
  trailingIcon: TrailingIcon,
  id,
  ...rest
}: TextFieldProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const messageId = `${inputId}-message`;
  return (
    <div className={styles.field} data-size={size}>
      <label className={styles.label} htmlFor={inputId}>
        {label}
      </label>
      <div className={styles.control}>
        {LeadingIcon && <LeadingIcon className={styles.icon} aria-hidden />}
        <input
          {...rest}
          id={inputId}
          className={styles.input}
          aria-invalid={errorText ? true : undefined}
          aria-describedby={errorText || helper ? messageId : undefined}
        />
        {TrailingIcon && <TrailingIcon className={styles.icon} aria-hidden />}
      </div>
      <FieldMessage id={messageId} errorText={errorText} helper={helper} />
    </div>
  );
}

function FieldMessage({
  id,
  errorText,
  helper,
}: {
  id: string;
  errorText: string | undefined;
  helper: string | undefined;
}) {
  if (errorText) {
    return (
      <p id={id} className={styles.error}>
        <CircleExclamationPoint className={styles.errorIcon} aria-hidden />
        {errorText}
      </p>
    );
  }
  if (helper) {
    return (
      <p id={id} className={styles.helper}>
        {helper}
      </p>
    );
  }
  return null;
}
