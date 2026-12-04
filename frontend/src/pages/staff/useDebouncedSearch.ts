import { useEffect, useState } from "react";
import { errorMessage } from "../../api/client";

export const SEARCH_MIN = 2;
export const SEARCH_DELAY_MS = 250;

export type SearchState<T> =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "done"; text: string; result: T }
  | { kind: "failed"; message: string };

type Answer<T> = { text: string } & ({ result: T } | { message: string });

/**
 * Yazılan metni gecikmeyle arar (en az 2 karakter). Yanıt hangi metne ait
 * olduğuyla saklanır; metin değiştiyse eski yanıt gösterilmez, böylece geç
 * dönen eski bir istek yeni aramanın yerine geçmez.
 */
export function useDebouncedSearch<T>(
  text: string,
  fetcher: (text: string) => Promise<T>,
): SearchState<T> {
  const [answer, setAnswer] = useState<Answer<T>>();
  const trimmed = text.trim();
  useEffect(() => {
    if (trimmed.length < SEARCH_MIN) {
      return;
    }
    let active = true;
    const timer = setTimeout(() => {
      fetcher(trimmed).then(
        (result) => active && setAnswer({ text: trimmed, result }),
        (error: unknown) =>
          active && setAnswer({ text: trimmed, message: errorMessage(error) }),
      );
    }, SEARCH_DELAY_MS);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [trimmed, fetcher]);
  if (trimmed.length < SEARCH_MIN) {
    return { kind: "idle" };
  }
  if (answer?.text !== trimmed) {
    return { kind: "loading" };
  }
  return "result" in answer
    ? { kind: "done", text: trimmed, result: answer.result }
    : { kind: "failed", message: answer.message };
}
