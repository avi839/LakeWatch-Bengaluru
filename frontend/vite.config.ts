import { defineConfig, loadEnv } from "vite";
import vue from "@vitejs/plugin-vue";
import { fileURLToPath, URL } from "node:url";

// The frontend calls the API under /api. In development Vite forwards /api to the
// LakeWatch API (python -m lakewatch serve), so the browser never needs open CORS.
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "");
  const target = env.LAKEWATCH_API_TARGET || "http://127.0.0.1:8000";
  return {
    plugins: [vue()],
    resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
    server: {
      port: 5173,
      proxy: { "/api": { target, changeOrigin: true, rewrite: (p) => p.replace(/^\/api/, "") } },
    },
    preview: {
      port: 4173,
      proxy: { "/api": { target, changeOrigin: true, rewrite: (p) => p.replace(/^\/api/, "") } },
    },
    build: { chunkSizeWarningLimit: 1200 },
    worker: { format: "es" },
  };
});
