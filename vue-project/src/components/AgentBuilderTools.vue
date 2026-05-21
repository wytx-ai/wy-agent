<template>
  <div class="section">
    <h3 class="section-title">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect>
        <rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect>
        <line x1="6" y1="6" x2="6.01" y2="6"></line>
        <line x1="6" y1="18" x2="6.01" y2="18"></line>
      </svg>
      MCP 工具
      <span v-if="modelValue.length > 0" class="selected-count">{{ modelValue.length }} 个已启用</span>
    </h3>

    <!-- Empty state -->
    <div v-if="servers.length === 0" class="empty-state">
      <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
        <rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect>
        <rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect>
        <line x1="6" y1="6" x2="6.01" y2="6"></line>
        <line x1="6" y1="18" x2="6.01" y2="18"></line>
      </svg>
      <span>暂无可用的 MCP 服务器</span>
    </div>

    <!-- Server cards -->
    <div v-else class="server-list">
      <div
        v-for="server in servers"
        :key="server.id"
        class="server-card"
        :class="{ active: isServerSelected(server.id) }"
      >
        <!-- Server header -->
        <div class="server-header" @click="toggleServer(server.id)">
          <div class="server-info">
            <div class="server-icon" :class="{ on: isServerSelected(server.id) }">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 2L2 7l10 5 10-5-10-5z"></path>
                <path d="M2 17l10 5 10-5"></path>
                <path d="M2 12l10 5 10-5"></path>
              </svg>
            </div>
            <div class="server-text">
              <span class="server-name">{{ server.name }}</span>
              <span v-if="server.description" class="server-desc">{{ server.description }}</span>
            </div>
          </div>
          <div class="server-right">
            <span v-if="isServerSelected(server.id) && getToolCountText(server.id)" class="tool-badge">
              <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"></path>
              </svg>
              {{ getToolCountText(server.id) }}
            </span>
            <!-- Toggle switch -->
            <button
              class="toggle-switch"
              :class="{ on: isServerSelected(server.id) }"
              @click.stop="toggleServer(server.id)"
              :title="isServerSelected(server.id) ? '停用此服务器' : '启用此服务器'"
            >
              <span class="toggle-knob"></span>
            </button>
          </div>
        </div>

        <!-- Expand trigger -->
        <button
          v-if="isServerSelected(server.id)"
          class="expand-trigger"
          @click="toggleExpand(server.id)"
        >
          <span class="expand-label">{{ isExpanded(server.id) ? '收起工具列表' : '配置可用工具' }}</span>
          <svg
            width="12" height="12" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"
            class="expand-arrow"
            :class="{ rotated: isExpanded(server.id) }"
          >
            <polyline points="6 9 12 15 18 9"></polyline>
          </svg>
        </button>

        <!-- Tool list (expandable) -->
        <div v-if="isServerSelected(server.id) && isExpanded(server.id)" class="tool-panel">
          <!-- Loading -->
          <div v-if="isLoadingTools(server.id)" class="tool-loading">
            <span class="spinner"></span>
            <span>正在获取工具列表...</span>
          </div>

          <!-- Error -->
          <div v-else-if="getToolLoadError(server.id)" class="tool-error">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="12" cy="12" r="10"></circle>
              <line x1="15" y1="9" x2="9" y2="15"></line>
              <line x1="9" y1="9" x2="15" y2="15"></line>
            </svg>
            <span>{{ getToolLoadError(server.id) }}</span>
            <button class="retry-btn" @click="loadTools(server.id, true)">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M1 4v6h6"></path>
                <path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"></path>
              </svg>
              重试
            </button>
          </div>

          <!-- Tool grid -->
          <template v-else>
            <div class="tool-bar">
              <span class="tool-bar-label">可用工具</span>
              <div class="tool-bar-actions">
                <button class="tool-bar-btn" @click="selectAllTools(server.id)">全选</button>
                <span class="tool-bar-sep"></span>
                <button class="tool-bar-btn" @click="deselectAllTools(server.id)">清空</button>
              </div>
            </div>
            <div class="tool-grid">
              <div
                v-for="tool in getServerTools(server.id)"
                :key="tool.name"
                class="tool-chip"
                :class="{ enabled: isToolEnabled(server.id, tool.name) }"
                @click="toggleTool(server.id, tool.name)"
              >
                <svg v-if="isToolEnabled(server.id, tool.name)" class="tool-check" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
                  <polyline points="20 6 9 17 4 12"></polyline>
                </svg>
                <span class="tool-chip-name">{{ tool.name }}</span>
                <button
                  v-if="tool.description"
                  class="tool-info-btn"
                  @click.stop="toggleDesc(server.id, tool.name)"
                  :class="{ active: isDescVisible(server.id, tool.name) }"
                  title="查看说明"
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="12" y1="16" x2="12" y2="12"></line>
                    <line x1="12" y1="8" x2="12.01" y2="8"></line>
                  </svg>
                </button>
              </div>
            </div>
            <!-- Description overlay for any visible tool -->
            <template v-for="tool in getServerTools(server.id)" :key="'desc-' + tool.name">
              <div
                v-if="tool.description && isDescVisible(server.id, tool.name)"
                class="tool-desc-panel"
              >
                <div class="tool-desc-header">
                  <code>{{ tool.name }}</code>
                  <button class="tool-desc-close" @click="toggleDesc(server.id, tool.name)">
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                      <line x1="18" y1="6" x2="6" y2="18"></line>
                      <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                  </button>
                </div>
                <p class="tool-desc-body">{{ tool.description }}</p>
              </div>
            </template>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import api from '../api/index.js'

