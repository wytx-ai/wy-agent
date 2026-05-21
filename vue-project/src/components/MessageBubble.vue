<template>
  <div
    class="message-row"
    :class="[
      `${msg.role}-row`,
      { 'highlight-message': isHighlighted }
    ]"
    :data-message-id="msg.messageId || undefined"
    :data-completed="msg.completed ? 'true' : undefined"
  >
    <!-- System notice (MCP permission warning etc.) -->
    <template v-if="msg.role === 'system_notice'">
      <div class="system-notice-container">
        <div class="system-notice-content">
          <svg class="system-notice-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <circle cx="12" cy="12" r="10"></circle>
            <line x1="12" y1="8" x2="12" y2="12"></line>
            <line x1="12" y1="16" x2="12.01" y2="16"></line>
          </svg>
          <span>{{ msg.content }}</span>
        </div>
      </div>
    </template>

    <!-- Normal messages (user / assistant) -->
    <template v-else>
    <!-- Avatar -->
    <div class="msg-avatar" :class="`${msg.role}-avatar`">
      <template v-if="msg.role === 'user'">
        {{ userInitial }}
      </template>
      <template v-else>
        {{ agentIcon }}
      </template>
    </div>

    <!-- Message content -->
    <div class="msg-body" :class="[`${msg.role}-message`]">
      <!-- User message -->
      <template v-if="msg.role === 'user'">
        <!-- Edit mode -->
        <template v-if="isEditing">
          <textarea
            ref="editTextareaRef"
            class="edit-textarea"
            v-model="editContent"
            @keydown.enter.exact.prevent="saveEdit"
            @keydown.escape="cancelEdit"
          ></textarea>
          <div class="edit-actions">
            <button class="edit-btn save-btn" @click="saveEdit">保存并提交</button>
            <button class="edit-btn cancel-btn" @click="cancelEdit">取消</button>
          </div>
        </template>
        <!-- Normal display -->
        <template v-else>
          <div class="message-content" v-if="isHighlighted" v-html="highlightedContent"></div>
          <div class="message-content" v-else>{{ msg.content }}</div>
          <!-- Edit icon on hover -->
          <button
            v-if="canEdit"
            class="edit-icon-btn"
            @click="startEdit"
            title="编辑消息"
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path>
              <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path>
            </svg>
          </button>
        </template>
      </template>

      <!-- Assistant message -->
      <template v-else-if="msg.role === 'assistant'">
        <div class="markdown-content" v-morphdom="renderedContent"></div>

        <!-- Typing indicator during streaming -->
        <div v-if="msg.isStreaming" class="typing-indicator">
          <span></span><span></span><span></span>
        </div>

        <!-- Action bar (copy + feedback) -->
        <div v-if="msg.completed && msg.messageId" class="msg-actions">
          <button class="msg-action-btn copy-btn" @click="copyContent" :title="copied ? '已复制' : '复制'">
            <svg v-if="!copied" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
              <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
            </svg>
            <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M20 6L9 17l-5-5"></path>
            </svg>
          </button>
          <button
            class="msg-action-btn like-btn"
            :class="{ active: feedbackState === 1 }"
            @click="$emit('feedback', msg.messageId, 1)"
            title="点赞"
          >
            <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor">
              <path d="M1 21h4V9H1v12zm22-11c0-1.1-.9-2-2-2h-6.31l.95-4.57.03-.32c0-.41-.17-.79-.44-1.06L14.17 1 7.59 7.59C7.22 7.95 7 8.45 7 9v10c0 1.1.9 2 2 2h9c.83 0 1.54-.5 1.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-2z"/>
            </svg>
          </button>
          <button
            class="msg-action-btn dislike-btn"
            :class="{ active: feedbackState === -1 }"
            @click="$emit('feedback', msg.messageId, -1)"
            title="点踩"
          >
            <svg viewBox="0 0 24 24" width="14" height="14" fill="currentColor">
              <path d="M15 3H6c-.83 0-1.54.5-1.84 1.22l-3.02 7.05c-.09.23-.14.47-.14.73v2c0 1.1.9 2 2 2h6.31l-.95 4.57-.03.32c0 .41.17.79.44 1.06L9.83 23l6.59-6.59c.36-.36.58-.86.58-1.41V5c0-1.1-.9-2-2-2zm4 0v12h4V3h-4z"/>
            </svg>
          </button>
        </div>
      </template>
    </div>
    </template>
  </div>
</template>

<script setup>
import { computed, ref, nextTick } from 'vue'
import { vMorphdom } from '../directives/vMorphdom.js'

