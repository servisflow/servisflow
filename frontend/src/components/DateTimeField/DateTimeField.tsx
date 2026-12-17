import { Calendar, Clock } from "lucide-react";
import type { InputHTMLAttributes, MouseEvent } from "react";
import { TextField } from "../TextField/TextField";
import styles from "./DateTimeField.module.css";

type DateTimeFieldProps = Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "type" | "size" | "className" | "style"
> & {
  label: string;
  kind: "date" | "time";
  size?: "md" | "lg";
  helper?: string;
  errorText?: string;
};

/**
 * Tarih ya da saat alanı: tarayıcının kendi date/time girişi üzerine kurulu bir
 * TextField. Mobilde cihazın kendi seçicisi açılır; masaüstünde değer elle yazılır.
 * Etiket, yardım ve hata düzeni TextField'dan gelir (etiket alanın adıdır, hata
 * aria-invalid ve aria-describedby ile bağlanır). Sondaki takvim ya da saat ikonu
 * tarayıcının kendi seçici ikonunun yerini alır: tıklanınca seçiciyi açar. Klavyede
 * seçici tarayıcının kısayoluyla açılır (Chromium: Alt+Aşağı ya da F4).
 */
export function DateTimeField({ kind, ...rest }: DateTimeFieldProps) {
  return (
    // Fare için kısayol: tıklama ikondaysa seçiciyi açar. Klavye karşılığı
    // tarayıcının kendi kısayoludur; bu yüzden div etkileşimli bir öğe değildir.
    <div className={styles.dateTime} onClick={openPickerFromIcon}>
      <TextField
        {...rest}
        type={kind}
        trailingIcon={kind === "date" ? Calendar : Clock}
      />
    </div>
  );
}

/** TextField'da sondaki ikon, girişin hemen ardından gelen svg'dir. */
function openPickerFromIcon(event: MouseEvent<HTMLDivElement>) {
  const input = (event.target as Element).closest(
    "svg",
  )?.previousElementSibling;
  if (input instanceof HTMLInputElement && !input.disabled && !input.readOnly) {
    input.focus();
    input.showPicker();
  }
}
