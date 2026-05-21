import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './style.css'
import { useAuthStore } from './stores/auth'
import { TEXTS, loadPlatformConfig } from './constants/texts'

// 设置页面标题和图标
document.title = TEXTS.app.pageTitle

// 设置 favicon
const setFavicon = (href) => {
  // 移除现有的 favicon
  const existingLink = document.querySelector("link[rel*='icon']")
  if (existingLink) {
    existingLink.remove()
  }
  
  // 创建新的 favicon link
  const link = document.createElement('link')
  link.rel = 'icon'
  link.type = href.endsWith('.svg') ? 'image/svg+xml' : 'image/png'
  link.href = href
  document.head.appendChild(link)
}

if (TEXTS.app.favicon) {
  setFavicon(TEXTS.app.favicon)
}

const app = createApp(App)
const pinia = createPinia()

app.use(pinia)
app.use(router)

// 刷新页面时，从 localStorage 恢复登录态（token / role / username）
// 注意：只做恢复，不做网络请求；过期 token 会在 store 内部自动清理
const authStore = useAuthStore(pinia)
authStore.checkAuth()

app.mount('#app')

// 从后端加载平台名称，覆盖默认值（异步，不阻塞渲染）
loadPlatformConfig()



