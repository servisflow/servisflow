import { useEffect, useLayoutEffect, useRef, type SyntheticEvent } from "react";

/**
 * Yerel kip `dialog` öğesini `open` prop'una bağlar (Dialog ve BottomSheet).
 * Pencereyi yalnız `open` açar ve kapatır: "Kapat" ve Esc yalnız `onClose`
 * çağırır; çağıran `open`'ı false yapmazsa (ör. kayıt sürerken) pencere açık
 * kalır. Odak tuzağı ve kapanınca odağın açan öğeye dönmesi tarayıcıdan gelir;
 * pencere açıkken kaldırılırsa da önce kapatılır, odak açan öğeye döner.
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

  // Kaldırma adımları odağı geri vermez; açık pencere kaldırılmadan önce kapanır.
  useLayoutEffect(() => {
    const element = ref.current;
    return () => {
      openProp.current = false;
      if (element?.open) {
        element.close();
      }
    };
  }, []);

  return {
    ref,
    /** Esc: tarayıcı kapatmaz; karar çağıranındır. */
    onCancel: (event: SyntheticEvent<HTMLDialogElement>) => {
      event.preventDefault();
      onClose();
    },
    /**
     * Tarayıcı pencereyi kendisi kapattıysa (ör. Esc ikinci kez) çağırana
     * bildirir. `close` olayı bir sonraki görevde gelir; pencere o arada
     * yeniden açıldıysa olay eskidir ve yok sayılır.
     */
    onDialogClose: () => {
      if (openProp.current && !ref.current?.open) {
        onClose();
      }
    },
    /** Kapat düğmesi. */
    close: onClose,
  };
}
