<template>
  <div class="sidebar" :class="{ 'sidebar-open': isOpen }">
    <!-- Header: logo + title -->
    <div class="sidebar-header">
      <img src="/wy-agent-logo.svg" :alt="TEXTS.app.brand" class="sidebar-logo">
      <span class="sidebar-brand">{{ TEXTS.app.title }}</span>
    </div>

    <!-- Action buttons -->
    <div v-if="readonly" class="sidebar-actions">
      <div style="text-align:center;font-size:12px;color:var(--sidebar-text);opacity:0.7;padding:4px 0;">
        查看用户：{{ username }}
      </div>
    </div>
    <div v-else class="sidebar-actions">
      <button class="sidebar-btn sidebar-btn-primary" @click="$emit('new-conversation')">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
          <path d="M12 5v14M5 12h14"></path>
        </svg>
        新对话
      </button>
      <router-link to="/marketplace" class="sidebar-btn sidebar-btn-ghost">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <rect x="3" y="3" width="7" height="7" rx="1.5"></rect>
          <rect x="14" y="3" width="7" height="7" rx="1.5"></rect>
          <rect x="3" y="14" width="7" height="7" rx="1.5"></rect>
          <rect x="14" y="14" width="7" height="7" rx="1.5"></rect>
        </svg>
        {{ TEXTS.marketplace.backToMarketplace }}
      </router-link>
    </div>

    <!-- Search -->
    <div class="sidebar-search">
      <div class="sidebar-search-inner">
        <svg class="sidebar-search-icon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="8"></circle>
          <path d="M21 21l-4.35-4.35"></path>
        </svg>
        <input
          type="text"
          v-model="localSearchQuery"
          @input="$emit('search', localSearchQuery)"
          placeholder="搜索对话..."
          class="sidebar-search-input"
        />
        <button v-if="localSearchQuery" @click="clearSearch" class="sidebar-search-clear">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
            <path d="M18 6L6 18M6 6l12 12"></path>
          </svg>
        </button>
      </div>
    </div>

    <!-- Conversation list -->
    <div class="sidebar-conversations">
      <template v-if="!localSearchQuery">
        <template v-for="group in groupedConversations" :key="group.label">
          <div class="sidebar-group-label">{{ group.label }}</div>
          <div
            v-for="conv in group.conversations"
            :key="conv.id"
            class="sidebar-conv"
            :class="{ active: conv.id === currentConversationId }"
            @click="$emit('select-conversation', conv)"
          >
            <span class="sidebar-conv-icon">{{ conv.agent_icon || '💬' }}</span>
            <div class="sidebar-conv-body">
              <div class="sidebar-conv-title">{{ conv.title }}</div>
              <div class="sidebar-conv-agent">{{ conv.agent_name || '智能体' }}</div>
            </div>
            <button v-if="!readonly" class="sidebar-conv-delete" @click.stop="$emit('delete-conversation', conv.id)" title="删除">
              <svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.5">
                <path d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
              </svg>
            </button>
          </div>
        </template>
      </template>

      <!-- Search results -->
      <template v-else>
        <div
          v-for="conv in agentFilteredSearchResults"
          :key="conv.id"
          class="sidebar-conv"
          :class="{ active: conv.id === currentConversationId }"
          @click="$emit('select-conversation', conv)"
        >
          <span class="sidebar-conv-icon">{{ conv.agent_icon || '💬' }}</span>
          <div class="sidebar-conv-body">
            <div class="sidebar-conv-title">{{ conv.title }}</div>
            <div class="sidebar-conv-agent">{{ conv.agent_name || '智能体' }}</div>
          </div>
          <button v-if="!readonly" class="sidebar-conv-delete" @click.stop="$emit('delete-conversation', conv.id)" title="删除">
            <svg width="14" height="14" fill="none" stroke="currentColor" viewBox="0 0 24 24" stroke-width="1.5">
              <path d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
            </svg>
          </button>
        </div>
      </template>

      <!-- Empty state -->
      <div v-if="!isLoading && displayedConversations.length === 0 && !localSearchQuery" class="sidebar-empty">
        暂无对话
      </div>

      <!-- Skeleton loaders -->
      <template v-if="isLoading">
        <div v-for="n in 4" :key="`skel-${n}`" class="sidebar-conv" style="pointer-events: none;">
          <div class="skeleton" style="width:28px;height:28px;border-radius:8px;flex-shrink:0;"></div>
          <div style="flex:1;display:flex;flex-direction:column;gap:6px;">
            <div class="skeleton" style="width:75%;height:12px;border-radius:4px;"></div>
            <div class="skeleton" style="width:45%;height:10px;border-radius:4px;"></div>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { TEXTS } from '../constants/texts'

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  conversations: { type: Array, default: () => [] },
  searchResults: { type: Array, default: () => [] },
  currentConversationId: { type: [Number, String, null], default: null },
  currentAgentId: { type: [Number, String, null], default: null },
  currentAgentName: { type: String, default: '' },
  username: { type: String, default: '' },
  isLoading: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false }
})

const emit = defineEmits([
  'new-conversation', 'select-conversation', 'delete-conversation',
  'search', 'clear-search', 'sign-out'
])

const localSearchQuery = ref('')

const agentFilteredConversations = computed(() => props.conversations)
const agentFilteredSearchResults = computed(() => props.searchResults)

const displayedConversations = computed(() => {
  return localSearchQuery.value ? agentFilteredSearchResults.value : agentFilteredConversations.value
})

