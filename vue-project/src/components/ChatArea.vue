<!--
  聊天区域核心组件，由 ChatLayout.vue 引用。
  包含：消息列表(MessageBubble)、滚动到底部按钮、输入框、欢迎页。
-->
<template>
  <div class="main-chat">
    <ChatHeader
      :title="currentChatTitle"
      :current-agent="currentAgent"
      :default-agent="defaultAgent"
      :agents="agents"
      :is-admin="isAdmin"
      :username="username"
      :readonly="readonly"
      @toggle-sidebar="$emit('toggle-sidebar')"
      @switch-agent="$emit('switch-agent', $event)"
      @sign-out="$emit('sign-out')"
      @open-admin="$emit('open-admin', $event)"
    />

    <div class="chat-messages" ref="chatMessagesRef" @scroll="handleScroll">
      <!-- Welcome screen when no messages -->
      <div v-if="messages.length === 0 && !isLoading && !hasConversation" class="welcome-screen">
        <div class="welcome-hero">
          <div class="welcome-icon-wrap">
            <div class="welcome-icon-glow"></div>
            <span v-if="currentAgent?.icon" class="welcome-icon-emoji">{{ currentAgent.icon }}</span>
            <img
              v-else
              src="/wy-agent-mark.svg"
              alt="WY-Agent"
              class="welcome-icon-logo"
            />
          </div>
          <h1 class="welcome-greeting">{{ currentAgent?.name || greeting }}</h1>
          <p class="welcome-subtitle">{{ currentAgent?.description || welcomeSubtitle }}</p>
        </div>
        <!-- MCP 权限提示 -->
        <div v-if="restrictedMcpNames && restrictedMcpNames.length > 0" class="mcp-permission-notice">
          <svg class="notice-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
          <span>您没有以下工具的调用权限：{{ restrictedMcpNames.join('、') }}，可能会影响对话，有问题请联系管理员</span>
        </div>
        <p class="welcome-guide-text">请输入您的问题开始对话</p>
      </div>

      <!-- MCP 权限提示（对话中也显示） -->
      <div v-if="restrictedMcpNames && restrictedMcpNames.length > 0 && messages.length > 0" class="mcp-permission-notice mcp-notice-inline">
        <svg class="notice-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="10"></circle>
          <line x1="12" y1="8" x2="12" y2="12"></line>
          <line x1="12" y1="16" x2="12.01" y2="16"></line>
        </svg>
        <span>您没有以下工具的调用权限：{{ restrictedMcpNames.join('、') }}，可能会影响对话，有问题请联系管理员</span>
      </div>

      <!-- Messages list -->
      <MessageBubble
        v-for="msg in messages"
        :key="msg.id"
        :msg="msg"
        :highlight-keyword="highlightKeyword"
        :feedback-state="feedbackStates[msg.messageId] || 0"
        :username="username"
        :agent-icon="currentAgent?.icon || defaultAgent?.icon || '🤖'"
        :is-generating="isGenerating"
        :readonly="readonly"
        @feedback="handleFeedback"
        @edit="handleEdit"
      />
    </div>

    <!-- 滚动到底部按钮 -->
    <Transition name="scroll-btn">
      <button
        v-show="!isNearBottom"
        class="scroll-to-bottom-btn"
        @click="scrollToBottom"
        title="滚动到最新消息"
      >
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 5v14M5 12l7 7 7-7"></path>
        </svg>
      </button>
    </Transition>

    <!-- Readonly banner for admin view -->
    <div v-if="readonly" class="readonly-banner">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect>
        <path d="M7 11V7a5 5 0 0 1 10 0v4"></path>
      </svg>
      管理员只读模式 — 仅可查看，无法发送消息
    </div>

    <!-- Enhanced input area -->
    <div v-else class="input-area-v2">
      <div class="input-card">
        <!-- Active agent chip -->
        <div v-if="currentAgent" class="active-agent-chip">
          <span class="chip-icon">{{ currentAgent.icon || '🤖' }}</span>
          <span class="chip-name">{{ currentAgent.name }}</span>
        </div>
        <div class="input-row">
          <textarea
            ref="inputRef"
            class="message-input-v2"
            placeholder="请输入您的问题..."
            rows="1"
            v-model="localInput"
            @input="autoResize"
            @keypress="handleKeyPress"
          ></textarea>
          <button
            class="send-btn-v2"
            :class="{ 'stop-mode': isGenerating, 'has-text': localInput.trim() }"
            @click="isGenerating ? $emit('stop') : send()"
            :disabled="!isGenerating && !localInput.trim()"
          >
            <svg v-if="!isGenerating" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M22 2L11 13M22 2l-7 20-4-9-9-4 20-7z"></path>
            </svg>
            <svg v-else width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
              <rect x="6" y="6" width="12" height="12" rx="2"></rect>
            </svg>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import ChatHeader from './ChatHeader.vue'
