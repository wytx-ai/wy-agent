<template>
  <div>
    <div v-if="mcpModalMode === 'list'">
      <div style="margin-bottom:12px;text-align:right;">
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('open-create')">+ 添加服务器</button>
      </div>
      <div v-if="mcpServers.length === 0" style="text-align:center;color:var(--text-tertiary);padding:40px 0;">暂无 MCP 服务器配置</div>
      <table v-else class="mcp-table">
        <thead><tr><th>名称</th><th>URL</th><th>传输方式</th><th>状态</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="server in mcpServers" :key="server.id">
            <td>{{ server.name }}</td>
            <td class="mcp-url-cell">{{ server.url }}</td>
            <td>{{ server.transport }}</td>
            <td>
              <span class="mcp-status-badge" :class="server.is_active ? 'mcp-status-active' : 'mcp-status-inactive'" @click="$emit('toggle-active', server)" style="cursor:pointer;">
                {{ server.is_active ? '启用' : '停用' }}
              </span>
            </td>
            <td>
              <div class="mcp-action-group">
                <button class="mcp-action-btn mcp-btn-test" @click="$emit('open-test', server)">测试</button>
                <button class="mcp-action-btn mcp-btn-edit" @click="$emit('open-tool-descriptions', server)">工具说明</button>
                <button class="mcp-action-btn mcp-btn-edit" @click="$emit('open-permissions', server)">权限</button>
                <button class="mcp-action-btn mcp-btn-edit" @click="$emit('open-edit', server)">编辑</button>
                <button class="mcp-action-btn mcp-btn-delete" @click="$emit('delete', server.id)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-if="mcpModalMode === 'create' || mcpModalMode === 'edit'">
      <div style="margin-bottom:12px;"><button class="admin-back-btn" @click="$emit('back-to-list')"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>返回列表</button></div>
      <div class="mcp-form-group"><label>名称 *</label><input :value="mcpForm.name" @input="updateForm('name', $event.target.value)" type="text" placeholder="如: example-mcp" /></div>
      <div class="mcp-form-group"><label>URL *</label><input :value="mcpForm.url" @input="updateForm('url', $event.target.value)" type="text" placeholder="如: http://localhost:8002/mcp" /></div>
      <div class="mcp-form-group"><label>传输方式</label><select :value="mcpForm.transport" @change="updateForm('transport', $event.target.value)"><option value="streamable_http">Streamable HTTP</option><option value="sse">SSE</option></select></div>
      <div class="mcp-form-group"><label>描述</label><textarea :value="mcpForm.description" @input="updateForm('description', $event.target.value)" rows="3" placeholder="可选的描述信息"></textarea></div>
      <div class="admin-form-actions">
        <button class="mcp-action-btn" @click="$emit('back-to-list')">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save')">保存</button>
      </div>
    </div>

    <div v-if="mcpModalMode === 'test' && currentMcpServer">
      <div style="margin-bottom:12px;"><button class="mcp-action-btn" @click="$emit('back-to-list')">← 返回列表</button></div>
      <div class="mcp-test-header">
        <div><strong>{{ currentMcpServer.name }}</strong><span style="color:var(--text-tertiary);margin-left:8px;">{{ currentMcpServer.url }}</span></div>
        <div class="mcp-test-actions">
          <button class="mcp-action-btn mcp-btn-test" @click="$emit('test-connection')" :disabled="testStatus === 'connecting'">{{ testStatus === 'connecting' ? '连接中...' : '测试连接' }}</button>
          <button class="mcp-action-btn mcp-btn-primary" @click="$emit('load-tools')" :disabled="toolLoading">{{ toolLoading ? '加载中...' : '获取工具列表' }}</button>
        </div>
      </div>
      <div v-if="testStatus" class="mcp-test-status" :class="'mcp-test-' + testStatus">{{ testMessage }}</div>
      <div v-if="mcpTools.length > 0" class="mcp-tools-section">
        <h4 style="margin:16px 0 8px;">可用工具 ({{ mcpTools.length }})</h4>
        <div class="mcp-tools-list">
          <div v-for="tool in mcpTools" :key="tool.name" class="mcp-tool-item" :class="{ 'mcp-tool-selected': selectedTool && selectedTool.name === tool.name }" @click="$emit('select-tool', tool)">
            <div class="mcp-tool-name">{{ tool.name }}</div>
            <div class="mcp-tool-desc">{{ tool.description || '无描述' }}</div>
          </div>
        </div>
      </div>
      <div v-if="selectedTool" class="mcp-tool-test-section">
        <h4 style="margin:16px 0 8px;">调用工具: {{ selectedTool.name }}</h4>
        <div v-if="selectedTool.inputSchema && selectedTool.inputSchema.properties">
          <div v-for="(schema, paramName) in selectedTool.inputSchema.properties" :key="paramName" class="mcp-form-group">
            <label>{{ paramName }}<span v-if="selectedTool.inputSchema.required && selectedTool.inputSchema.required.includes(paramName)" style="color:var(--danger);">*</span><span v-if="schema.type" style="color:var(--text-tertiary);font-size:12px;margin-left:4px;">({{ schema.type }})</span></label>
            <input :value="toolParams[paramName]" @input="$emit('update:tool-params', { ...toolParams, [paramName]: $event.target.value })" type="text" :placeholder="schema.description || ''" />
          </div>
        </div>
        <div style="margin-top:12px;">
          <button class="mcp-action-btn mcp-btn-primary" @click="$emit('call-tool')" :disabled="toolLoading">{{ toolLoading ? '调用中...' : '调用工具' }}</button>
        </div>
      </div>
      <div v-if="toolResult" class="mcp-tool-result">
        <h4 style="margin:16px 0 8px;">调用结果</h4>
        <pre class="mcp-result-pre">{{ typeof toolResult === 'object' ? JSON.stringify(toolResult, null, 2) : toolResult }}</pre>
      </div>
    </div>

    <div v-if="mcpModalMode === 'permissions' && currentMcpServer">
      <div style="margin-bottom:12px;"><button class="admin-back-btn" @click="$emit('back-to-list')"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>返回列表</button></div>
      <h3 style="margin:0 0 16px;font-size:16px;">权限管理 - {{ currentMcpServer.name }}</h3>
      <div class="perm-hint-banner"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>未分配任何权限时，只有管理员能使用此 MCP 服务</div>

      <!-- 用户组权限（折叠面板） -->
      <div class="mcp-form-group">
        <div class="perm-section-title"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>用户组权限</div>
        <div v-if="allUserGroups.length > 0" class="perm-group-list">
          <div v-for="group in allUserGroups" :key="group.id" class="perm-group-card">
            <div class="perm-group-header" @click="toggleGroupExpand(group.id)">
              <input
                type="checkbox"
                :checked="(mcpPermGroupIds || []).includes(group.id)"
                @change.stop="$emit('toggle-perm-group', { groupId: group.id, checked: $event.target.checked })"
                @click.stop
              />
              <span class="perm-group-name">{{ group.name }}</span>
              <span class="perm-group-desc">{{ group.description || '' }}</span>
              <span class="perm-group-count">{{ getGroupUserCount(group.id) }} 人</span>
              <svg class="perm-group-arrow" :class="{ expanded: expandedGroups.includes(group.id) }" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 9l6 6 6-6"/></svg>
            </div>
            <div v-if="expandedGroups.includes(group.id)" class="perm-group-members">
              <div v-if="getGroupUsers(group.id).length === 0" class="perm-group-empty">该组暂无用户</div>
              <div v-for="user in getGroupUsers(group.id)" :key="user.id" class="perm-group-member">
                <span class="user-checkbox-name">{{ user.username }}</span>
                <span class="user-checkbox-detail">{{ user.full_name || '' }}</span>
              </div>
            </div>
          </div>
        </div>
        <div v-else style="color:var(--text-tertiary);font-size:13px;">暂无用户组</div>
      </div>

      <!-- 用户权限（带搜索） -->
      <div class="mcp-form-group">
        <div class="perm-section-title"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>用户权限</div>
        <div v-if="allUsers.length > 0">
          <div class="perm-user-search">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg>
            <input v-model="userSearch" type="text" placeholder="搜索用户名或姓名..." />
          </div>
          <div class="user-checkbox-list">
            <label v-for="user in filteredUsers" :key="user.id" class="user-checkbox-item">
              <input
                type="checkbox"
                :checked="(mcpPermUserIds || []).includes(user.id)"
                @change="$emit('toggle-perm-user', { userId: user.id, checked: $event.target.checked })"
              />
              <span class="user-checkbox-name">{{ user.username }}</span>
              <span class="user-checkbox-detail">{{ user.full_name || '' }}</span>
              <span v-if="user.group_name" class="user-checkbox-group">{{ user.group_name }}</span>
            </label>
            <div v-if="filteredUsers.length === 0" class="perm-no-result">无匹配用户</div>
          </div>
        </div>
        <div v-else style="color:var(--text-tertiary);font-size:13px;">暂无用户</div>
      </div>
      <div class="admin-form-actions">
        <button class="mcp-action-btn" @click="$emit('back-to-list')">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save-permissions')">保存权限</button>
      </div>
    </div>

    <div v-if="mcpModalMode === 'tool-descriptions' && currentMcpServer">
      <div style="margin-bottom:12px;"><button class="mcp-action-btn" @click="$emit('skip-tool-descriptions')">← 返回列表</button></div>
      <h3 style="margin:0 0 8px;font-size:16px;">编辑工具描述 - {{ currentMcpServer.name }}</h3>
      <p style="color:var(--text-tertiary);font-size:13px;margin:0 0 16px;">为每个工具设置简短的自定义描述，普通用户将看到自定义描述而非原始描述。留空则使用原始描述。</p>

      <div v-if="toolDescToolsLoading" style="text-align:center;color:var(--text-tertiary);padding:40px 0;">正在加载工具列表...</div>
      <div v-else-if="toolDescServerTools.length === 0" style="text-align:center;padding:40px 0;">
        <p style="color:var(--text-tertiary);margin:0 0 12px;">点击下方按钮加载该服务器的工具列表</p>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('load-tool-descriptions')">加载工具列表</button>
      </div>
      <div v-else class="tool-desc-list">
        <div v-for="tool in toolDescServerTools" :key="tool.name" class="tool-desc-card">
          <div class="tool-desc-name">{{ tool.name }}</div>
          <div class="tool-desc-original">{{ tool.description || '无原始描述' }}</div>
          <input
            class="tool-desc-input"
            type="text"
            placeholder="输入自定义描述（留空使用原始描述）"
            :value="toolDescriptions[tool.name] || ''"
            @input="$emit('update:tool-descriptions', { ...toolDescriptions, [tool.name]: $event.target.value })"
          />
        </div>
      </div>

      <div style="display:flex;justify-content:flex-end;gap:8px;margin-top:16px;">
        <button class="mcp-action-btn" @click="$emit('skip-tool-descriptions')">跳过</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save-tool-descriptions')" :disabled="toolDescLoading">
          {{ toolDescLoading ? '保存中...' : '保存工具描述' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  mcpModalMode: { type: String, default: 'list' },
  mcpServers: { type: Array, default: () => [] },
  currentMcpServer: { type: Object, default: null },
  mcpForm: { type: Object, default: () => ({}) },
  testStatus: { type: String, default: null },
  testMessage: { type: String, default: '' },
  mcpTools: { type: Array, default: () => [] },
  selectedTool: { type: Object, default: null },
  toolParams: { type: Object, default: () => ({}) },
  toolResult: { type: [Object, String, null], default: null },
  toolLoading: { type: Boolean, default: false },
  allUsers: { type: Array, default: () => [] },
  allUserGroups: { type: Array, default: () => [] },
  mcpPermUserIds: { type: Array, default: () => [] },
  mcpPermGroupIds: { type: Array, default: () => [] },
  toolDescriptions: { type: Object, default: () => ({}) },
  toolDescLoading: { type: Boolean, default: false },
  toolDescServerTools: { type: Array, default: () => [] },
  toolDescToolsLoading: { type: Boolean, default: false }
})

