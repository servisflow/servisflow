import { useId, useState, type TextareaHTMLAttributes } from "react";
import { FieldMessage } from "../TextField/FieldMessage";
import { useFieldError } from "../TextField/useFieldError";
import styles from "./TextArea.module.css";

type TextAreaProps = Omit<
  TextareaHTMLAttributes<HTMLTextAreaElement>,
  "className" | "style"
> & {
  label: string;
  helper?: string;
  errorText?: string;
  size?: "md" | "lg";
};

/**
 * Çok satırlı serbest not: müşteri şikâyeti, bulgu notu, iç not. TextField ile
 * aynı etiket, yardım ve hata düzeni: etiket erişilebilir addır; hata ikon ve
 * metinle verilir, aria-describedby ile alana bağlanır ve alan değişince kalkar
 * (`useFieldError`). `maxLength` verilince yardım satırının sağında "n / en
 * fazla" sayacı görünür; sayaç açıklamaya girmez ve canlı bölge değildir
 * (sınırı tarayıcı uygular). Masaüstünde md, mobilde lg.
 */
export function TextArea({
  label,
  helper,
  errorText,
  size = "md",
  id,
  rows = 4,
  disabled,
  onChange,
  ...rest
}: TextAreaProps) {
  const { ref, error, dismiss } = useFieldError<HTMLTextAreaElement>(errorText);
  const generatedId = useId();
  const inputId = id ?? generatedId;
  const messageId = `${inputId}-message`;
  const { value, defaultValue, maxLength } = rest;
  const [typed, setTyped] = useState(String(defaultValue ?? "").length);
  const length = value === undefined ? typed : String(value).length;
  return (
    <div className={styles.field} data-size={size}>
      <label className={styles.label} htmlFor={inputId}>
        {label}
      </label>
      <textarea
        {...rest}
        ref={ref}
        id={inputId}
        rows={rows}
        disabled={disabled}
        className={styles.input}
        aria-invalid={error ? true : undefined}
        aria-describedby={error || helper ? messageId : undefined}
        onChange={(event) => {
          dismiss();
          setTyped(event.target.value.length);
          onChange?.(event);
        }}
      />
      <FieldMessage
        id={messageId}
        errorText={error}
        helper={helper}
        counter={
          maxLength === undefined ? undefined : `${length} / ${maxLength}`
        }
        disabled={disabled}
      />
    </div>
  );
}
