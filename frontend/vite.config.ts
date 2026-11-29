import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The frontend calls the API at the relative path /api/...: Vite proxies it in
// development, nginx in production (see nginx.conf). Both strip the /api
// prefix, so the backend has no prefix and the browser sees a single origin
// (no CORS).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000", // uvicorn / compose port APP_PORT
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
