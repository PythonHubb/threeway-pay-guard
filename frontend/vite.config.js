import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The build goes straight into Flask's static folder, so `python run_web.py` serves it.
export default defineConfig({
  plugins: [react()],
  build: { outDir: '../app/web/static', emptyOutDir: true },
  server: { proxy: { '/api': 'http://127.0.0.1:5000' } },
})
