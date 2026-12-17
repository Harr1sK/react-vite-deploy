import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { resolve } from 'path'

export default defineConfig({
  root: resolve(import.meta.dirname, 'frontend'),
  plugins: [react()],
  server: {
    port: 5173,
  },
})