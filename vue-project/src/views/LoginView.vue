<template>
  <div class="login-page">
    <!-- Left brand panel -->
    <div class="login-brand-panel">
      <div class="brand-content">
        <div class="brand-glow"></div>
        <div class="brand-logo-wrap">
          <img v-if="TEXTS.app.loginTitle.icon?.startsWith('/')" :src="TEXTS.app.loginTitle.icon" :alt="TEXTS.app.brand" class="brand-logo-img" />
          <span v-else class="brand-logo-emoji">{{ TEXTS.app.loginTitle.icon || '🤖' }}</span>
        </div>
        <h1 class="brand-title">{{ TEXTS.app.brand || TEXTS.app.title }}</h1>
        <p class="brand-desc">{{ TEXTS.app.welcomeSubtitle || '智能对话，高效协作' }}</p>
        <div class="brand-features">
          <div class="brand-feature">
            <span class="feature-dot"></span>
            <span>多智能体协作</span>
          </div>
          <div class="brand-feature">
            <span class="feature-dot"></span>
            <span>实时流式响应</span>
          </div>
          <div class="brand-feature">
            <span class="feature-dot"></span>
            <span>自定义提示词</span>
          </div>
        </div>
      </div>
      <div class="brand-bg-circles">
        <div class="bg-circle bg-circle-1"></div>
        <div class="bg-circle bg-circle-2"></div>
        <div class="bg-circle bg-circle-3"></div>
      </div>
    </div>

    <!-- Right login form -->
    <div class="login-form-panel">
      <div class="login-card-v2">
        <div class="login-welcome">
          <h2>欢迎回来</h2>
          <p>请登录您的账户以继续</p>
        </div>
        <form @submit.prevent="login" class="login-form-v2">
          <div class="input-group-v2">
            <label for="username" class="input-label">用户名</label>
            <div class="input-wrapper">
              <div class="input-icon">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path>
                  <circle cx="12" cy="7" r="4"></circle>
                </svg>
              </div>
              <input
                type="text"
                id="username"
                v-model="username"
                placeholder="请输入用户名"
                autocomplete="username"
                class="input-v2"
              />
            </div>
          </div>
          <div class="input-group-v2">
            <label for="password" class="input-label">密码</label>
            <div class="input-wrapper">
              <div class="input-icon">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                  <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
                  <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
                </svg>
              </div>
              <input
                type="password"
                id="password"
                v-model="password"
                placeholder="请输入密码"
                autocomplete="current-password"
                @keypress.enter="login"
                class="input-v2"
              />
            </div>
          </div>
          <button class="login-btn-v2" type="submit" :disabled="isLoggingIn">
            <span v-if="isLoggingIn" class="btn-spinner"></span>
            <span>{{ isLoggingIn ? '登录中...' : '登录' }}</span>
            <svg v-if="!isLoggingIn" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M5 12h14M12 5l7 7-7 7"></path>
            </svg>
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useChatStore } from '../stores/chat'
import { TEXTS } from '../constants/texts'

const router = useRouter()
const authStore = useAuthStore()
const chatStore = useChatStore()

const username = ref('')
const password = ref('')
const isLoggingIn = ref(false)

const emit = defineEmits(['login-error'])

const login = async () => {
  if (!username.value || !password.value) {
    emit('login-error', '请输入用户名和密码')
    return
  }

  isLoggingIn.value = true

  try {
    const result = await authStore.login(username.value, password.value)
    if (result.success) {
      await chatStore.loadConversations()
      router.push('/')
    } else {
      emit('login-error', result.error)
    }
  } finally {
    isLoggingIn.value = false
  }
}
</script>

<style scoped>
.login-page {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
}

/* Left brand panel */
.login-brand-panel {
  flex: 1;
  background: var(--sidebar-bg);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}

.brand-content {
  position: relative;
  z-index: 2;
  text-align: center;
  padding: 40px;
}

.brand-glow {
  position: absolute;
  width: 300px;
  height: 300px;
  background: radial-gradient(circle, rgba(124, 58, 237, 0.25) 0%, transparent 70%);
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  pointer-events: none;
}

.brand-logo-wrap {
  width: 80px;
  height: 80px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 24px;
  animation: floatSlow 6s ease-in-out infinite;
}

.brand-logo-img {
  height: 80px;
  width: auto;
}

.brand-logo-emoji {
  font-size: 40px;
}

.brand-title {
  font-size: 28px;
  font-weight: 700;
  color: var(--sidebar-text-bright);
  margin-bottom: 8px;
  letter-spacing: -0.02em;
}

.brand-desc {
  font-size: 15px;
  color: var(--sidebar-text);
  margin-bottom: 40px;
}

.brand-features {
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: center;
}

.brand-feature {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--sidebar-text);
  font-size: 14px;
}

.feature-dot {
  width: 6px;
  height: 6px;
  background: var(--primary);
  border-radius: 50%;
  box-shadow: 0 0 8px rgba(124, 58, 237, 0.4);
}

/* Animated background circles */
.brand-bg-circles {
  position: absolute;
  inset: 0;
  overflow: hidden;
  pointer-events: none;
}

.bg-circle {
  position: absolute;
  border-radius: 50%;
  opacity: 0.06;
}

.bg-circle-1 {
  width: 400px;
  height: 400px;
  background: var(--primary);
  top: -100px;
  right: -100px;
  animation: driftCircle 20s ease-in-out infinite;
}

