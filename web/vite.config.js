import { defineConfig } from "vite";

// COOP/COEP habilitan SharedArrayBuffer -> ONNX Runtime puede usar varios hilos.
const aislamiento = {
  "Cross-Origin-Opener-Policy": "same-origin",
  "Cross-Origin-Embedder-Policy": "require-corp",
};

export default defineConfig({
  optimizeDeps: { exclude: ["onnxruntime-web"] },
  build: { target: "es2022", chunkSizeWarningLimit: 2000 },
  server: { headers: aislamiento },
  preview: { headers: aislamiento },
});
