import { Eye, EyeOff } from "lucide-react";
import { useState, type ComponentProps } from "react";
import styles from "./PasswordField.module.css";
import { TextField } from "./TextField";

type PasswordFieldProps = Omit<
  ComponentProps<typeof TextField>,
  "type" | "trailingIcon" | "trailingAction"
>;

/**
 * Parola alanı (Figma TextField, trailingIcon: eye): TextField ve sonunda
 * "Parolayı göster" düğmesi. Düğme aç-kapa düğmesidir (aria-pressed); adı
 * değişmez, durumu ekran okuyucu "basılı" diye okur. Formu göndermez.
 */
export function PasswordField(props: PasswordFieldProps) {
  const [visible, setVisible] = useState(false);
  const Icon = visible ? EyeOff : Eye;
  return (
    <TextField
      {...props}
      type={visible ? "text" : "password"}
      trailingAction={
        <button
          type="button"
          className={styles.toggle}
          aria-label="Parolayı göster"
          aria-pressed={visible}
          disabled={props.disabled}
          onClick={() => setVisible(!visible)}
        >
          <Icon className={styles.icon} aria-hidden />
        </button>
      }
    />
  );
}
