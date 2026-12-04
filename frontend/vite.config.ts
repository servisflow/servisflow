import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: {
    // ADR-017: geliştirmede de tek köken; /api istekleri FastAPI'ye gider.
    proxy: { "/api": "http://127.0.0.1:8000" },
  },
  build: {
    // CSP font-src ve script-src yalnız 'self' izin verir; data: adresiyle gömülü dosya üretilmez.
    assetsInlineLimit: 0,
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    unstubGlobals: true,
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: [
        "src/main.tsx",
        "src/api/schema.d.ts",
        "src/test/**",
        "src/**/*.test.{ts,tsx}",
      ],
      thresholds: { lines: 70, branches: 70, functions: 70, statements: 70 },
    },
  },
});