const emit = defineEmits([
  'open-create', 'open-edit', 'open-test', 'open-permissions', 'open-tool-descriptions',
  'delete', 'toggle-active',
  'save', 'back-to-list', 'test-connection', 'load-tools', 'select-tool',
  'call-tool', 'update:mcp-form', 'update:tool-params',
  'toggle-perm-user', 'toggle-perm-group', 'save-permissions',
  'save-tool-descriptions', 'skip-tool-descriptions', 'update:tool-descriptions',
  'load-tool-descriptions'
])

const updateForm = (field, value) => {
  emit('update:mcp-form', { ...props.mcpForm, [field]: value })
}

// 用户搜索
const userSearch = ref('')
const filteredUsers = computed(() => {
  if (!userSearch.value.trim()) return props.allUsers
  const q = userSearch.value.trim().toLowerCase()
  return props.allUsers.filter(u =>
    (u.username && u.username.toLowerCase().includes(q)) ||
    (u.full_name && u.full_name.toLowerCase().includes(q))
  )
})

// 用户组折叠
const expandedGroups = ref([])
const toggleGroupExpand = (groupId) => {
  const idx = expandedGroups.value.indexOf(groupId)
  if (idx === -1) expandedGroups.value.push(groupId)
  else expandedGroups.value.splice(idx, 1)
}
const getGroupUsers = (groupId) => {
  return props.allUsers.filter(u => u.group_id === groupId)
}
const getGroupUserCount = (groupId) => {
  return props.allUsers.filter(u => u.group_id === groupId).length
}
</script>

