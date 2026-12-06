import { X } from "lucide-react";
import { useId, type ReactNode } from "react";
import { IconButton } from "../IconButton/IconButton";
import styles from "./Dialog.module.css";
import { useModalDialog } from "./useModalDialog";

export type DialogProps = {
  open: boolean;
  onClose: () => void;
  title: string;
  children?: ReactNode;
  footer?: ReactNode;
};

/**
 * Başlık ve "Kapat" düğmesi; Dialog ve BottomSheet ortak kullanır. Başlık,
 * pencerenin erişilebilir adıdır (`aria-labelledby`).
 */
export function DialogHeader({
  titleId,
  title,
  onCloseClick,
}: {
  titleId: string;
  title: string;
  onCloseClick: () => void;
}) {
  return (
    <header className={styles.header}>
      <h2 id={titleId} className={styles.title}>
        {title}
      </h2>
      <IconButton label="Kapat" icon={X} onClick={onCloseClick} />
    </header>
  );
}

/**
 * Pencere (masaüstü): kullanıcıdan karar ister. Altlıkta çağıran Button'ları
 * verir; tehlikeli eylemde onay düğmesi danger varyantındadır. Mobilde
 * BottomSheet kullanılır. Erişilebilirlik: yerel kip `dialog`, adı başlıktır;
 * odak pencerede kalır, Esc ve "Kapat" `onClose` çağırır, kapanınca odak açan
 * öğeye döner.
 */
export function Dialog({
  open,
  onClose,
  title,
  children,
  footer,
}: DialogProps) {
  const titleId = useId();
  const { ref, onDialogClose, close } = useModalDialog(open, onClose);
  return (
    <dialog
      ref={ref}
      className={styles.dialog}
      aria-labelledby={titleId}
      onClose={onDialogClose}
    >
      <DialogHeader titleId={titleId} title={title} onCloseClick={close} />
      {children !== undefined && <div className={styles.body}>{children}</div>}
      {footer !== undefined && (
        <footer className={styles.footer}>{footer}</footer>
      )}
    </dialog>
  );
}
