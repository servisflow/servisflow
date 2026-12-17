// Tasarım sistemi kuralı: renk ve boşluk yalnız token'dan gelir (ADR-015).
const tokenHint =
  "Tasarım token'ını kullan: var(--sf-...); tanımlar src/styles/tokens.css dosyasında.";
const colorMessage = `Sabit renk yasak. ${tokenHint} Örnek: var(--sf-color-text-primary).`;
const spaceMessage = `margin, padding ve gap yalnız 0, auto ya da var(--sf-space-N) alır. ${tokenHint}`;
const spaceValue = String.raw`/^(0|auto|var\(--sf-space-[0-9]+\))(\s+(0|auto|var\(--sf-space-[0-9]+\)))*$/`;

const tokenRules = {
  "color-no-hex": [true, { message: colorMessage }],
  "color-named": ["never", { message: colorMessage }],
  "function-disallowed-list": [
    [
      "rgb",
      "rgba",
      "hsl",
      "hsla",
      "hwb",
      "lab",
      "lch",
      "oklab",
      "oklch",
      "color",
      "color-mix",
    ],
    { message: colorMessage },
  ],
  "declaration-property-value-allowed-list": [
    {
      "/^(margin|padding)(-.+)?$/": [spaceValue],
      "/^(row-|column-)?gap$/": [spaceValue],
    },
    { message: spaceMessage },
  ],
};

export default {
  extends: ["stylelint-config-standard"],
  rules: {
    ...tokenRules,
    // Kısa hex önerisi ("#fff" yaz) sabit renk hatasının yanında yanlış yolu gösterir;
    // tokens.css'te de Figma değerleri uzun biçimiyle kalır.
    "color-hex-length": null,
    "selector-class-pattern": [
      "^[a-z][a-zA-Z0-9]*$",
      {
        message:
          "Sınıf adı camelCase olsun; bileşen onu styles.sinifAdi olarak okur.",
      },
    ],
  },
  overrides: [
    {
      // Token değerlerinin tek kaynağı; Figma değerleri olduğu gibi yazılır.
      files: ["src/styles/tokens.css"],
      rules: Object.fromEntries(
        Object.keys(tokenRules).map((rule) => [rule, null]),
      ),
    },
  ],
};
