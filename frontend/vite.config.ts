import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  base: "./",
  publicDir: false,
  build: {
    outDir: "../dashboard/static/dashboard/insights",
    emptyOutDir: true,
    rolldownOptions: {
      input: fileURLToPath(new URL("./src/dashboard-insights.tsx", import.meta.url)),
      output: { entryFileNames: "dashboard-insights.js" },
    },
  },
});