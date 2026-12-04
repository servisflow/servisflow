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

/** Bir eylemi başlatır; ekranda tek primary. Yüklenirken tıklanamaz ve aria-busy taşır. */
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
