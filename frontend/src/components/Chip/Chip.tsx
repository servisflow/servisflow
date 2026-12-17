import type { LucideIcon } from "lucide-react";
import styles from "./Chip.module.css";

type InfoChipProps = {
  kind?: "info";
  label: string;
  tone?: "neutral" | "info" | "success" | "warning" | "danger";
  icon?: LucideIcon;
  // Bilgi çipi etkileşimsizdir; birleşim türü bu alanları yine de kabul etmesin.
  selected?: never;
  onSelectedChange?: never;
  onClick?: never;
};

type FilterChipProps = {
  kind: "filter";
  label: string;
  selected: boolean;
  onSelectedChange: (selected: boolean) => void;
  icon?: LucideIcon;
};

type ActionChipProps = {
  kind: "action";
  label: string;
  onClick: () => void;
  icon?: LucideIcon;
};

type ChipProps = InfoChipProps | FilterChipProps | ActionChipProps;

/**
 * Çip: bilgi etiketi (info), seçilebilir filtre (filter) ya da ekleme eylemi (action).
 * Bilgi çipi etkileşimsiz bir metindir; ton rengi tek başına anlam taşımaz, anlamı
 * etiket verir. Filtre çipi aria-pressed taşıyan bir düğmedir: seçili olup olmadığı
 * ekran okuyucuya söylenir. Eylem çipi kesik kenarlı bir düğmedir.
 */
export function Chip(props: ChipProps) {
  const { label, icon: Icon } = props;
  const content = (
    <>
      {Icon && <Icon className={styles.icon} aria-hidden />}
      {label}
    </>
  );
  if (props.kind === "filter") {
    const { selected, onSelectedChange } = props;
    return (
      <button
        type="button"
        className={styles.chip}
        data-kind="filter"
        aria-pressed={selected}
        onClick={() => onSelectedChange(!selected)}
      >
        {content}
      </button>
    );
  }
  if (props.kind === "action") {
    return (
      <button
        type="button"
        className={styles.chip}
        data-kind="action"
        onClick={props.onClick}
      >
        {content}
      </button>
    );
  }
  return (
    <span
      className={styles.chip}
      data-kind="info"
      data-tone={props.tone ?? "neutral"}
    >
      {content}
    </span>
  );
}
