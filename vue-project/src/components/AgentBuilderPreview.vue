<template>
  <div class="preview-panel">
    <h3 class="preview-title">预览</h3>

    <!-- Card preview -->
    <div class="preview-card">
      <div class="preview-card-top">
        <div class="preview-card-icon-wrap">
          <span class="preview-card-icon">{{ form.icon || '🤖' }}</span>
        </div>
      </div>
      <div class="preview-card-body">
        <h3 class="preview-card-name">{{ form.name || '智能体名称' }}</h3>
        <p class="preview-card-desc">{{ form.description || '智能对话助手' }}</p>
      </div>
      <div class="preview-card-tags">
        <span v-for="server in selectedMcpServers" :key="'mcp-'+server.id" class="preview-tag tag-mcp">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
            <rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect>
            <rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect>
            <circle cx="7" cy="6" r="1" fill="currentColor" stroke="none"></circle>
            <circle cx="7" cy="18" r="1" fill="currentColor" stroke="none"></circle>
          </svg>
          {{ server.name }}
          <span v-if="server.toolInfo" class="tag-tool-count">{{ server.toolInfo }}</span>
        </span>
        <span v-for="skill in selectedSkills" :key="'skill-'+skill.id" class="preview-tag tag-skill">
          <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
          </svg>
          {{ skill.name }}
        </span>
      </div>
    </div>

    <!-- Prompt preview -->
    <div v-if="promptPreviewText" class="prompt-preview-section">
      <h4 class="prompt-preview-label">提示词摘要</h4>
      <div class="prompt-preview-text">{{ promptPreviewText }}</div>
    </div>

    <!-- Inline test chat -->
    <div class="test-chat-section">
      <div class="test-chat-header">
        <h4 class="test-chat-title">测试对话</h4>
        <button v-if="testMessages.length > 0" class="test-chat-clear-btn" @click="clearTestMessages" title="清除对话">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
          </svg>
          清除
        </button>
      </div>
      <div class="test-chat-messages" ref="chatContainerRef">
        <div v-if="testMessages.length === 0" class="test-chat-placeholder">
          发送消息测试当前配置
        </div>
        <div
          v-for="msg in testMessages"
          :key="msg.id"
          class="test-msg"
          :class="msg.role"
        >
          <div class="test-msg-avatar">
            {{ msg.role === 'user' ? 'U' : (form.icon || '🤖') }}
          </div>
          <div class="test-msg-content">
            <div v-if="msg.role === 'assistant' && msg.isStreaming && !msg.content" class="test-msg-thinking">
              <span class="thinking-dot"></span>
              <span class="thinking-dot"></span>
              <span class="thinking-dot"></span>
            </div>
            <div v-else-if="msg.role === 'assistant'" class="test-msg-text" v-html="msg.renderedHtml || msg.content"></div>
            <div v-else class="test-msg-text">{{ msg.content }}</div>
          </div>
        </div>
      </div>
      <div class="test-chat-input-area">
        <div v-if="isGenerating" class="test-chat-stop-wrap">
          <button class="test-chat-stop-btn" @click="stopGeneration">
            <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor">
              <rect x="4" y="4" width="16" height="16" rx="2"></rect>
            </svg>
            停止
          </button>
        </div>
        <div class="test-chat-input-row">
          <textarea
            v-model="testInput"
            class="test-chat-input"
            placeholder="输入测试消息..."
            rows="1"
            :disabled="isGenerating"
            @keydown="handleInputKeydown"
            @input="autoResizeInput"
            ref="inputRef"
          ></textarea>
          <button
            class="test-chat-send-btn"
            :disabled="!testInput.trim() || isGenerating"
            @click="sendTestMessage"
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <line x1="22" y1="2" x2="11" y2="13"></line>
              <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
            </svg>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useChatStore } from '../stores/chat'

const props = defineProps({
  form: { type: Object, required: true },
  customContent: { type: String, default: '' },
  availableMcpServers: { type: Array, default: () => [] },
  availableSkills: { type: Array, default: () => [] },
  agentId: { type: [Number, String], default: null }
})

