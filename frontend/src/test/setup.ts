import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(cleanup);

// jsdom 31'de `dialog` öğesinin showModal ve close yöntemleri yok. Burada yalnız
// açık/kapalı durumu ve `close` olayı kurulur; odak tuzağı ve Esc gerçek
// tarayıcıda sürücüyle doğrulanır (özellik haritası, arac-bulma-ve-kayit).
// Ortamı `node` olan test dosyalarında (eslint-rules) DOM yoktur.
if (typeof HTMLDialogElement !== "undefined") {
  HTMLDialogElement.prototype.showModal ??= function (this: HTMLDialogElement) {
    this.open = true;
  };
  HTMLDialogElement.prototype.close ??= function (this: HTMLDialogElement) {
    this.open = false;
    this.dispatchEvent(new Event("close"));
  };
}
