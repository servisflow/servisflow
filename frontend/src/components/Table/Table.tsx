import type { ReactNode } from "react";
import styles from "./Table.module.css";

type TableProps = {
  caption: string;
  /** Başlık görsel olarak gizlenir; ekran okuyucu yine okur. */
  hideCaption?: boolean;
  /** thead ve tbody; satırları çağıran yazar. */
  children: ReactNode;
};

type TableCellProps = {
  align?: "start" | "end";
  children?: ReactNode;
} & (
  | { kind: "header"; rowHeader?: never; secondaryText?: never }
  | { kind?: "body"; rowHeader?: boolean; secondaryText?: string }
);

/**
 * Tablo: masaüstünde çok sütunlu liste. Gerçek bir table ve caption üretir; dar
 * ekranda yatay kayar. Kayan kutu klavyeyle odaklanabilir (tabIndex=0) ve adı
 * tablonun başlığı olan bir bölgedir; böylece klavye kullanıcısı da kaydırabilir.
 * Mobilde tablo yerine kart ya da dikey liste kullanılır.
 */
export function Table({ caption, hideCaption = false, children }: TableProps) {
  return (
    // Kayan kutu yalnız klavyeyle kaydırmak için odaklanır (WCAG 2.1.1).
    <div
      className={styles.scroll}
      role="region"
      aria-label={caption}
      tabIndex={0}
    >
      <table className={styles.table}>
        <caption
          className={hideCaption ? styles.visuallyHidden : styles.caption}
        >
          {caption}
        </caption>
        {children}
      </table>
    </div>
  );
}

/**
 * Tablo hücresi. kind="header" sütun başlığıdır (th scope="col"); gövde hücresi
 * td'dir, rowHeader verilirse satır başlığı olur (th scope="row", gövde görünümü).
 * Sayılar align="end" ile sağa dayanır. secondaryText ikinci satırda ikincil
 * metindir (ör. müşteri adı altında telefon). Boş gövde hücresine "—" yazılır.
 */
export function TableCell({
  kind = "body",
  rowHeader = false,
  align = "start",
  secondaryText,
  children,
}: TableCellProps) {
  if (kind === "header") {
    return (
      <th scope="col" className={styles.headerCell} data-align={align}>
        {children}
      </th>
    );
  }
  const content = isEmpty(children) ? "—" : children;
  const body = secondaryText ? (
    <>
      <span className={styles.primaryText}>{content}</span>
      <span className={styles.secondaryText}>{secondaryText}</span>
    </>
  ) : (
    content
  );
  if (rowHeader) {
    return (
      <th scope="row" className={styles.bodyCell} data-align={align}>
        {body}
      </th>
    );
  }
  return (
    <td className={styles.bodyCell} data-align={align}>
      {body}
    </td>
  );
}

/** React'in hiçbir şey çizmediği içerik; sıfır boş sayılmaz. */
function isEmpty(node: ReactNode) {
  return (
    node === null ||
    node === undefined ||
    node === "" ||
    typeof node === "boolean"
  );
}