const authStore = useAuthStore()
const chatStore = useChatStore()
const chatContainerRef = ref(null)
const inputRef = ref(null)
const testInput = ref('')
const testMessages = ref([])
const isGenerating = ref(false)
let msgIdCounter = 1
let abortController = null

const selectedMcpServers = computed(() => {
  const mcpEntries = props.form.mcp_servers || []
  const selectedIds = mcpEntries.map(e => e.id)
  return props.availableMcpServers
    .filter(s => selectedIds.includes(s.id))
    .map(s => {
      const entry = mcpEntries.find(e => e.id === s.id)
      let toolInfo = ''
      if (entry && entry.enabled_tools && Array.isArray(entry.enabled_tools)) {
        toolInfo = `${entry.enabled_tools.length} 工具`
      }
      return { ...s, toolInfo }
    })
})

const selectedSkills = computed(() =>
  props.availableSkills.filter(s => (props.form.skill_ids || []).includes(s.id))
)

const promptPreviewText = computed(() => {
  if (props.customContent) {
    const text = props.customContent
    return text.length > 150 ? text.substring(0, 150) + '...' : text
  }
  return ''
})

// Build system_message from current form configuration (not from DB)
const buildSystemMessage = () => {
  if (props.customContent?.trim()) {
    return props.customContent
  }
  return null
}

const scrollToBottom = () => {
  nextTick(() => {
    if (chatContainerRef.value) {
      chatContainerRef.value.scrollTop = chatContainerRef.value.scrollHeight
    }
  })
}

const clearTestMessages = () => {
  testMessages.value = []
  msgIdCounter = 1
}

const handleInputKeydown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    sendTestMessage()
  }
}

const autoResizeInput = () => {
  if (!inputRef.value) return
  inputRef.value.style.height = 'auto'
  inputRef.value.style.height = Math.min(inputRef.value.scrollHeight, 100) + 'px'
}

const stopGeneration = () => {
  if (abortController) {
    abortController.abort()
    abortController = null
  }
  isGenerating.value = false
  // Mark streaming message as completed
  const streamingMsg = testMessages.value.find(m => m.isStreaming)
  if (streamingMsg) {
    streamingMsg.isStreaming = false
    if (!streamingMsg.content) {
      streamingMsg.content = '[已停止]'
      streamingMsg.renderedHtml = '<span style="color: var(--text-tertiary); font-style: italic;">[已停止]</span>'
    }
  }
}

