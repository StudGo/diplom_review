import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0', // Позволяет Docker пробрасывать порт наружу
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://web:8000', // Указываем имя контейнера бэкенда из docker-compose
        changeOrigin: true,
      },
      '/media': {
        target: 'http://web:8000', // Указываем имя контейнера бэкенда из docker-compose
        changeOrigin: true,
      }
    }
  }
})