import MessageBubble from './MessageBubble.vue'

const props = defineProps({
  messages: { type: Array, default: () => [] },
  currentChatTitle: { type: String, default: '' },
  isGenerating: { type: Boolean, default: false },
  isLoading: { type: Boolean, default: false },
  hasConversation: { type: Boolean, default: false },
  highlightKeyword: { type: String, default: '' },
  feedbackStates: { type: Object, default: () => ({}) },
  welcomeTitle: { type: String, default: '' },
  welcomeSubtitle: { type: String, default: '' },
  username: { type: String, default: '' },
  // Pass-through to ChatHeader
  currentAgent: { type: Object, default: null },
  defaultAgent: { type: Object, default: null },
  agents: { type: Array, default: () => [] },
  isAdmin: { type: Boolean, default: false },
  restrictedMcpNames: { type: Array, default: () => [] },
  readonly: { type: Boolean, default: false }
})

const emit = defineEmits([
  'send', 'stop', 'toggle-sidebar', 'feedback', 'edit', 'switch-agent', 'sign-out', 'open-admin'
])

const localInput = ref('')
const inputRef = ref(null)
const chatMessagesRef = ref(null)
const isNearBottom = ref(true)

// Time-based greeting
const greeting = computed(() => {
  const hour = new Date().getHours()
  if (hour < 6) return '夜深了，还在工作吗？'
  if (hour < 12) return '早上好！今天想了解什么？'
  if (hour < 14) return '中午好！有什么可以帮您的？'
  if (hour < 18) return '下午好！请问有什么需要？'
  return '晚上好！有什么可以帮您的？'
})

const autoResize = (event) => {
  const textarea = event.target
  textarea.style.height = 'auto'
  textarea.style.height = Math.min(textarea.scrollHeight, 160) + 'px'
}

const handleKeyPress = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    send()
  }
}

const send = () => {
  if (!localInput.value.trim()) return
  emit('send', localInput.value)
  localInput.value = ''
  if (inputRef.value) inputRef.value.style.height = 'auto'
}

const handleScroll = () => {
  const el = chatMessagesRef.value
  if (!el) return
  isNearBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 50
}

const handleFeedback = (messageId, type) => {
  emit('feedback', messageId, type)
}

const handleEdit = (messageId, newContent) => {
  emit('edit', messageId, newContent)
}

watch(() => props.messages.length, async () => {
  if (isNearBottom.value) { await nextTick(); scrollToBottom() }
})

watch(
  () => {
    const last = props.messages[props.messages.length - 1]
    return last?.renderedHtml || last?.content || ''
  },
  async () => {
    if (isNearBottom.value) { await nextTick(); scrollToBottom() }
  }
)

const scrollToBottom = () => {
  const el = chatMessagesRef.value
  if (el) el.scrollTop = el.scrollHeight
}

defineExpose({ scrollToBottom, chatMessagesRef })
</script>

<style scoped>
/* Welcome screen */
.welcome-screen {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 60%;
  padding: 40px 20px;
  animation: fadeIn 0.5s var(--ease);
}

.welcome-hero {
  text-align: center;
  margin-bottom: 24px;
}

.welcome-icon-wrap {
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 24px;
}

.welcome-icon-glow {
  position: absolute;
  width: 100px;
  height: 100px;
  background: radial-gradient(circle, rgba(124, 58, 237, 0.15) 0%, transparent 70%);
  border-radius: 50%;
  animation: pulseGlow 3s ease-in-out infinite;
}

.welcome-icon-emoji {
  font-size: 56px;
  position: relative;
  z-index: 1;
  animation: floatIcon 4s ease-in-out infinite;
}

.welcome-icon-logo {
  width: 86px;
  height: 86px;
  display: block;
  position: relative;
  z-index: 1;
  animation: floatIcon 4s ease-in-out infinite;
}

.welcome-greeting {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 8px;
  letter-spacing: -0.01em;
}

