import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  // Aplikacja działa pod /app/, a pozostałe adresy (np. /budgets/) należą do Django
  base: "/app/",
  plugins: [react()],
  server: {
    proxy: {
      // Wszystko poza /app/ przekazujemy do Django. Przeglądarka widzi jedną domenę,
      // więc ciasteczka sesji działają i nie trzeba konfigurować CORS.
      // changeOrigin: false zostawia nagłówek Host, z którym Django porównuje Origin (CSRF).
      "^/(?!app(/|$))": { target: backend, changeOrigin: false },
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
  },
});
