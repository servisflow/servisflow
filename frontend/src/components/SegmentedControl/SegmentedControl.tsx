import styles from "./SegmentedControl.module.css";

type Option<T extends string> = { value: T; label: string };

type SegmentedControlProps<T extends string> = {
  legend: string;
  name: string;
  options: readonly Option<T>[];
  value: T;
  onChange: (value: T) => void;
  size?: "md" | "lg";
  /** Kabın tam genişliği (ör. pencerede rol seçimi); varsayılan içerik kadar. */
  fullWidth?: boolean;
};

/**
 * Seçim grubu: 2–4 birbirini dışlayan seçenek ya da aynı içeriğin farklı
 * görünümü (Liste / Pano). Yerel radyo düğmeleri üzerine kuruludur: grup
 * başlığı (legend) grubun adıdır, ok tuşlarıyla gezinme ve ekran okuyucu
 * desteği tarayıcıdan gelir (ADR-015). Segmentler eşit genişliktedir; odak
 * halkası segmentte görünür. Masaüstünde md (32 px segment), mobilde lg (40 px).
 */
export function SegmentedControl<T extends string>({
  legend,
  name,
  options,
  value,
  onChange,
  size = "md",
  fullWidth = false,
}: SegmentedControlProps<T>) {
  return (
    <fieldset
      className={styles.group}
      data-size={size}
      data-full-width={fullWidth || undefined}
    >
      <legend className={styles.legend}>{legend}</legend>
      <div className={styles.options}>
        {options.map((option) => (
          <label key={option.value} className={styles.option}>
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className={styles.input}
            />
            {option.label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