<style scoped>
/* 用户搜索框 */
.perm-user-search {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  margin-bottom: 8px;
  color: var(--text-tertiary);
}
.perm-user-search input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 13px;
  color: var(--text-primary);
  font-family: inherit;
}
.perm-user-search input::placeholder {
  color: var(--text-tertiary);
}
.perm-no-result {
  text-align: center;
  color: var(--text-tertiary);
  font-size: 13px;
  padding: 12px;
}

/* 用户组折叠面板 */
.perm-group-list {
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  overflow: hidden;
}
.perm-group-card + .perm-group-card {
  border-top: 1px solid var(--border-light);
}
.perm-group-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  font-size: 13px;
  transition: background var(--t-fast);
}
.perm-group-header:hover {
  background: var(--bg-muted);
}
.perm-group-header input[type="checkbox"] {
  flex-shrink: 0;
  width: 15px;
  height: 15px;
  cursor: pointer;
}
.perm-group-name {
  font-weight: 500;
  color: var(--text-primary);
}
.perm-group-desc {
  color: var(--text-tertiary);
  font-size: 12px;
}
.perm-group-count {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--bg-muted);
  padding: 1px 6px;
  border-radius: var(--radius-sm);
  flex-shrink: 0;
}
.perm-group-arrow {
  flex-shrink: 0;
  color: var(--text-tertiary);
  transition: transform 0.2s ease;
}
.perm-group-arrow.expanded {
  transform: rotate(180deg);
}
.perm-group-members {
  background: var(--bg-muted);
  border-top: 1px solid var(--border-light);
  padding: 4px 0;
}
.perm-group-member {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px 4px 40px;
  font-size: 13px;
}
.perm-group-empty {
  text-align: center;
  color: var(--text-tertiary);
  font-size: 12px;
  padding: 8px;
}

