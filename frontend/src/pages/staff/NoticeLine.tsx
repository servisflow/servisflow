import styles from "./SettingsPage.module.css";

export type Notice = { kind: "success" | "error"; text: string };

/** Bölümün sonuç mesajı: başarı durum bildirimi, hata uyarıdır. */
export function NoticeLine({ notice }: { notice: Notice | undefined }) {
  if (notice === undefined) {
    return null;
  }
  return notice.kind === "success" ? (
    <p role="status" className={styles.success}>
      {notice.text}
    </p>
  ) : (
    <p role="alert" className={styles.alert}>
      {notice.text}
    </p>
  );
}