const props = defineProps({
  msg: { type: Object, required: true },
  highlightKeyword: { type: String, default: '' },
  feedbackState: { type: Number, default: 0 },
  username: { type: String, default: '' },
  agentIcon: { type: String, default: '🤖' },
  isGenerating: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false }
})

const emit = defineEmits(['feedback', 'edit'])

const copied = ref(false)
let copyTimeoutId = null

// Edit state
const isEditing = ref(false)
const editContent = ref('')
const editTextareaRef = ref(null)

const canEdit = computed(() => {
  return props.msg.role === 'user' && props.msg.messageId && !props.isGenerating && !props.readonly
})

const startEdit = () => {
  editContent.value = props.msg.content
  isEditing.value = true
  nextTick(() => {
    if (editTextareaRef.value) {
      editTextareaRef.value.focus()
      editTextareaRef.value.style.height = 'auto'
      editTextareaRef.value.style.height = editTextareaRef.value.scrollHeight + 'px'
    }
  })
}

const cancelEdit = () => {
  isEditing.value = false
  editContent.value = ''
}

const saveEdit = () => {
  const trimmed = editContent.value.trim()
  if (!trimmed) return
  emit('edit', props.msg.messageId, trimmed)
  isEditing.value = false
  editContent.value = ''
}

const userInitial = computed(() => {
  return props.username ? props.username.charAt(0).toUpperCase() : 'U'
})

const isHighlighted = computed(() => {
  if (!props.highlightKeyword || props.msg.role !== 'user') return false
  return props.msg.content?.toLowerCase().includes(props.highlightKeyword.toLowerCase())
})

const highlightedContent = computed(() => {
  if (!props.highlightKeyword || !props.msg.content) return props.msg.content
  const keyword = props.highlightKeyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const regex = new RegExp(`(${keyword})`, 'gi')
  return props.msg.content.replace(regex, '<mark class="search-highlight">$1</mark>')
})

const renderedContent = computed(() => {
  return props.msg.renderedHtml || props.msg.content || ''
})

const copyContent = async () => {
  try {
    let text = props.msg.content || ''
    // 尝试从消息数组中提取最后一条大模型文本输出
    try {
      const parsed = typeof text === 'string' ? JSON.parse(text) : text
      if (Array.isArray(parsed) && parsed.length > 0) {
        let lastText = ''
        const firstMsg = parsed[0]

        if (firstMsg && typeof firstMsg === 'object' && 'id' in firstMsg && Array.isArray(firstMsg.content)) {
          // AgentScope 原始格式: [{id, role, content: [{type:"text",text:"..."}, {type:"tool_use",...}]}]
          // 从后往前找最后一个包含纯文本的 assistant Msg
          for (let i = parsed.length - 1; i >= 0; i--) {
            const msg = parsed[i]
            if (!msg || msg.role !== 'assistant') continue
            const blocks = Array.isArray(msg.content) ? msg.content : []
            // 跳过只有 tool_use 的消息
            const textBlocks = blocks.filter(b => b && b.type === 'text' && b.text)
            if (textBlocks.length > 0) {
              lastText = textBlocks.map(b => b.text).join('\n')
              break
            }
          }
        } else {
          // 标准格式: [{role:"assistant", content:"...", function_call?:...}, {role:"function",...}]
          for (let i = parsed.length - 1; i >= 0; i--) {
            const m = parsed[i]
            if (m && m.role === 'assistant' && m.content && !m.function_call) {
              lastText = typeof m.content === 'string' ? m.content : JSON.stringify(m.content)
              break
            }
          }
        }

        if (lastText) {
          text = lastText
        }
      }
    } catch (_) {
      // 解析失败，使用原始文本
    }
    await navigator.clipboard.writeText(text)
    copied.value = true
    clearTimeout(copyTimeoutId)
    copyTimeoutId = setTimeout(() => { copied.value = false }, 2000)
  } catch (e) {
    console.error('Copy failed:', e)
  }
}
</script>

<style scoped>
.message-row {
  display: flex;
  gap: 12px;
  margin: var(--sp-5) 0;
  max-width: 100%;
  animation: fadeIn 0.25s var(--ease);
}

.user-row {
  flex-direction: row-reverse;
}

.msg-avatar {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-full);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 14px;
  font-weight: 600;
  margin-top: 2px;
}

.user-avatar {
  background: var(--gradient-primary);
  color: white;
  font-size: 14px;
}

.assistant-avatar {
  background: var(--bg-muted);
  border: 1px solid var(--border-default);
  font-size: 18px;
}

.msg-body {
  min-width: 0;
}

