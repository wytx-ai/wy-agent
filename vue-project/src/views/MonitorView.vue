<template>
  <div class="monitor-page">
    <header class="monitor-header">
      <div class="monitor-header-left">
        <div class="monitor-logo-wrap">
          <img src="/wy-agent-mark.svg" :alt="TEXTS.app.brand" class="monitor-logo-img" />
        </div>
        <h1 class="monitor-brand">{{ TEXTS.app.title }}</h1>
        <span class="monitor-page-title">运营监控</span>
      </div>
      <div class="monitor-header-right">
        <span class="monitor-user-avatar">{{ authStore.username ? authStore.username.charAt(0).toUpperCase() : 'U' }}</span>
        <span class="monitor-user-name">{{ authStore.username }}</span>
        <router-link to="/" class="monitor-chat-link">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
          </svg>
          返回对话
        </router-link>
      </div>
    </header>

    <div class="monitor-body">
      <MonitorTab @error="toastRef?.error($event)" />
    </div>
    <ToastNotification ref="toastRef" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { TEXTS } from '../constants/texts'
import MonitorTab from '../components/admin/MonitorTab.vue'
import ToastNotification from '../components/ToastNotification.vue'

const router = useRouter()
const authStore = useAuthStore()
const toastRef = ref(null)

onMounted(() => {
  if (!authStore.checkAuth()) {
    router.push('/login')
  }
})
</script>

<style scoped>
.monitor-page {
  min-height: 100vh;
  background: var(--bg-base);
  display: flex;
  flex-direction: column;
}

.monitor-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 32px;
  height: 56px;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-light);
  position: sticky;
  top: 0;
  z-index: 10;
}

.monitor-header-left {
  display: flex;
  align-items: center;
  gap: 0;
}

.monitor-logo-wrap {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.monitor-logo-img {
  height: 32px;
  width: auto;
}

.monitor-brand {
  font-size: 14px;
  font-weight: 700;
  color: var(--primary);
  letter-spacing: 0.01em;
  margin-left: 10px;
  padding-left: 10px;
  border-left: 1px solid var(--border-default);
  line-height: 1;
}

.monitor-page-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-left: 12px;
  padding-left: 12px;
  border-left: 1px solid var(--border-default);
  line-height: 1;
}

.monitor-header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.monitor-user-avatar {
  width: 28px;
  height: 28px;
  background: var(--gradient-primary);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.monitor-user-name {
  font-size: 13px;
  color: var(--text-secondary);
  font-weight: 500;
}

.monitor-chat-link {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  background: var(--gradient-primary);
  color: white;
  text-decoration: none;
  border-radius: var(--radius-full);
  font-size: 13px;
  font-weight: 500;
  transition: all var(--t-fast);
}

.monitor-chat-link:hover {
  opacity: 0.9;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);
}

.monitor-body {
  flex: 1;
  padding: 24px 32px;
}

@media (max-width: 767px) {
  .monitor-header {
    padding: 0 16px;
    height: 48px;
  }
  .monitor-brand, .monitor-user-name {
    display: none;
  }
  .monitor-body {
    padding: 12px 16px;
  }
}
</style>
