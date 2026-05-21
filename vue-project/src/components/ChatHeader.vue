<template>
  <div class="chat-header">
    <button class="sidebar-toggle-btn" @click="$emit('toggle-sidebar')" aria-label="Toggle sidebar">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <line x1="3" y1="6" x2="21" y2="6"></line>
        <line x1="3" y1="12" x2="21" y2="12"></line>
        <line x1="3" y1="18" x2="21" y2="18"></line>
      </svg>
    </button>
    <div class="chat-header-left">
      <!-- Readonly: static agent name -->
      <template v-if="readonly">
        <div class="agent-switcher" style="cursor:default;">
          <span class="switcher-icon">{{ currentAgent?.icon || defaultAgent?.icon || '🤖' }}</span>
          <span class="switcher-name">{{ currentAgent?.name || defaultAgent?.name || '' }}</span>
          <span class="readonly-badge">只读</span>
        </div>
      </template>
      <!-- Normal: agent switcher -->
      <template v-else>
      <div class="agent-switcher" @click.stop="toggleDropdown" ref="switcherRef">
        <span class="switcher-icon">{{ currentAgent?.icon || defaultAgent?.icon || '🤖' }}</span>
        <span class="switcher-name">{{ currentAgent?.name || defaultAgent?.name || '选择智能体' }}</span>
        <svg class="switcher-arrow" :class="{ open: showDropdown }" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <polyline points="6 9 12 15 18 9"></polyline>
        </svg>
        <!-- Dropdown -->
        <div v-if="showDropdown" class="agent-dropdown">
          <div class="agent-dropdown-search">
            <input
              type="text"
              v-model="searchQuery"
              placeholder="搜索智能体..."
              class="agent-search-input"
              @click.stop
            />
          </div>
          <div class="agent-dropdown-list">
            <div
              v-for="agent in filteredAgents"
              :key="agent.id"
              class="agent-dropdown-item"
              :class="{ active: agent.id === (currentAgent?.id || defaultAgent?.id) }"
              @click.stop="selectAgent(agent)"
            >
              <span class="dropdown-agent-icon">{{ agent.icon || '🤖' }}</span>
              <div class="dropdown-agent-info">
                <span class="dropdown-agent-name">{{ agent.name }}</span>
                <span v-if="agent.description" class="dropdown-agent-desc">{{ agent.description }}</span>
              </div>
              <svg v-if="agent.id === (currentAgent?.id || defaultAgent?.id)" class="dropdown-check" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="20 6 9 17 4 12"></polyline>
              </svg>
            </div>
            <div v-if="filteredAgents.length === 0" class="agent-dropdown-empty">
              没有找到匹配的智能体
            </div>
          </div>
        </div>
      </div>
      </template>
    </div>
    <div class="chat-header-actions">
      <!-- Readonly: back to monitor button -->
      <button v-if="readonly" class="back-to-monitor-btn" @click="router.push({ name: 'AdminMonitor' })">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M19 12H5M12 19l-7-7 7-7"></path>
        </svg>
        返回监控
      </button>
      <template v-else>
      <div class="admin-avatar-wrap" @click.stop="showUserMenu = !showUserMenu" ref="userMenuRef">
        <span class="admin-avatar">{{ username ? username.charAt(0).toUpperCase() : 'U' }}</span>
        <span class="admin-avatar-name">{{ username }}</span>
        <svg class="admin-avatar-arrow" :class="{ open: showUserMenu }" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"></polyline></svg>
        <div v-if="showUserMenu" class="admin-dropdown">
          <!-- Admin items -->
          <template v-if="isAdmin">
            <div class="admin-dropdown-item" @click="openAdmin('users')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
              用户管理
            </div>
            <div class="admin-dropdown-item" @click="openAdmin('mcp')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect><rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect><line x1="6" y1="6" x2="6.01" y2="6"></line><line x1="6" y1="18" x2="6.01" y2="18"></line></svg>
              MCP 管理
            </div>
            <div class="admin-dropdown-item" @click="openAdmin('agents')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a4 4 0 0 1 4 4v2a4 4 0 0 1-8 0V6a4 4 0 0 1 4-4z"></path><path d="M6 21v-2a6 6 0 0 1 12 0v2"></path><circle cx="12" cy="6" r="1"></circle></svg>
              智能体管理
            </div>
            <div class="admin-dropdown-item" @click="openAdmin('skills')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>
              技能管理
            </div>
            <div class="admin-dropdown-item" @click="openAdmin('config')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
              Agent 配置
            </div>
            <div class="admin-dropdown-item" @click="openAdmin('monitor')">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg>
              运营监控
            </div>
            <div class="admin-dropdown-divider"></div>
          </template>
          <div class="admin-dropdown-item admin-dropdown-danger" @click="$emit('sign-out')">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
            退出登录
          </div>
        </div>
      </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'

const props = defineProps({
  title: { type: String, default: '' },
  currentAgent: { type: Object, default: null },
  defaultAgent: { type: Object, default: null },
  agents: { type: Array, default: () => [] },
  isAdmin: { type: Boolean, default: false },
  username: { type: String, default: '' },
  readonly: { type: Boolean, default: false }
})

const emit = defineEmits(['toggle-sidebar', 'switch-agent', 'sign-out', 'open-admin'])
const router = useRouter()

const openAdmin = (tab) => {
  showUserMenu.value = false
  if (tab === 'monitor') {
    router.push({ name: 'AdminMonitor' })
    return
  }
  emit('open-admin', tab)
}

const showDropdown = ref(false)
const searchQuery = ref('')
const switcherRef = ref(null)
const showUserMenu = ref(false)
const userMenuRef = ref(null)