const sendTestMessage = async () => {
  const message = testInput.value.trim()
  if (!message || isGenerating.value) return

  testInput.value = ''
  if (inputRef.value) {
    inputRef.value.style.height = 'auto'
  }

  // Add user message
  testMessages.value.push({
    id: msgIdCounter++,
    role: 'user',
    content: message,
    isStreaming: false
  })

  // Add assistant placeholder
  const assistantMsgId = msgIdCounter++
  testMessages.value.push({
    id: assistantMsgId,
    role: 'assistant',
    content: '',
    renderedHtml: '',
    isStreaming: true
  })
  scrollToBottom()

  // Build history from previous messages (simplified: only user/assistant text)
  const history = testMessages.value
    .filter(m => m.id !== assistantMsgId)
    .map(m => ({ role: m.role, content: m.content }))

  // Build request payload from current form config
  const mcp_server_ids = (props.form.mcp_servers || []).map(e => e.id)
  const skill_ids = props.form.skill_ids || []
  const system_message = buildSystemMessage()

  abortController = new AbortController()
  isGenerating.value = true

  try {
    const response = await fetch('/agent/test-chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${authStore.token}`
      },
      body: JSON.stringify({
        message,
        system_message,
        mcp_server_ids,
        skill_ids,
        history
      }),
      signal: abortController.signal
    })

    if (!response.ok) {
      const errData = await response.json().catch(() => ({}))
      throw new Error(errData.detail || `HTTP ${response.status}`)
    }

    // Handle SSE stream
    if (response.body) {
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      const agentscopeMsgMap = new Map()

      const updateAssistant = (content) => {
        const msg = testMessages.value.find(m => m.id === assistantMsgId)
        if (!msg) return
        const html = chatStore.processAndRenderContent(content)
        msg.content = typeof content === 'string' ? content : JSON.stringify(content)
        msg.renderedHtml = html
        scrollToBottom()
      }

      try {
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop()

          for (const line of lines) {
            if (!line.trim() || !line.startsWith('data: ')) continue
            try {
              const jsonStr = line.slice(6).trim()
              if (jsonStr === '[DONE]') continue
              const data = JSON.parse(jsonStr)

              if (data.type === 'agent_msg') {
                const msg = data.msg
                if (msg?.id) {
                  agentscopeMsgMap.set(msg.id, msg)
                  const msgsArray = Array.from(agentscopeMsgMap.values())
                  const renderMessages = chatStore.convertAgentscopeMsgsToMessageArray(msgsArray)
                  updateAssistant(renderMessages)
                }
                continue
              }

              if (data.type === 'assistant_content') {
                if (data.content?.id) {
                  agentscopeMsgMap.set(data.content.id, data.content)
                  const msgsArray = Array.from(agentscopeMsgMap.values())
                  const renderMessages = chatStore.convertAgentscopeMsgsToMessageArray(msgsArray)
                  updateAssistant(renderMessages)
                } else if (data.content) {
                  updateAssistant(data.content)
                }
                continue
              }

              if (data.type === 'done' || data.type === 'stopped') continue
              if (data.type === 'error') {
                updateAssistant(`[错误] ${data.message || '未知错误'}`)
                continue
              }
            } catch (e) {
              // skip parse errors
            }
          }
        }
      } catch (e) {
        if (e.name !== 'AbortError') console.error('test-chat SSE error:', e)
      }
    }
  } catch (e) {
    if (e.name !== 'AbortError') {
      const msg = testMessages.value.find(m => m.id === assistantMsgId)
      if (msg) {
        msg.content = `[错误] ${e.message}`
        msg.renderedHtml = `<span style="color: var(--danger);">[错误] ${e.message}</span>`
      }
    }
  } finally {
    isGenerating.value = false
    abortController = null
    const msg = testMessages.value.find(m => m.id === assistantMsgId)
    if (msg) msg.isStreaming = false
    scrollToBottom()
  }
}
</script>

<style scoped>
.preview-panel {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.preview-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-light);
}

/* Card preview */
.preview-card {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  position: relative;
  overflow: hidden;
}

.preview-card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 3px;
  background: var(--gradient-primary);
}

.preview-card-top {
  display: flex;
  align-items: flex-start;
}

.preview-card-icon-wrap {
  width: 52px;
  height: 52px;
  background: var(--bg-muted);
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28px;
}

.preview-card-body {
  flex: 1;
}

.preview-card-name {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}

.preview-card-desc {
  font-size: 13px;
  color: var(--text-tertiary);
  line-height: 1.5;
}

.preview-card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.preview-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border-radius: var(--radius-full);
  font-size: 11px;
  font-weight: 500;
}

.tag-mcp {
  background: rgba(59, 130, 246, 0.08);
  color: var(--accent);
  border: 1px solid rgba(59, 130, 246, 0.15);
}

.tag-tool-count {
  font-size: 10px;
  opacity: 0.7;
  margin-left: 2px;
}

.tag-skill {
  background: rgba(16, 185, 129, 0.08);
  color: var(--success);
  border: 1px solid rgba(16, 185, 129, 0.15);
}

/* Prompt preview */
.prompt-preview-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.prompt-preview-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-secondary);
}

.prompt-preview-text {
  font-size: 13px;
  color: var(--text-tertiary);
  line-height: 1.5;
  padding: 12px;
  background: var(--bg-muted);
  border-radius: var(--radius-md);
  white-space: pre-wrap;
  word-break: break-all;
}

/* Test chat section */
.test-chat-section {
  display: flex;
  flex-direction: column;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  overflow: hidden;
  background: var(--bg-surface);
}

.test-chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  border-bottom: 1px solid var(--border-light);
  background: var(--bg-muted);
}

.test-chat-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.test-chat-clear-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  background: transparent;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);
  font-size: 11px;
  color: var(--text-tertiary);
  cursor: pointer;
  transition: all var(--t-fast);
  font-family: var(--font-sans);
}

