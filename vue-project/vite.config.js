import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig(() => ({
  plugins: [vue()],
  base: '/',
  server: {
    host: '0.0.0.0',
    port: 3000,
    proxy: {
      '/auth': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/conversations': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/chat/': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/admin/': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        bypass(req) {
          const frontendPaths = ['/admin/settings', '/admin/chat-viewer']
          if (frontendPaths.some(p => req.url.startsWith(p))) {
            return req.url
          }
          if (req.url === '/admin/monitor' || req.url === '/admin/monitor/') {
            return req.url
          }
        }
      },
      '/agent-profiles': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/agent/': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        bypass(req) {
          if (req.url === '/agent/create' || /^\/agent\/\d+\/edit/.test(req.url)) {
            return req.url
          }
        }
      },
      '/mcp-servers': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/skills': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/prompts': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/user': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/health': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      },
      '/platform-config': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true
      }
    }
  }
}))