const filteredAgents = computed(() => {
  if (!searchQuery.value.trim()) return props.agents
  const q = searchQuery.value.toLowerCase()
  return props.agents.filter(a =>
    a.name.toLowerCase().includes(q) ||
    (a.description && a.description.toLowerCase().includes(q))
  )
})

const toggleDropdown = () => {
  showDropdown.value = !showDropdown.value
  if (showDropdown.value) searchQuery.value = ''
}

const selectAgent = (agent) => {
  showDropdown.value = false
  searchQuery.value = ''
  emit('switch-agent', agent)
}

const handleClickOutside = (e) => {
  if (switcherRef.value && !switcherRef.value.contains(e.target)) {
    showDropdown.value = false
  }
  if (userMenuRef.value && !userMenuRef.value.contains(e.target)) {
    showUserMenu.value = false
  }
}

onMounted(() => document.addEventListener('click', handleClickOutside))
onUnmounted(() => document.removeEventListener('click', handleClickOutside))
</script>

<style scoped>
/* ── Readonly badge ── */
.readonly-badge {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-tertiary);
  background: var(--bg-muted);
  padding: 2px 8px;
  border-radius: var(--radius-full);
  margin-left: 4px;
}

/* ── Back to monitor button ── */
.back-to-monitor-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-default);
  background: var(--bg-surface);
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--t-fast);
  font-family: var(--font-sans);
}

.back-to-monitor-btn:hover {
  background: var(--bg-hover);
  color: var(--primary);
  border-color: var(--primary-100);
}

/* ── Agent switcher ── */
.agent-switcher {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition: background var(--t-fast);
  position: relative;
  user-select: none;
}

.agent-switcher:hover {
  background: var(--bg-hover);
}

.switcher-icon {
  font-size: 20px;
  flex-shrink: 0;
}

.switcher-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
}

.switcher-arrow {
  color: var(--text-tertiary);
  transition: transform var(--t-fast);
  flex-shrink: 0;
}

.switcher-arrow.open {
  transform: rotate(180deg);
}

/* ── Agent dropdown ── */
.agent-dropdown {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  min-width: 300px;
  max-width: 400px;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12), 0 2px 8px rgba(0, 0, 0, 0.08);
  z-index: 1000;
  animation: dropdownIn 0.15s ease;
}

@keyframes dropdownIn {
  from { opacity: 0; transform: translateY(-4px); }
  to { opacity: 1; transform: translateY(0); }
}

.agent-dropdown-search {
  padding: 8px;
  border-bottom: 1px solid var(--border-default);
}

.agent-search-input {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  font-size: 13px;
  background: var(--bg-base);
  color: var(--text-primary);
  outline: none;
  font-family: var(--font-sans);
}

.agent-search-input:focus {
  border-color: var(--primary);
}

.agent-dropdown-list {
  max-height: 320px;
  overflow-y: auto;
  padding: 4px 0;
}

.agent-dropdown-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 14px;
  cursor: pointer;
  transition: all var(--t-fast);
}

.agent-dropdown-item:hover {
  background: var(--bg-muted);
}

.agent-dropdown-item.active {
  background: var(--primary-50);
}

.dropdown-agent-icon {
  font-size: 20px;
  flex-shrink: 0;
}

.dropdown-agent-info {
  flex: 1;
  min-width: 0;
}

.dropdown-agent-name {
  display: block;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.dropdown-agent-desc {
  display: block;
  font-size: 12px;
  color: var(--text-tertiary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  margin-top: 1px;
}

.dropdown-check {
  color: var(--primary);
  flex-shrink: 0;
}

.agent-dropdown-empty {
  padding: 16px;
  text-align: center;
  color: var(--text-tertiary);
  font-size: 13px;
}

/* ── User avatar dropdown (same style as marketplace admin-dropdown) ── */
.admin-avatar-wrap {
  position: relative;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px 4px 4px;
  border-radius: var(--radius-full);
  cursor: pointer;
  transition: all var(--t-fast);
  user-select: none;
  font-size: 13px;
  color: var(--text-secondary);
}

.admin-avatar-wrap:hover {
  background: var(--bg-hover);
}

.admin-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--gradient-primary);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  font-weight: 600;
  flex-shrink: 0;
}

.admin-avatar-name {
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
}

.admin-avatar-arrow {
  transition: transform 0.2s ease;
  color: var(--text-tertiary);
}

.admin-avatar-arrow.open {
  transform: rotate(180deg);
}

.admin-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  right: 0;
  min-width: 180px;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12), 0 2px 8px rgba(0, 0, 0, 0.08);
  padding: 4px 0;
  z-index: 1000;
  animation: dropdownIn 0.15s ease;
}

.admin-dropdown-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 14px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary);
  cursor: pointer;
  transition: all var(--t-fast);
  text-decoration: none;
}

.admin-dropdown-item:hover {
  background: var(--bg-muted);
  color: var(--primary);
}

.admin-dropdown-item svg {
  flex-shrink: 0;
  color: var(--text-tertiary);
}

.admin-dropdown-item:hover svg {
  color: var(--primary);
}

.admin-dropdown-divider {
  height: 1px;
  background: var(--border-light);
  margin: 4px 0;
}

.admin-dropdown-danger {
  color: var(--text-secondary);
}

.admin-dropdown-danger:hover {
  background: var(--danger-light);
  color: var(--danger);
}

.admin-dropdown-danger:hover svg {
  color: var(--danger);
}

@media (max-width: 767px) {
  .admin-avatar-name {
    display: none;
  }

  .agent-dropdown {
    min-width: 260px;
    left: -40px;
  }
}
</style>
