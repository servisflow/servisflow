import { Check, Minus } from "lucide-react";
import { useId, type InputHTMLAttributes } from "react";
import styles from "./Checkbox.module.css";

type CheckboxProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "type" | "className" | "style"
> & {
  label: string;
  /** Kısmi seçim (ör. "tümünü seç" kutusu); ekran okuyucu "karışık" okur. */
  indeterminate?: boolean;
};

/**
 * Onay kutusu: birden fazla bağımsız seçim ya da tek bir onay (izin). Yerel
 * checkbox üzerine kuruludur; kutu onun üstüne çizilir, rol, Boşluk tuşu ve
 * odak tarayıcıdan gelir. Etiket tıklanabilir ve kutunun erişilebilir adıdır;
 * satır en az 44 px dokunma hedefidir. `indeterminate` DOM özelliğini kurar,
 * tarayıcı bunu aria-checked="mixed" olarak bildirir.
 */
export function Checkbox({
  label,
  indeterminate = false,
  id,
  ...rest
}: CheckboxProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  return (
    <div className={styles.field}>
      <span className={styles.box}>
        <input
          {...rest}
          ref={(input) => {
            if (input) {
              input.indeterminate = indeterminate;
            }
          }}
          id={inputId}
          type="checkbox"
          className={styles.input}
        />
        <Check className={styles.check} aria-hidden />
        <Minus className={styles.minus} aria-hidden />
      </span>
      <label htmlFor={inputId} className={styles.label}>
        {label}
      </label>
    </div>
  );
}