/* 用户复选框列表 */
.user-checkbox-list {
  max-height: 240px;
  overflow-y: auto;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  padding: 4px 0;
}

.user-checkbox-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  cursor: pointer;
  font-size: 13px;
  transition: background var(--t-fast);
}

.user-checkbox-item:hover {
  background: var(--bg-muted);
}

.user-checkbox-item input[type="checkbox"] {
  flex-shrink: 0;
  width: 15px;
  height: 15px;
  cursor: pointer;
}

.user-checkbox-name {
  font-weight: 500;
  color: var(--text-primary);
}

.user-checkbox-detail {
  color: var(--text-tertiary);
  font-size: 12px;
}

.user-checkbox-group {
  margin-left: auto;
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--bg-muted);
  padding: 1px 6px;
  border-radius: var(--radius-sm);
}

.mcp-permission-hint {
  color: var(--text-tertiary);
  font-size: 12px;
  font-style: italic;
}

/* 工具描述编辑 */
.tool-desc-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 400px;
  overflow-y: auto;
}
.tool-desc-card {
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  padding: 12px;
}
.tool-desc-name {
  font-family: monospace;
  font-weight: 600;
  font-size: 13px;
  color: var(--text-primary);
  margin-bottom: 4px;
}
.tool-desc-original {
  font-size: 12px;
  color: var(--text-tertiary);
  margin-bottom: 8px;
  line-height: 1.4;
}
.tool-desc-input {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  font-size: 13px;
  color: var(--text-primary);
  background: var(--bg-surface);
  font-family: inherit;
  box-sizing: border-box;
}
.tool-desc-input:focus {
  outline: none;
  border-color: var(--primary);
}
.tool-desc-input::placeholder {
  color: var(--text-tertiary);
}
</style>
