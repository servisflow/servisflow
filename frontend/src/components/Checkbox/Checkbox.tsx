import { useId, type InputHTMLAttributes } from "react";
import styles from "./Checkbox.module.css";

type CheckboxProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "type" | "className" | "style"
> & { label: string };

/** Tek seçenekli onay kutusu; etiket tıklanabilir ve kutunun erişilebilir adıdır. */
export function Checkbox({ label, id, ...rest }: CheckboxProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  return (
    <div className={styles.field}>
      <input {...rest} id={inputId} type="checkbox" className={styles.box} />
      <label htmlFor={inputId} className={styles.label}>
        {label}
      </label>
    </div>
  );
}
