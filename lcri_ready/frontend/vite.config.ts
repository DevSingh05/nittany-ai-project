import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// The API defaults to 127.0.0.1:8020. Override with LCRI_API=http://127.0.0.1:8021
const target = process.env.LCRI_API ?? 'http://127.0.0.1:8020'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': target } },
  preview: { proxy: { '/api': target } },
})
