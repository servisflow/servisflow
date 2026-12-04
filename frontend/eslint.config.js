import js from "@eslint/js";
import prettierRecommended from "eslint-plugin-prettier/recommended";
import react from "eslint-plugin-react";
import reactHooks from "eslint-plugin-react-hooks";
import { defineConfig, globalIgnores } from "eslint/config";
import globals from "globals";
import tseslint from "typescript-eslint";

// NFR-14, ADR-016: oturum sunucunun HttpOnly çerezinde kalır; tarayıcı deposu kullanılmaz.
const storageMessage =
  "Tarayıcı deposu yasak (NFR-14, ADR-016). Oturum sunucunun koyduğu çerezde kalır; ekran durumunu React state'te (useState) tut.";
const storageObjects = ["window", "globalThis", "self"];
const storageNames = ["localStorage", "sessionStorage"];
const htmlMessage =
  "Kullanıcı metni HTML olarak basılmaz (NFR-14). Metni JSX içinde {değer} olarak yaz; React kaçışlar.";
// ADR-015: renk ve boşluk bileşenin CSS Module dosyasında token'dan gelir; CSP style-src 'self' satır içi stili de engeller (ADR-017).
const styleMessage =
  "Satır içi stil yok (ADR-015). Stili bileşenin CSS Module dosyasına yaz ve değeri token'dan al: var(--sf-...).";

export default defineConfig([
  globalIgnores(["dist", "coverage", "src/api/schema.d.ts"]),
  js.configs.recommended,
  tseslint.configs.recommended,
  react.configs.flat.recommended,
  react.configs.flat["jsx-runtime"],
  reactHooks.configs.flat["recommended-latest"],
  {
    languageOptions: { globals: globals.browser },
    // "detect" ESLint 10'da çöker (eslint-plugin-react 7.37 eski context API'sini çağırır).
    settings: { react: { version: "19.3" } },
    rules: {
      complexity: ["error", 10],
      "react/no-danger": "error",
      "no-restricted-syntax": [
        "error",
        {
          selector: "JSXAttribute[name.name='dangerouslySetInnerHTML']",
          message: htmlMessage,
        },
        {
          // createElement ve props nesnesiyle geçen dangerouslySetInnerHTML.
          selector:
            "Property:matches([key.name='dangerouslySetInnerHTML'], [key.value='dangerouslySetInnerHTML'])",
          message: htmlMessage,
        },
        {
          selector:
            "AssignmentExpression > MemberExpression.left[property.name=/^(innerHTML|outerHTML)$/]",
          message: htmlMessage,
        },
        {
          selector: "CallExpression[callee.property.name='insertAdjacentHTML']",
          message: htmlMessage,
        },
        {
          selector: "JSXAttribute[name.name='style']",
          message: styleMessage,
        },
      ],
      "no-restricted-globals": [
        "error",
        ...storageNames.map((name) => ({ name, message: storageMessage })),
      ],
      "no-restricted-properties": [
        "error",
        ...storageObjects.flatMap((object) =>
          storageNames.map((property) => ({
            object,
            property,
            message: storageMessage,
          })),
        ),
      ],
    },
  },
  {
    files: ["*.config.{js,ts,mjs}", "driver/**/*.ts"],
    languageOptions: { globals: globals.node },
  },
  prettierRecommended,
]);
