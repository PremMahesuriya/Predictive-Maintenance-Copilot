import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// During development the page runs on its own port, so API calls are passed on to FastAPI.
const api = 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/predict': api, '/diagnose': api, '/health': api } },
})
