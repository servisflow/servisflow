import styles from "./LicensePlate.module.css";

type LicensePlateProps = {
  plate: string;
  size?: "md" | "lg";
  region?: "tr" | "foreign";
};

/**
 * Plaka; ekranda ilk okunan bilgi. Metni API'nin verdiği gösterim biçimiyle yazar
 * (normalize etme arka ucun işidir, BR-04). Yabancı plakada ülke şeridi yoktur.
 */
export function LicensePlate({
  plate,
  size = "md",
  region = "tr",
}: LicensePlateProps) {
  return (
    <span className={styles.plate} data-size={size}>
      {region === "tr" && <span className={styles.strip}>TR</span>}
      <span className={styles.text}>{plate}</span>
    </span>
  );
}
