import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import path from 'node:path'
import { metaPlugin } from './scripts/metaPlugin.ts'

// Binds IPv4 explicitly: `localhost` resolves IPv6-only on this machine.
export default defineConfig({
  plugins: [react(), tailwindcss(), metaPlugin(__dirname)],
  resolve: { alias: { '@': path.resolve(__dirname, 'src'), '@spec': path.resolve(__dirname, '../spec') } },
  server: { host: '127.0.0.1', port: 5183, strictPort: true, fs: { allow: ['..'] } },
  preview: { host: '127.0.0.1', port: 5184 },
})
