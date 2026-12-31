import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'
import { VitePWA } from 'vite-plugin-pwa'
import frappeui from 'frappe-ui/vite'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    frappeui({
      frappeProxy: true,
      jinjaBootData: true,
      lucideIcons: false,
      codeLanguages: false,
      buildConfig: {
        outDir: '../ti_whatsapp/public/frontend',
        indexHtmlPath: '../ti_whatsapp/www/ti_whatsapp.html',
        emptyOutDir: true,
        sourcemap: true,
      },
    }),
    vue(),
    VitePWA({
      registerType: 'autoUpdate',
      workbox: {
        maximumFileSizeToCacheInBytes: 8 * 1024 * 1024,
        // the page itself is served by Frappe, never from the service worker cache
        navigateFallback: null,
      },
      manifest: {
        display: 'standalone',
        name: 'TI WhatsApp',
        short_name: 'TI WhatsApp',
        start_url: '/ti-whatsapp',
        scope: '/ti-whatsapp',
        description: 'WhatsApp inbox for your team',
        theme_color: '#00a884',
        background_color: '#f0f2f5',
        icons: [
          {
            src: '/assets/ti_whatsapp/images/logo-192.png',
            sizes: '192x192',
            type: 'image/png',
            purpose: 'any',
          },
          {
            src: '/assets/ti_whatsapp/images/logo-512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'any',
          },
        ],
      },
    }),
  ],
  resolve: {
    alias: {
      '@': path.resolve(import.meta.dirname, 'src'),
    },
  },
  optimizeDeps: {
    include: ['opus-recorder'],
    exclude: ['frappe-ui'],
  },
})