.test-chat-clear-btn:hover {
  color: var(--danger);
  border-color: var(--danger);
  background: var(--danger-light);
}

.test-chat-messages {
  min-height: 200px;
  max-height: 400px;
  overflow-y: auto;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.test-chat-placeholder {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  font-size: 13px;
  min-height: 180px;
}

/* Messages */
.test-msg {
  display: flex;
  gap: 8px;
  align-items: flex-start;
}

.test-msg.user {
  flex-direction: row-reverse;
}

.test-msg-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  flex-shrink: 0;
}

.test-msg.user .test-msg-avatar {
  background: var(--gradient-primary);
  color: white;
  font-size: 11px;
  font-weight: 600;
}

.test-msg.assistant .test-msg-avatar {
  background: var(--bg-muted);
}

.test-msg-content {
  max-width: 85%;
  padding: 8px 12px;
  border-radius: var(--radius-md);
  font-size: 13px;
  line-height: 1.6;
  word-break: break-word;
}

.test-msg.user .test-msg-content {
  background: var(--gradient-primary);
  color: white;
  border-bottom-right-radius: 4px;
}

.test-msg.user .test-msg-content ::selection {
  background: rgba(255, 255, 255, 0.3);
  color: #ffffff;
}

.test-msg.assistant .test-msg-content {
  background: var(--bg-muted);
  color: var(--text-primary);
  border-bottom-left-radius: 4px;
}

.test-msg-text {
  white-space: pre-wrap;
}

.test-msg-text :deep(p) {
  margin: 0 0 0.5em;
}

.test-msg-text :deep(p:last-child) {
  margin-bottom: 0;
}

.test-msg-text :deep(pre) {
  background: rgba(0,0,0,0.06);
  padding: 8px;
  border-radius: 4px;
  overflow-x: auto;
  font-size: 12px;
  margin: 4px 0;
}

.test-msg-text :deep(code) {
  font-size: 12px;
  background: rgba(0,0,0,0.04);
  padding: 1px 4px;
  border-radius: 3px;
}

/* Thinking animation */
.test-msg-thinking {
  display: flex;
  gap: 4px;
  padding: 4px 0;
}

.thinking-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--text-tertiary);
  animation: thinking 1.2s ease-in-out infinite;
}

.thinking-dot:nth-child(2) { animation-delay: 0.2s; }
.thinking-dot:nth-child(3) { animation-delay: 0.4s; }

@keyframes thinking {
  0%, 80%, 100% { opacity: 0.3; transform: scale(0.8); }
  40% { opacity: 1; transform: scale(1); }
}

/* Input area */
.test-chat-input-area {
  border-top: 1px solid var(--border-light);
  padding: 8px 12px;
}

.test-chat-stop-wrap {
  display: flex;
  justify-content: center;
  margin-bottom: 8px;
}

.test-chat-stop-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 14px;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);
  font-size: 12px;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all var(--t-fast);
  font-family: var(--font-sans);
}

.test-chat-stop-btn:hover {
  border-color: var(--danger);
  color: var(--danger);
  background: var(--danger-light);
}

.test-chat-input-row {
  display: flex;
  align-items: flex-end;
  gap: 8px;
}

.test-chat-input {
  flex: 1;
  padding: 8px 12px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  font-size: 13px;
  resize: none;
  background: var(--bg-base);
  color: var(--text-primary);
  outline: none;
  transition: border-color var(--t-fast);
  font-family: var(--font-sans);
  min-height: 36px;
  max-height: 100px;
  line-height: 1.4;
}

.test-chat-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.08);
}

.test-chat-input::placeholder {
  color: var(--text-tertiary);
}

.test-chat-send-btn {
  width: 36px;
  height: 36px;
  border: none;
  background: var(--gradient-primary);
  color: white;
  border-radius: var(--radius-md);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--t-fast);
  flex-shrink: 0;
}

.test-chat-send-btn:hover:not(:disabled) {
  opacity: 0.9;
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(124, 58, 237, 0.3);
}

.test-chat-send-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>