const props = defineProps({
  // 新格式: [{id, enabled_tools}]
  modelValue: { type: Array, default: () => [] },
  servers: { type: Array, default: () => [] }
})

const emit = defineEmits(['update:modelValue'])

// 每个 server 的工具列表缓存 { serverId: [{ name, description }] }
const toolsCache = ref({})
// 加载状态 { serverId: true/false }
const loadingTools = ref({})
// 加载错误 { serverId: 'error msg' }
const toolErrors = ref({})
// 展开状态 { serverId: true/false }
const expanded = ref({})
// 工具说明展开状态 { 'serverId:toolName': true/false }
const descVisible = ref({})

const isServerSelected = (id) => props.modelValue.some(s => s.id === id)

const getServerEntry = (id) => props.modelValue.find(s => s.id === id)

const isExpanded = (id) => !!expanded.value[id]

const isLoadingTools = (id) => !!loadingTools.value[id]

const getToolLoadError = (id) => toolErrors.value[id] || ''

const getServerTools = (id) => toolsCache.value[id] || []

const isDescVisible = (serverId, toolName) => !!descVisible.value[`${serverId}:${toolName}`]

const toggleDesc = (serverId, toolName) => {
  const key = `${serverId}:${toolName}`
  descVisible.value[key] = !descVisible.value[key]
}

const isToolEnabled = (serverId, toolName) => {
  const entry = getServerEntry(serverId)
  if (!entry) return false
  // null means all tools enabled
  if (entry.enabled_tools === null || entry.enabled_tools === undefined) return true
  return entry.enabled_tools.includes(toolName)
}

const getToolCountText = (serverId) => {
  const entry = getServerEntry(serverId)
  if (!entry) return ''
  const tools = toolsCache.value[serverId]
  if (!tools || tools.length === 0) return ''
  if (entry.enabled_tools === null || entry.enabled_tools === undefined) {
    return `${tools.length}/${tools.length}`
  }
  return `${entry.enabled_tools.length}/${tools.length}`
}

const loadTools = async (serverId, force = false) => {
  if (toolsCache.value[serverId] && !force) return
  loadingTools.value[serverId] = true
  toolErrors.value[serverId] = ''
  try {
    const res = await api.post('/mcp-servers/list-tools', { server_id: serverId })
    const data = res.data
    if (data.status === 'ok' && data.tools) {
      toolsCache.value[serverId] = data.tools
    } else {
      toolErrors.value[serverId] = data.message || '未知错误'
    }
  } catch (e) {
    toolErrors.value[serverId] = e.response?.data?.detail || e.message || '请求失败'
  } finally {
    loadingTools.value[serverId] = false
  }
}

const toggleServer = (id) => {
  if (isServerSelected(id)) {
    // Remove server
    const newVal = props.modelValue.filter(s => s.id !== id)
    delete expanded.value[id]
    emit('update:modelValue', newVal)
  } else {
    // Add server with enabled_tools = null (all tools)
    const newVal = [...props.modelValue, { id, enabled_tools: null }]
    emit('update:modelValue', newVal)
    // Auto-load tools
    loadTools(id)
  }
}

