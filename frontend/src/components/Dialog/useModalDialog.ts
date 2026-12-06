import { useEffect, useRef } from "react";

/**
 * Yerel kip `dialog` öğesini `open` prop'una bağlar (Dialog ve BottomSheet).
 * Odak tuzağı, Esc ve kapanınca odağın açan öğeye dönmesi tarayıcıdan gelir.
 * Kullanıcı kapatınca (Esc ya da `close()`) `onClose` bir kez çağrılır;
 * kapanış `open` prop'undan geldiyse yeniden çağrılmaz.
 */
export function useModalDialog(open: boolean, onClose: () => void) {
  const ref = useRef<HTMLDialogElement>(null);
  const openProp = useRef(open);

  useEffect(() => {
    openProp.current = open;
    const element = ref.current;
    if (open && !element?.open) {
      element?.showModal();
    } else if (!open && element?.open) {
      element.close();
    }
  }, [open]);

  return {
    ref,
    /** `dialog` öğesinin `close` olayına verilir. */
    onDialogClose: () => {
      if (openProp.current) {
        onClose();
      }
    },
    /** Kapat düğmesi: pencereyi kapatır; `onClose` `close` olayından gelir. */
    close: () => ref.current?.close(),
  };
}
