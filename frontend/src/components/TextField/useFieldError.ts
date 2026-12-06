import { useEffect, useRef, useState } from "react";

/**
 * Alanın hatası, hatayı alan değere aittir. Kullanıcı alanı değiştirince hata
 * gizlenir ve yardım metni (ör. okunan sayı) yeniden görünür. Formun sonraki
 * gönderimi gizlemeyi kaldırır; form aynı hatayı yeniden verirse hata yeniden
 * görünür. TextField, TextArea ve Select bunu kullanır; form ayrıca bir şey
 * yapmaz.
 */
export function useFieldError<
  T extends HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement,
>(errorText: string | undefined) {
  const ref = useRef<T>(null);
  const [dismissed, setDismissed] = useState<string>();
  useEffect(() => {
    const form = ref.current?.form;
    if (!form) {
      return;
    }
    const reset = () => setDismissed(undefined);
    form.addEventListener("submit", reset);
    return () => form.removeEventListener("submit", reset);
  }, []);
  return {
    ref,
    error: errorText === dismissed ? undefined : errorText,
    dismiss: () => setDismissed(errorText),
  };
}
