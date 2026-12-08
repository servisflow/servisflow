import { MessageCircle, Phone, Wrench } from "lucide-react";
import type { ReactNode } from "react";
import { IconLink } from "../IconButton/IconButton";
import styles from "./CustomerPageShell.module.css";

type CustomerPageShellProps = {
  shopName: string;
  /** Adın altındaki kısa satır (ör. "Kadıköy · ServisFlow ile"). */
  shopMeta?: string;
  /** Servisin telefonu; verilirse "Servisi ara" ve "Servise mesaj yaz" görünür. */
  phone?: string;
  /** Sayfanın altında sabit eylem çubuğu (ör. onay toplamı ve "Onayla ve imzala"). */
  actionBar?: ReactNode;
  children: ReactNode;
};

/** Telefon bağlantısı için yalnız rakam ve baştaki +: "0212 555 00 00" -> "02125550000". */
export const dialable = (phone: string) => phone.replace(/[^\d+]/g, "");

/**
 * Müşteri sayfası (Figma Template/CustomerPageShell): SMS ya da WhatsApp
 * linkiyle açılır, giriş yoktur. Servisin kimliği, ara ve mesaj düğmeleri, tek
 * sütun içerik ve altta eylem çubuğu. Sütun en fazla 480 px'tir; geniş ekranda
 * ortalanır ve kenarlı bir kâğıt gibi görünür. Yer işaretleri: servis başlığı
 * `header`, içerik `main`. Ara ve mesaj düğmelerinin adı ikonun anlamını yazar.
 */
export function CustomerPageShell({
  shopName,
  shopMeta,
  phone,
  actionBar,
  children,
}: CustomerPageShellProps) {
  return (
    <div className={styles.page}>
      <div className={styles.column}>
        <header className={styles.header}>
          <span className={styles.mark} aria-hidden>
            <Wrench className={styles.markIcon} />
          </span>
          <p className={styles.shop}>
            <span className={styles.shopName}>{shopName}</span>
            {shopMeta && <span className={styles.shopMeta}>{shopMeta}</span>}
          </p>
          {phone && (
            <>
              <IconLink
                variant="secondary"
                icon={Phone}
                label="Servisi ara"
                href={`tel:${dialable(phone)}`}
              />
              <IconLink
                variant="secondary"
                icon={MessageCircle}
                label="Servise mesaj yaz"
                href={`sms:${dialable(phone)}`}
              />
            </>
          )}
        </header>
        <main className={styles.main}>{children}</main>
        {actionBar && <div className={styles.actionBar}>{actionBar}</div>}
      </div>
    </div>
  );
}
