import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    vue(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icons/icon-192.png', 'icons/apple-touch-icon.png', 'favicon-32.png'],
      manifest: {
        name: '九一集英社',
        short_name: '九一集英社',
        description: '九一集英社好友记忆站——照片、语录与糖度榜单',
        lang: 'zh-CN',
        theme_color: '#eb5a77',
        background_color: '#fdf4f6',
        display: 'standalone',
        start_url: '/',
        icons: [
          { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' }
        ]
      }
    })
  ],
  server: {
    proxy: {
      '/api': 'http://localhost:8000'
    }
  }
})
