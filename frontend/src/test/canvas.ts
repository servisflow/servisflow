import { fireEvent } from "@testing-library/react";
import { vi } from "vitest";

/** Testin imza PNG'si; gerçek bir imza değildir. */
export const SIGNATURE_PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUg==";

/**
 * jsdom'da tuvalin 2B bağlamı ve PNG çıktısı yok. Çizim çağrılarını kaydeden
 * sahte bir bağlam ve sabit bir PNG kurulur; gerçek çizim tarayıcıda
 * sürücüyle doğrulanır. Testten sonra `vi.restoreAllMocks()` ile kalkar.
 */
export function stubCanvas() {
  const context = {
    beginPath: vi.fn(),
    moveTo: vi.fn(),
    lineTo: vi.fn(),
    stroke: vi.fn(),
    clearRect: vi.fn(),
  };
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(
    context as never,
  );
  vi.spyOn(HTMLCanvasElement.prototype, "toDataURL").mockReturnValue(
    SIGNATURE_PNG,
  );
  return context;
}

/** Tuvale parmakla kısa bir çizgi çizer. */
export function drawStroke(canvas: Element) {
  fireEvent.pointerDown(canvas, { pointerId: 1, clientX: 10, clientY: 20 });
  fireEvent.pointerMove(canvas, { pointerId: 1, clientX: 40, clientY: 25 });
  fireEvent.pointerUp(canvas, { pointerId: 1, clientX: 40, clientY: 25 });
}
