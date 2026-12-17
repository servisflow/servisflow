import { ChevronDown, type LucideIcon } from "lucide-react";
import { useId, type SelectHTMLAttributes } from "react";
import { FieldMessage } from "../TextField/FieldMessage";
import { useFieldError } from "../TextField/useFieldError";
import styles from "./Select.module.css";

export type SelectOption = { value: string; label: string };

type SelectProps = Omit<
  SelectHTMLAttributes<HTMLSelectElement>,
  "size" | "className" | "style" | "children" | "multiple"
> & {
  label: string;
  options: readonly SelectOption[];
  /** Etiket ekranda görünmez, ekran okuyucu okur (ör. tablo satırındaki seçim). */
  hideLabel?: boolean;
  helper?: string;
  errorText?: string;
  size?: "md" | "lg";
  leadingIcon?: LucideIcon;
};

/**
 * Seçim kutusu: 5–15 seçenekten biri. Yerel select öğesi üzerine kuruludur;
 * klavye, açık liste ve ekran okuyucu desteği tarayıcıdan gelir (ADR-015).
 * Etiket erişilebilir addır. Yardım ve hata satırı TextField ile aynıdır: hata
 * ikon ve metinle verilir, aria-describedby ile bağlanır, kutu aria-invalid
 * taşır ve seçim değişince hata kalkar. Masaüstünde md, mobilde lg.
 */
export function Select({
  label,
  options,
  hideLabel = false,
  helper,
  errorText,
  size = "md",
  leadingIcon: LeadingIcon,
  id,
  disabled,
  onChange,
  ...rest
}: SelectProps) {
  const { ref, error, dismiss } = useFieldError<HTMLSelectElement>(errorText);
  const generatedId = useId();
  const selectId = id ?? generatedId;
  const messageId = `${selectId}-message`;
  return (
    <div className={styles.field} data-size={size}>
      <label
        className={hideLabel ? styles.hiddenLabel : styles.label}
        htmlFor={selectId}
      >
        {label}
      </label>
      <div className={styles.control} data-leading={Boolean(LeadingIcon)}>
        {LeadingIcon && (
          <LeadingIcon className={styles.leadingIcon} aria-hidden />
        )}
        <select
          {...rest}
          ref={ref}
          id={selectId}
          disabled={disabled}
          className={styles.select}
          aria-invalid={error ? true : undefined}
          aria-describedby={error || helper ? messageId : undefined}
          onChange={(event) => {
            dismiss();
            onChange?.(event);
          }}
        >
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        <ChevronDown className={styles.icon} aria-hidden />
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
