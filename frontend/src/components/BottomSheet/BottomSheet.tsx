import { useId } from "react";
import { DialogHeader, type DialogProps } from "../Dialog/Dialog";
import { useModalDialog } from "../Dialog/useModalDialog";
import styles from "./BottomSheet.module.css";

/**
 * Alt sayfa (mobil): ekranın altından açılır; kısa bir adım ya da karar için.
 * Altlıkta çağıran tam genişlikte bir Button lg verir. Masaüstünde Dialog
 * kullanılır. Erişilebilirlik: Dialog ile aynı; yerel kip `dialog`, adı
 * başlıktır, Esc ve "Kapat" `onClose` çağırır, odak açan öğeye döner. Tutamaç
 * yalnız görseldir.
 */
export function BottomSheet({
  open,
  onClose,
  title,
  children,
  footer,
}: DialogProps) {
  const titleId = useId();
  const { ref, onCancel, onDialogClose, close } = useModalDialog(open, onClose);
  return (
    <dialog
      ref={ref}
      className={styles.sheet}
      aria-labelledby={titleId}
      onCancel={onCancel}
      onClose={onDialogClose}
    >
      <div className={styles.handle} aria-hidden>
        <span className={styles.grabber} />
      </div>
      <DialogHeader titleId={titleId} title={title} onCloseClick={close} />
      {children !== undefined && <div className={styles.body}>{children}</div>}
      {footer !== undefined && <div className={styles.footer}>{footer}</div>}
    </dialog>
  );
}
