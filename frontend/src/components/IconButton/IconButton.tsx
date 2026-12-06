import type { LucideIcon } from "lucide-react";
import type { AnchorHTMLAttributes, ButtonHTMLAttributes } from "react";
import styles from "./IconButton.module.css";

type IconButtonLook = {
  /** Erişilebilir ad (aria-label) ve araç ipucu (title). */
  label: string;
  icon: LucideIcon;
  variant?: "primary" | "secondary" | "ghost";
  size?: "md" | "lg";
};

type IconButtonProps = Omit<
  ButtonHTMLAttributes<HTMLButtonElement>,
  "children" | "className" | "style" | "aria-label" | "title"
> &
  IconButtonLook;

type IconLinkProps = Omit<
  AnchorHTMLAttributes<HTMLAnchorElement>,
  "children" | "className" | "style" | "aria-label" | "title" | "href"
> &
  IconButtonLook & { href: string };

/**
 * Yalnız ikonlu buton (Figma IconButton). Görünür etiket yoktur; `label` düğmenin
 * erişilebilir adı (aria-label) ve fare için araç ipucudur (title), bu yüzden
 * zorunludur. İkon süstür (aria-hidden). Varsayılan tür button'dır. Mobilde lg (48 px).
 */
export function IconButton({
  label,
  icon: Icon,
  variant = "ghost",
  size = "md",
  type = "button",
  ...rest
}: IconButtonProps) {
  return (
    <button
      {...rest}
      type={type}
      className={styles.iconButton}
      data-variant={variant}
      data-size={size}
      aria-label={label}
      title={label}
    >
      <Icon className={styles.icon} aria-hidden />
    </button>
  );
}

/**
 * IconButton görünümünde bağlantı: tel: ve sms: gibi bir adrese gider (ör. müşteri
 * sayfasında "Ara", "Mesaj gönder"). `label` bağlantının erişilebilir adı ve araç
 * ipucudur; ikon süstür.
 */
export function IconLink({
  label,
  icon: Icon,
  variant = "ghost",
  size = "md",
  ...rest
}: IconLinkProps) {
  return (
    <a
      {...rest}
      className={styles.iconButton}
      data-variant={variant}
      data-size={size}
      aria-label={label}
      title={label}
    >
      <Icon className={styles.icon} aria-hidden />
    </a>
  );
}
