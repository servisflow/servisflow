import { LoaderCircle, type LucideIcon } from "lucide-react";
import type { ButtonHTMLAttributes } from "react";
import styles from "./Button.module.css";

type ButtonProps = Omit<
  ButtonHTMLAttributes<HTMLButtonElement>,
  "children" | "className" | "style"
> & {
  label: string;
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "md" | "lg";
  icon?: LucideIcon;
  loading?: boolean;
};

/**
 * Buton: bir eylemi başlatır; ekranda tek primary. Masaüstünde md (40 px),
 * mobilde lg (48 px). İkon etiket rengini izler ve ekran okuyucudan gizlidir;
 * erişilebilir ad etikettir. Yüklenirken dönen ikon gösterilir, düğme
 * tıklanamaz ve aria-busy taşır. Odak halkası klavye odağında görünür.
 */
export function Button({
  label,
  variant = "primary",
  size = "md",
  icon: Icon,
  loading = false,
  disabled = false,
  type = "button",
  ...rest
}: ButtonProps) {
  const Glyph = loading ? LoaderCircle : Icon;
  return (
    <button
      {...rest}
      type={type}
      className={styles.button}
      data-variant={variant}
      data-size={size}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
    >
      {Glyph && <Glyph className={styles.icon} aria-hidden />}
      {label}
    </button>
  );
}