.bg-circle-2 {
  width: 300px;
  height: 300px;
  background: var(--accent);
  bottom: -80px;
  left: -80px;
  animation: driftCircle 25s ease-in-out infinite reverse;
}

.bg-circle-3 {
  width: 200px;
  height: 200px;
  background: var(--primary);
  top: 40%;
  left: 20%;
  animation: driftCircle 18s ease-in-out infinite 3s;
}

/* Right form panel */
.login-form-panel {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-base);
  padding: 40px;
}

.login-card-v2 {
  width: 100%;
  max-width: 400px;
  animation: slideUp 0.6s ease-out;
}

.login-welcome h2 {
  font-size: 28px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 6px;
  letter-spacing: -0.02em;
}

.login-welcome p {
  font-size: 15px;
  color: var(--text-tertiary);
  margin-bottom: 40px;
}

.login-form-v2 {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.login-form-v2 .input-group-v2:nth-child(1) {
  animation: slideUp 0.5s ease-out 0.1s both;
}

.login-form-v2 .input-group-v2:nth-child(2) {
  animation: slideUp 0.5s ease-out 0.2s both;
}

.login-form-v2 .login-btn-v2 {
  animation: slideUp 0.5s ease-out 0.3s both;
}

/* Input group */
.input-group-v2 {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.input-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary);
  padding-left: 4px;
  letter-spacing: 0.02em;
  transition: color var(--t-normal);
}

.input-group-v2:focus-within .input-label {
  color: var(--primary);
}

.input-wrapper {
  position: relative;
}

/* Icon circle badge */
.input-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  width: 34px;
  height: 34px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  background: var(--bg-base);
  color: var(--text-tertiary);
  z-index: 1;
  pointer-events: none;
  transition: all var(--t-normal);
  box-shadow: var(--shadow-xs);
}

.input-v2 {
  width: 100%;
  padding: 15px 16px 15px 56px;
  border: 1.5px solid var(--border-light);
  border-radius: var(--radius-lg);
  font-size: 15px;
  font-family: var(--font-sans);
  color: var(--text-primary);
  background: var(--bg-surface);
  transition: all var(--t-normal);
  outline: none;
  box-shadow: var(--shadow-xs);
}

.input-v2::placeholder {
  color: var(--text-tertiary);
  opacity: 0.6;
  font-weight: 400;
}

.input-v2:hover {
  border-color: var(--border-default);
  box-shadow: var(--shadow-sm);
}

.input-v2:focus {
  border-color: var(--primary);
  background: var(--bg-surface);
  box-shadow: 0 0 0 3.5px var(--primary-50), var(--shadow-md);
}

/* Focus icon highlight */
.input-wrapper:focus-within .input-icon {
  background: var(--primary);
  color: var(--text-inverse);
  box-shadow: 0 2px 8px rgba(124, 58, 237, 0.3);
}

/* Autofill background override */
.input-v2:-webkit-autofill {
  -webkit-text-fill-color: var(--text-primary);
  -webkit-box-shadow: 0 0 0 1000px var(--bg-surface) inset, var(--shadow-xs);
  transition: background-color 5000s ease-in-out 0s;
}

.input-v2:-webkit-autofill:focus {
  -webkit-box-shadow: 0 0 0 1000px var(--bg-surface) inset, 0 0 0 3.5px var(--primary-50), var(--shadow-md);
}

/* Login button */
.login-btn-v2 {
  width: 100%;
  padding: 16px;
  background: var(--gradient-primary);
  color: white;
  border: none;
  border-radius: var(--radius-lg);
  font-size: 16px;
  font-weight: 600;
  font-family: var(--font-sans);
  cursor: pointer;
  transition: all var(--t-normal);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 8px;
  position: relative;
  overflow: hidden;
  box-shadow: 0 4px 16px rgba(124, 58, 237, 0.25);
  letter-spacing: 0.02em;
}

.login-btn-v2::after {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 100%;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
  transition: left 0.5s ease;
}

.login-btn-v2:hover:not(:disabled)::after {
  left: 100%;
}

.login-btn-v2:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 8px 28px rgba(124, 58, 237, 0.4);
}

.login-btn-v2:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

.btn-spinner {
  width: 18px;
  height: 18px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

/* Animations */
@keyframes slideUp {
  from { opacity: 0; transform: translateY(16px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes floatSlow {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

@keyframes driftCircle {
  0%, 100% { transform: translate(0, 0); }
  33% { transform: translate(30px, -20px); }
  66% { transform: translate(-20px, 15px); }
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Responsive */
@media (max-width: 768px) {
  .login-page {
    flex-direction: column;
  }
  .login-brand-panel {
    flex: none;
    padding: 40px 20px;
    min-height: 200px;
  }
  .brand-content {
    padding: 20px;
  }
  .brand-features {
    display: none;
  }
  .brand-logo-wrap {
    width: 56px;
    height: 56px;
    margin-bottom: 16px;
  }
  .brand-logo-img {
    height: 56px;
  }
  .brand-logo-emoji {
    font-size: 28px;
  }
  .brand-title {
    font-size: 22px;
  }
  .brand-desc {
    margin-bottom: 0;
    font-size: 13px;
  }
  .login-form-panel {
    flex: 1;
    padding: 32px 24px;
  }
  .login-welcome h2 {
    font-size: 22px;
  }
}
</style>