.welcome-subtitle {
  font-size: 15px;
  color: var(--text-secondary);
  max-width: 400px;
  margin: 0 auto;
  line-height: 1.5;
}

.welcome-guide-text {
  font-size: 14px;
  color: var(--text-tertiary);
  margin-top: 8px;
}

/* MCP permission notice */
.mcp-permission-notice {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 16px;
  background: #fef3c7;
  border: 1px solid #f59e0b;
  border-radius: 8px;
  color: #92400e;
  font-size: 13px;
  line-height: 1.5;
  max-width: 520px;
  margin: 12px auto 0;
  animation: fadeIn 0.3s var(--ease);
}

.mcp-permission-notice .notice-icon {
  flex-shrink: 0;
  margin-top: 2px;
  stroke: #f59e0b;
}

.mcp-notice-inline {
  max-width: 100%;
  margin: 8px 48px 4px;
}

/* Scroll to bottom button */
.scroll-to-bottom-btn {
  position: absolute;
  bottom: 100px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 10;
  width: 36px;
  height: 36px;
  border-radius: var(--radius-full);
  background: var(--bg-surface);
  color: var(--text-tertiary);
  border: 1px solid var(--border-light);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  transition: all 0.2s ease;
  backdrop-filter: blur(8px);
}
.scroll-to-bottom-btn:hover {
  color: var(--primary);
  border-color: var(--primary-100);
  box-shadow: 0 2px 12px rgba(124, 58, 237, 0.15);
  transform: translateX(-50%) translateY(-2px);
}
.scroll-btn-enter-active,
.scroll-btn-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.scroll-btn-enter-from,
.scroll-btn-leave-to {
  opacity: 0;
  transform: translateX(-50%) translateY(8px);
}

/* Readonly banner */
.readonly-banner {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px 16px;
  background: var(--bg-surface);
  border-top: 1px solid var(--border-default);
  color: var(--text-tertiary);
  font-size: 13px;
  font-weight: 500;
}

/* Enhanced input area */
.input-area-v2 {
  padding: var(--sp-4) var(--sp-8);
  background: var(--bg-base);
}

.input-card {
  max-width: 900px;
  margin: 0 auto;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-md);
  overflow: hidden;
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
}

.input-card:focus-within {
  border-color: var(--primary);
  box-shadow: 0 4px 20px rgba(124, 58, 237, 0.12);
}

.active-agent-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  margin: 8px 12px 0;
  background: var(--primary-50);
  border-radius: var(--radius-full);
  font-size: 12px;
  color: var(--primary);
}

.chip-icon {
  font-size: 14px;
}

.chip-name {
  font-weight: 500;
}

.input-row {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 12px 16px;
}

.message-input-v2 {
  flex: 1;
  padding: 6px 4px;
  border: none;
  font-size: var(--text-base);
  resize: none;
  min-height: 24px;
  max-height: 160px;
  background: transparent;
  font-family: var(--font-sans);
  color: var(--text-primary);
  line-height: var(--leading-normal);
  outline: none;
}

.message-input-v2::placeholder {
  color: var(--text-tertiary);
}

.send-btn-v2 {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-full);
  border: none;
  background: var(--border-default);
  color: var(--text-tertiary);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: all var(--t-fast);
}

.send-btn-v2.has-text {
  background: var(--gradient-primary);
  color: white;
  box-shadow: 0 2px 8px rgba(124, 58, 237, 0.3);
}

.send-btn-v2.has-text:hover {
  transform: scale(1.05);
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.4);
}

.send-btn-v2.stop-mode {
  background: var(--danger);
  color: white;
}

.send-btn-v2.stop-mode:hover {
  background: var(--danger-hover);
}

.send-btn-v2:disabled {
  cursor: not-allowed;
  opacity: 0.5;
  transform: none;
}

@keyframes pulseGlow {
  0%, 100% { opacity: 0.5; transform: scale(1); }
  50% { opacity: 1; transform: scale(1.1); }
}

@keyframes floatIcon {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-6px); }
}

@media (max-width: 767px) {
  .input-area-v2 {
    padding: var(--sp-3);
  }
  .welcome-greeting {
    font-size: 20px;
  }
  .welcome-icon-emoji {
    font-size: 40px;
  }
  .welcome-icon-logo {
    width: 60px;
    height: 60px;
  }
}

@media (min-width: 1280px) {
  .input-area-v2 {
    padding: var(--sp-6) var(--sp-12);
  }
}
</style>
