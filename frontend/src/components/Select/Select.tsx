import { ChevronDown } from "lucide-react";
import { useId, type SelectHTMLAttributes } from "react";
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
};

/**
 * Seçim kutusu. Yerel select öğesi üzerine kuruludur; klavye ve ekran okuyucu
 * desteği tarayıcıdan gelir (ADR-015). Görünüm TextField ile aynıdır.
 */
export function Select({
  label,
  options,
  hideLabel = false,
  id,
  ...rest
}: SelectProps) {
  const generatedId = useId();
  const selectId = id ?? generatedId;
  return (
    <div className={styles.field}>
      <label
        className={hideLabel ? styles.hiddenLabel : styles.label}
        htmlFor={selectId}
      >
        {label}
      </label>
      <div className={styles.control}>
        <select {...rest} id={selectId} className={styles.select}>
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        <ChevronDown className={styles.icon} aria-hidden />
      </div>
    </div>
  );
}