.msg-body.user-message {
  margin-left: auto;
  background: var(--gradient-primary);
  color: var(--text-inverse);
  padding: var(--sp-3) var(--sp-5);
  border-radius: var(--radius-lg) var(--radius-lg) var(--radius-sm) var(--radius-lg);
  font-size: var(--text-base);
  line-height: var(--leading-relaxed);
  max-width: 75%;
  box-shadow: var(--shadow-sm);
}

.msg-body.user-message .message-content {
  white-space: pre-wrap;
  word-break: break-word;
}

/* 用户消息气泡内选中文字：白字 + 半透明白底，避免全局 ::selection 紫色覆盖 */
.msg-body.user-message ::selection {
  background: rgba(255, 255, 255, 0.3);
  color: #ffffff;
}

.msg-body.assistant-message {
  background: var(--bg-surface);
  color: var(--text-primary);
  padding: var(--sp-5) var(--sp-6);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  border: 1px solid var(--border-light);
  line-height: var(--leading-relaxed);
  width: 100%;
  max-width: calc(100% - 48px);
}

/* Action bar */
.msg-actions {
  display: flex;
  gap: 4px;
  margin-top: var(--sp-3);
  padding-top: var(--sp-3);
  border-top: 1px solid var(--border-light);
}

.msg-action-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px 8px;
  border: 1px solid var(--border-default);
  background: var(--bg-surface);
  color: var(--text-tertiary);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--t-fast);
  font-size: var(--text-sm);
}

.msg-action-btn:hover {
  background: var(--bg-muted);
  color: var(--text-secondary);
}

.msg-action-btn.active {
  background: var(--primary);
  border-color: var(--primary);
  color: var(--text-inverse);
}

.like-btn.active {
  background: var(--success);
  border-color: var(--success);
}

.dislike-btn.active {
  background: var(--danger);
  border-color: var(--danger);
}

.copy-btn:hover {
  color: var(--primary);
  border-color: var(--primary-100);
}

/* Highlight */
.highlight-message .msg-body {
  background: var(--warning-light) !important;
  border: 2px solid var(--warning) !important;
  box-shadow: 0 0 12px rgba(245, 158, 11, 0.2);
}

@media (max-width: 767px) {
  .msg-body.user-message {
    max-width: 90%;
    padding: var(--sp-3) var(--sp-4);
  }
  .msg-body.assistant-message {
    padding: var(--sp-4) var(--sp-5);
    max-width: 100%;
  }
  .msg-avatar {
    width: 30px;
    height: 30px;
    font-size: 12px;
  }
  .assistant-avatar {
    font-size: 16px;
  }
}

/* Edit icon */
.msg-body.user-message {
  position: relative;
}

.edit-icon-btn {
  position: absolute;
  bottom: -28px;
  right: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: 1px solid var(--border-default);
  background: var(--bg-surface);
  color: var(--text-tertiary);
  border-radius: var(--radius-sm);
  cursor: pointer;
  opacity: 0;
  transition: opacity var(--t-fast), color var(--t-fast), background var(--t-fast);
}

.message-row:hover .edit-icon-btn {
  opacity: 1;
}

.edit-icon-btn:hover {
  background: var(--bg-muted);
  color: var(--primary);
  border-color: var(--primary-100);
}

/* Edit mode */
.edit-textarea {
  width: 100%;
  min-height: 60px;
  max-height: 200px;
  padding: var(--sp-2);
  border: none;
  background: transparent;
  color: var(--text-inverse);
  font-size: var(--text-base);
  font-family: var(--font-sans);
  line-height: var(--leading-relaxed);
  resize: vertical;
  outline: none;
}

.edit-actions {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: var(--sp-2);
}

.edit-btn {
  padding: 4px 14px;
  border-radius: var(--radius-sm);
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  border: none;
  transition: all var(--t-fast);
}

.save-btn {
  background: rgba(255,255,255,0.2);
  color: var(--text-inverse);
}
.save-btn:hover {
  background: rgba(255,255,255,0.35);
}

.cancel-btn {
  background: transparent;
  color: var(--text-inverse);
  opacity: 0.7;
}
.cancel-btn:hover {
  opacity: 1;
}
/* System notice */
.system_notice-row {
  justify-content: center;
}

.system-notice-container {
  width: 100%;
  display: flex;
  justify-content: center;
}

.system-notice-content {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: var(--warning-light, #fef3c7);
  border: 1px solid var(--warning, #f59e0b);
  border-radius: var(--radius-md, 8px);
  color: var(--warning-dark, #92400e);
  font-size: var(--text-sm, 13px);
  line-height: 1.4;
}

.system-notice-icon {
  flex-shrink: 0;
  stroke: var(--warning, #f59e0b);
}

</style>