const groupedConversations = computed(() => {
  const convs = agentFilteredConversations.value
  if (!convs.length) return []

  const now = new Date()
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate())
  const yesterday = new Date(today.getTime() - 86400000)
  const weekAgo = new Date(today.getTime() - 7 * 86400000)

  const groups = {
    today: { label: '今天', conversations: [] },
    yesterday: { label: '昨天', conversations: [] },
    thisWeek: { label: '本周', conversations: [] },
    earlier: { label: '更早', conversations: [] }
  }

  for (const conv of convs) {
    const d = conv.created_at ? new Date(conv.created_at) : new Date(0)
    if (d >= today) groups.today.conversations.push(conv)
    else if (d >= yesterday) groups.yesterday.conversations.push(conv)
    else if (d >= weekAgo) groups.thisWeek.conversations.push(conv)
    else groups.earlier.conversations.push(conv)
  }

  return Object.values(groups).filter(g => g.conversations.length > 0)
})

const clearSearch = () => {
  localSearchQuery.value = ''
  emit('clear-search')
}
</script>

<style scoped>
/* ── Sidebar header ── */
.sidebar-header {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 36px 20px 16px;
}

.sidebar-logo {
  height: 46px;
  width: auto;
}

.sidebar-brand {
  font-size: 13px;
  font-weight: 600;
  color: var(--sidebar-text-bright);
  letter-spacing: 0.02em;
  opacity: 0.85;
}

/* ── Action buttons ── */
.sidebar-actions {
  padding: 0 12px 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sidebar-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  width: 100%;
  padding: 9px 0;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  font-family: var(--font-sans);
  cursor: pointer;
  transition: all 0.15s ease;
  text-decoration: none;
  border: none;
}

.sidebar-btn-primary {
  background: rgba(124, 58, 237, 0.85);
  color: #fff;
}

.sidebar-btn-primary:hover {
  background: rgba(124, 58, 237, 1);
  box-shadow: 0 2px 12px rgba(124, 58, 237, 0.25);
}

.sidebar-btn-ghost {
  background: transparent;
  color: var(--sidebar-text);
  border: 1px solid var(--sidebar-border);
}

.sidebar-btn-ghost:hover {
  background: var(--sidebar-hover);
  color: var(--sidebar-text-bright);
  border-color: rgba(124, 58, 237, 0.4);
}

/* ── Search ── */
.sidebar-search {
  padding: 0 12px 8px;
}

.sidebar-search-inner {
  position: relative;
  display: flex;
  align-items: center;
}

.sidebar-search-icon {
  position: absolute;
  left: 10px;
  color: var(--sidebar-text);
  pointer-events: none;
  opacity: 0.6;
}

.sidebar-search-input {
  width: 100%;
  padding: 7px 30px 7px 32px;
  background: var(--sidebar-hover);
  border: 1px solid transparent;
  border-radius: 8px;
  font-size: 12px;
  color: var(--sidebar-text-bright);
  font-family: var(--font-sans);
  outline: none;
  transition: all 0.15s ease;
}

.sidebar-search-input::placeholder {
  color: var(--sidebar-text);
  opacity: 0.5;
}

.sidebar-search-input:focus {
  border-color: rgba(124, 58, 237, 0.5);
  background: var(--sidebar-active);
}

.sidebar-search-clear {
  position: absolute;
  right: 6px;
  background: none;
  border: none;
  color: var(--sidebar-text);
  cursor: pointer;
  padding: 3px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  opacity: 0.5;
  transition: opacity 0.15s;
}

.sidebar-search-clear:hover {
  opacity: 1;
}

/* ── Conversation list ── */
.sidebar-conversations {
  flex: 1;
  overflow-y: auto;
  padding: 4px 8px;
}

.sidebar-group-label {
  padding: 10px 12px 4px;
  font-size: 11px;
  font-weight: 600;
  color: var(--sidebar-text);
  opacity: 0.5;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

/* ── Conversation item ── */
.sidebar-conv {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  margin: 1px 0;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.12s ease;
  position: relative;
}

.sidebar-conv:hover {
  background: var(--sidebar-hover);
}

.sidebar-conv.active {
  background: var(--sidebar-active);
}

.sidebar-conv.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--primary);
}

.sidebar-conv-icon {
  font-size: 18px;
  line-height: 1;
  flex-shrink: 0;
  margin-top: 1px;
}

.sidebar-conv-body {
  flex: 1;
  min-width: 0;
}

.sidebar-conv-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--sidebar-text-bright);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.4;
}

.sidebar-conv-agent {
  font-size: 11px;
  color: #8b8fa3;
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-conv-delete {
  opacity: 0;
  background: none;
  border: none;
  color: var(--sidebar-text);
  cursor: pointer;
  padding: 3px;
  border-radius: 5px;
  flex-shrink: 0;
  margin-top: 1px;
  transition: all 0.12s ease;
  display: flex;
  align-items: center;
}

.sidebar-conv:hover .sidebar-conv-delete {
  opacity: 0.5;
}

.sidebar-conv-delete:hover {
  opacity: 1 !important;
  color: var(--danger);
  background: rgba(239, 68, 68, 0.12);
}

/* ── Empty state ── */
.sidebar-empty {
  text-align: center;
  padding: 40px 16px;
  color: var(--sidebar-text);
  font-size: 13px;
  opacity: 0.5;
}
</style>