const toggleExpand = (id) => {
  expanded.value[id] = !expanded.value[id]
  if (expanded.value[id]) {
    loadTools(id)
  }
}

const toggleTool = (serverId, toolName) => {
  const entry = getServerEntry(serverId)
  if (!entry) return
  const tools = toolsCache.value[serverId] || []
  const allToolNames = tools.map(t => t.name)

  let currentEnabled
  if (entry.enabled_tools === null || entry.enabled_tools === undefined) {
    // Currently all selected, toggling one off means enable all except this
    currentEnabled = allToolNames.filter(n => n !== toolName)
  } else if (entry.enabled_tools.includes(toolName)) {
    // Remove this tool
    currentEnabled = entry.enabled_tools.filter(n => n !== toolName)
  } else {
    // Add this tool
    currentEnabled = [...entry.enabled_tools, toolName]
  }

  // If all tools selected, set to null
  const newEnabledTools = currentEnabled.length === allToolNames.length ? null : currentEnabled

  const newVal = props.modelValue.map(s =>
    s.id === serverId ? { ...s, enabled_tools: newEnabledTools } : s
  )
  emit('update:modelValue', newVal)
}

const selectAllTools = (serverId) => {
  const newVal = props.modelValue.map(s =>
    s.id === serverId ? { ...s, enabled_tools: null } : s
  )
  emit('update:modelValue', newVal)
}

const deselectAllTools = (serverId) => {
  const newVal = props.modelValue.map(s =>
    s.id === serverId ? { ...s, enabled_tools: [] } : s
  )
  emit('update:modelValue', newVal)
}

// When modelValue changes externally (e.g. edit mode loading), load tools for selected servers
watch(() => props.modelValue, (val) => {
  if (val && val.length > 0) {
    for (const entry of val) {
      if (entry.id && !toolsCache.value[entry.id]) {
        loadTools(entry.id)
      }
    }
  }
}, { immediate: true })
</script>

<style scoped>
.section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-light);
}

.section-title svg {
  color: var(--primary);
}

.selected-count {
  font-size: 12px;
  font-weight: 500;
  color: var(--primary);
  background: var(--primary-50);
  padding: 2px 10px;
  border-radius: var(--radius-full);
  margin-left: auto;
}

/* ── Empty State ─────────────────────────────────────── */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 28px 16px;
  color: var(--text-tertiary);
  font-size: 13px;
  background: var(--bg-muted);
  border-radius: var(--radius-md);
  border: 1px dashed var(--border-default);
}

.empty-state svg {
  opacity: 0.35;
}

/* ── Server List ─────────────────────────────────────── */
.server-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* ── Server Card ─────────────────────────────────────── */
.server-card {
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: var(--bg-surface);
  transition: border-color var(--t-fast), box-shadow var(--t-fast);
  overflow: hidden;
}

.server-card:hover {
  border-color: var(--border-focus);
}

.server-card.active {
  border-color: var(--primary);
  box-shadow: 0 0 0 1px var(--primary-50), var(--shadow-sm);
}

/* ── Server Header ───────────────────────────────────── */
.server-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  cursor: pointer;
  transition: background var(--t-fast);
}

.server-header:hover {
  background: var(--bg-muted);
}

.server-info {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 1;
}

.server-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  background: var(--bg-muted);
  color: var(--text-tertiary);
  flex-shrink: 0;
  transition: all var(--t-fast);
}

.server-icon.on {
  background: var(--primary-50);
  color: var(--primary);
}

.server-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.server-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.server-desc {
  font-size: 12px;
  color: var(--text-tertiary);
  line-height: 1.3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.server-right {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

/* ── Tool Badge ──────────────────────────────────────── */
.tool-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 500;
  color: var(--text-tertiary);
  background: var(--bg-muted);
  padding: 3px 8px;
  border-radius: var(--radius-full);
  white-space: nowrap;
}

.tool-badge svg {
  opacity: 0.6;
}

/* ── Toggle Switch ───────────────────────────────────── */
.toggle-switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  width: 36px;
  height: 20px;
  border: none;
  border-radius: 10px;
  background: var(--border-default);
  cursor: pointer;
  padding: 0;
  transition: background var(--t-fast);
  flex-shrink: 0;
}

.toggle-switch.on {
  background: var(--primary);
}

.toggle-knob {
  position: absolute;
  left: 3px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.15);
  transition: transform var(--t-fast);
}

