import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    // Si le port 5173 est déjà pris, Vite s'arrête au lieu de passer en silence sur 5174,
    // une adresse que la règle CORS de l'API refuserait
    strictPort: true,
  },
})
