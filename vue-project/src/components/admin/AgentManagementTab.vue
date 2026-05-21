<template>
  <div>
    <div v-if="agentProfileModalMode === 'list'">
      <div style="margin-bottom:12px;text-align:right;">
        <button class="mcp-action-btn mcp-btn-primary" @click="navigateToCreate">+ 创建智能体</button>
      </div>
      <div v-if="agentProfiles.length === 0" style="text-align:center;color:var(--text-tertiary);padding:40px 0;">暂无智能体配置</div>
      <table v-else class="mcp-table">
        <thead><tr><th>图标</th><th>名称</th><th>描述</th><th>来源</th><th>状态</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="profile in agentProfiles" :key="profile.id">
            <td style="font-size:24px;text-align:center;">{{ profile.icon || '🤖' }}</td>
            <td>{{ profile.name }}</td>
            <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">{{ profile.description || '-' }}</td>
            <td>
              <span v-if="profile.is_system" class="agent-source-badge agent-source-system">系统</span>
              <span v-else class="agent-source-badge agent-source-user">{{ profile.creator_name || '用户' }}</span>
            </td>
            <td>
              <button class="agent-toggle-btn" :class="profile.is_active ? 'agent-toggle-on' : 'agent-toggle-off'" @click="$emit('toggle-active', profile)">
                <span class="agent-toggle-track">
                  <span class="agent-toggle-thumb"></span>
                </span>
                <span class="agent-toggle-label">{{ profile.is_active ? '已上架' : '已下架' }}</span>
              </button>
            </td>
            <td>
              <div class="mcp-action-group">
                <button class="mcp-action-btn mcp-btn-edit" @click="$emit('open-permissions', profile)">权限</button>
                <button class="mcp-action-btn mcp-btn-edit" @click="navigateToEdit(profile)">编辑</button>
                <button class="mcp-action-btn mcp-btn-delete" @click="$emit('delete', profile.id)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

    </div>

    <!-- 独立权限面板（从列表点"权限"按钮进入） -->
    <div v-if="agentProfileModalMode === 'permissions' && currentAgentProfile">
      <div style="margin-bottom:12px;"><button class="admin-back-btn" @click="$emit('back-to-list')"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 12H5M12 19l-7-7 7-7"/></svg>返回列表</button></div>
      <h3 style="margin:0 0 16px;font-size:16px;">权限管理 - {{ currentAgentProfile.name }}</h3>
      <div class="perm-hint-banner"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>未分配任何权限时，仅管理员可使用此智能体</div>

      <!-- 用户组权限 -->
      <div class="mcp-form-group">
        <div class="perm-section-title"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>用户组权限</div>
        <div v-if="allUserGroups.length > 0" class="perm-group-list">
          <div v-for="group in allUserGroups" :key="group.id" class="perm-group-card">
            <div class="perm-group-header" @click="toggleGroupExpand(group.id)">
              <input
                type="checkbox"
                :checked="(agentPermGroupIds || []).includes(group.id)"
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

      <!-- 用户权限 -->
      <div class="mcp-form-group">
        <div class="perm-section-title"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>用户权限</div>
        <div v-if="allUsers.length > 0">
          <div class="perm-user-search">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg>
            <input v-model="permUserSearch" type="text" placeholder="搜索用户名或姓名..." />
          </div>
          <div class="user-checkbox-list">
            <label v-for="user in permFilteredUsers" :key="user.id" class="user-checkbox-item">
              <input
                type="checkbox"
                :checked="(agentPermUserIds || []).includes(user.id)"
                @change="$emit('toggle-perm-user', { userId: user.id, checked: $event.target.checked })"
              />
              <span class="user-checkbox-name">{{ user.username }}</span>
              <span class="user-checkbox-detail">{{ user.full_name || '' }}</span>
              <span v-if="user.group_name" class="user-checkbox-group">{{ user.group_name }}</span>
            </label>
            <div v-if="permFilteredUsers.length === 0" class="perm-no-result">无匹配用户</div>
          </div>
        </div>
        <div v-else style="color:var(--text-tertiary);font-size:13px;">暂无用户</div>
      </div>
      <div class="admin-form-actions">
        <button class="mcp-action-btn" @click="$emit('back-to-list')">取消</button>
        <button class="mcp-action-btn mcp-btn-primary" @click="$emit('save-permissions')">保存权限</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const props = defineProps({
  agentProfileModalMode: { type: String, default: 'list' },
  agentProfiles: { type: Array, default: () => [] },
  currentAgentProfile: { type: Object, default: null },
  allUsers: { type: Array, default: () => [] },
  allUserGroups: { type: Array, default: () => [] },
  agentPermUserIds: { type: Array, default: () => [] },
  agentPermGroupIds: { type: Array, default: () => [] }
})

const emit = defineEmits([
  'open-permissions', 'delete', 'toggle-active',
  'back-to-list',
  'toggle-perm-user', 'toggle-perm-group', 'save-permissions'
])

const navigateToCreate = () => {
  router.push('/agent/create')
}

const navigateToEdit = (profile) => {
  router.push(`/agent/${profile.id}/edit`)
}

// 用户搜索（独立权限面板）
const permUserSearch = ref('')
const permFilteredUsers = computed(() => {
  if (!permUserSearch.value.trim()) return props.allUsers
  const q = permUserSearch.value.trim().toLowerCase()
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

/* 来源标签 */
.agent-source-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: var(--radius-full, 9999px);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.agent-source-system {
  background: var(--success-light, rgba(16, 185, 129, 0.1));
  color: var(--success, #10b981);
  border: 1px solid rgba(16, 185, 129, 0.2);
}

.agent-source-user {
  background: var(--bg-muted, #f3f4f6);
  color: var(--text-secondary, #6b7280);
  border: 1px solid var(--border-light, #e5e7eb);
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 上架/下架开关 */
.agent-toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px 4px 4px;
  border: 1px solid var(--border-default, #d1d5db);
  border-radius: var(--radius-full, 9999px);
  background: var(--bg-surface, #fff);
  cursor: pointer;
  font-family: inherit;
  font-size: 12px;
  font-weight: 500;
  transition: all 0.2s ease;
}

.agent-toggle-btn:hover {
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
}

.agent-toggle-track {
  position: relative;
  width: 32px;
  height: 18px;
  border-radius: 9px;
  background: var(--bg-muted, #e5e7eb);
  transition: background 0.2s ease;
  flex-shrink: 0;
}

.agent-toggle-on .agent-toggle-track {
  background: var(--success, #10b981);
}

.agent-toggle-off .agent-toggle-track {
  background: var(--text-tertiary, #9ca3af);
}

.agent-toggle-thumb {
  position: absolute;
  top: 2px;
  left: 2px;
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: #fff;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.15);
  transition: transform 0.2s ease;
}

.agent-toggle-on .agent-toggle-thumb {
  transform: translateX(14px);
}

.agent-toggle-label {
  color: var(--text-secondary, #6b7280);
  user-select: none;
}

.agent-toggle-on .agent-toggle-label {
  color: var(--success, #10b981);
}

.agent-toggle-off .agent-toggle-label {
  color: var(--text-tertiary, #9ca3af);
}
</style>