.toggle-switch.on .toggle-knob {
  transform: translateX(16px);
}

/* ── Expand Trigger ──────────────────────────────────── */
.expand-trigger {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  width: 100%;
  border: none;
  border-top: 1px solid var(--border-light);
  background: var(--bg-muted);
  padding: 6px 14px;
  cursor: pointer;
  color: var(--text-tertiary);
  font-size: 12px;
  font-family: var(--font-sans);
  transition: color var(--t-fast), background var(--t-fast);
}

.expand-trigger:hover {
  color: var(--primary);
  background: var(--primary-50);
}

.expand-label {
  font-weight: 500;
}

.expand-arrow {
  transition: transform 200ms var(--ease);
}

.expand-arrow.rotated {
  transform: rotate(180deg);
}

/* ── Tool Panel ──────────────────────────────────────── */
.tool-panel {
  border-top: 1px solid var(--border-light);
  padding: 12px 14px;
  background: var(--bg-subtle, var(--bg-muted));
}

/* Loading */
.tool-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 16px 0;
  font-size: 12px;
  color: var(--text-tertiary);
}

.spinner {
  display: inline-block;
  width: 14px;
  height: 14px;
  border: 2px solid var(--border-default);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Error */
.tool-error {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  font-size: 12px;
  color: var(--danger);
  background: var(--danger-light);
  border: 1px solid rgba(239, 68, 68, 0.15);
  border-radius: var(--radius-sm);
}

.tool-error span {
  flex: 1;
}

.retry-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 500;
  font-family: var(--font-sans);
  color: var(--primary);
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  padding: 4px 10px;
  cursor: pointer;
  transition: all var(--t-fast);
  flex-shrink: 0;
}

.retry-btn:hover {
  border-color: var(--primary);
  background: var(--primary-50);
}

/* ── Tool Bar ────────────────────────────────────────── */
.tool-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.tool-bar-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.tool-bar-actions {
  display: flex;
  align-items: center;
  gap: 0;
}

.tool-bar-btn {
  font-size: 11px;
  font-weight: 500;
  font-family: var(--font-sans);
  color: var(--text-tertiary);
  background: none;
  border: none;
  padding: 2px 6px;
  cursor: pointer;
  transition: color var(--t-fast);
}

.tool-bar-btn:hover {
  color: var(--primary);
}

.tool-bar-sep {
  width: 1px;
  height: 10px;
  background: var(--border-default);
}

/* ── Tool Grid (Chips) ───────────────────────────────── */
.tool-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tool-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 5px 10px;
  font-size: 12px;
  font-family: var(--font-mono, monospace);
  color: var(--text-secondary);
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);
  cursor: pointer;
  user-select: none;
  transition: all var(--t-fast);
  line-height: 1.2;
}

.tool-chip:hover {
  border-color: var(--primary);
  color: var(--text-primary);
}

.tool-chip.enabled {
  background: var(--primary-50);
  border-color: var(--primary);
  color: var(--primary);
}

.tool-check {
  flex-shrink: 0;
  color: var(--primary);
}

.tool-chip-name {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 180px;
}

.tool-info-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  padding: 0;
  border: none;
  background: transparent;
  color: var(--text-tertiary);
  cursor: pointer;
  border-radius: 50%;
  flex-shrink: 0;
  opacity: 0.5;
  transition: all var(--t-fast);
}

.tool-chip:hover .tool-info-btn {
  opacity: 0.8;
}

.tool-info-btn:hover,
.tool-info-btn.active {
  opacity: 1;
  color: var(--primary);
  background: rgba(124, 58, 237, 0.08);
}

/* ── Tool Description Panel ──────────────────────────── */
.tool-desc-panel {
  margin-top: 8px;
  padding: 10px 12px;
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  border-left: 3px solid var(--primary);
}

.tool-desc-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.tool-desc-header code {
  font-size: 12px;
  font-weight: 600;
  color: var(--primary);
  background: var(--primary-50);
  padding: 1px 6px;
  border-radius: var(--radius-sm);
}

.tool-desc-close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border: none;
  background: none;
  color: var(--text-tertiary);
  cursor: pointer;
  border-radius: var(--radius-sm);
  transition: all var(--t-fast);
}

.tool-desc-close:hover {
  color: var(--text-primary);
  background: var(--bg-muted);
}

.tool-desc-body {
  font-size: 12px;
  line-height: 1.5;
  color: var(--text-secondary);
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}
</style>
