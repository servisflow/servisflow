import type { ReactNode } from "react";
import styles from "./KeyValueRow.module.css";

type KeyValueRowProps = {
  label: string;
  value: ReactNode;
  layout?: "horizontal" | "stacked";
  emphasis?: "default" | "strong";
  divider?: boolean;
};

/**
 * Anahtar-değer listesi (dl). İçine yalnız KeyValueRow konur; ekran okuyucu her
 * satırı terim ve tanım çifti olarak okur.
 */
export function KeyValueList({ children }: { children: ReactNode }) {
  return <dl className={styles.list}>{children}</dl>;
}

/**
 * Anahtar-değer satırı: araç kartı bilgileri, iş emri başlığı, teslim ve fatura
 * özeti. Etiket dt, değer dd olur; satır dl içinde geçerli bir div gruplamasıdır.
 * Toplam satırı emphasis="strong" alır. Boş değer "—" olarak yazılır; tanımı boş
 * bir terim kalmaz.
 */
export function KeyValueRow({
  label,
  value,
  layout = "horizontal",
  emphasis = "default",
  divider = true,
}: KeyValueRowProps) {
  const isEmpty =
    value === null ||
    value === undefined ||
    value === "" ||
    typeof value === "boolean";
  return (
    <div
      className={styles.row}
      data-layout={layout}
      data-emphasis={emphasis}
      data-divider={divider || undefined}
    >
      <dt className={styles.label}>{label}</dt>
      <dd className={styles.value}>{isEmpty ? "—" : value}</dd>
    </div>
  );
}
