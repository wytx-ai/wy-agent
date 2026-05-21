<template>
  <div class="share-modal-overlay" @click="$emit('close')">
    <div class="share-modal-container" @click.stop>
      <div class="share-modal-header">
        <h2 class="share-modal-title">分享智能体</h2>
        <button class="share-modal-close" @click="$emit('close')">&times;</button>
      </div>

      <div v-if="loading" class="share-modal-loading">加载中...</div>

      <div v-else class="share-modal-body">
        <div class="share-modal-hint">选择可使用此智能体的用户和用户组，未分配时仅创建者可用</div>

        <!-- 用户组权限 -->
        <div class="share-section">
          <label class="share-section-label">用户组</label>
          <div v-if="groups.length > 0" class="perm-group-list">
            <div v-for="group in groups" :key="group.id" class="perm-group-card">
              <div class="perm-group-header" @click="toggleGroupExpand(group.id)">
                <input
                  type="checkbox"
                  :checked="selectedGroupIds.includes(group.id)"
                  @change.stop="toggleGroup(group.id, $event.target.checked)"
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
          <div v-else class="share-empty-hint">暂无用户组</div>
        </div>

        <!-- 用户权限 -->
        <div class="share-section">
          <label class="share-section-label">用户</label>
          <div v-if="users.length > 0">
            <div class="perm-user-search">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg>
              <input v-model="userSearch" type="text" placeholder="搜索用户名或姓名..." />
            </div>
            <div class="user-checkbox-list">
              <label v-for="user in filteredUsers" :key="user.id" class="user-checkbox-item">
                <input
                  type="checkbox"
                  :checked="selectedUserIds.includes(user.id)"
                  @change="toggleUser(user.id, $event.target.checked)"
                />
                <span class="user-checkbox-name">{{ user.username }}</span>
                <span class="user-checkbox-detail">{{ user.full_name || '' }}</span>
                <span v-if="user.group_name" class="user-checkbox-group">{{ user.group_name }}</span>
              </label>
              <div v-if="filteredUsers.length === 0" class="perm-no-result">无匹配用户</div>
            </div>
          </div>
          <div v-else class="share-empty-hint">暂无用户</div>
        </div>
      </div>

      <div class="share-modal-footer">
        <button class="share-btn share-btn-cancel" @click="$emit('close')">取消</button>
        <button class="share-btn share-btn-save" :disabled="saving" @click="savePermissions">
          <span v-if="saving" class="btn-spinner"></span>
          {{ saving ? '保存中...' : '保存' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import api from '../api/index.js'

const props = defineProps({
  profileId: { type: [Number, String], required: true },
  admin: { type: Boolean, default: false }
})

const emit = defineEmits(['close', 'saved', 'error'])

const loading = ref(true)
const saving = ref(false)
const users = ref([])
const groups = ref([])
const selectedUserIds = ref([])
const selectedGroupIds = ref([])
const userSearch = ref('')
const expandedGroups = ref([])

const filteredUsers = computed(() => {
  if (!userSearch.value.trim()) return users.value
  const q = userSearch.value.trim().toLowerCase()
  return users.value.filter(u =>
    (u.username && u.username.toLowerCase().includes(q)) ||
    (u.full_name && u.full_name.toLowerCase().includes(q))
  )
})

const getGroupUsers = (groupId) => users.value.filter(u => u.group_id === groupId)
const getGroupUserCount = (groupId) => users.value.filter(u => u.group_id === groupId).length

const toggleGroupExpand = (groupId) => {
  const idx = expandedGroups.value.indexOf(groupId)
  if (idx === -1) expandedGroups.value.push(groupId)
  else expandedGroups.value.splice(idx, 1)
}

const toggleGroup = (groupId, checked) => {
  if (checked) {
    if (!selectedGroupIds.value.includes(groupId)) selectedGroupIds.value.push(groupId)
  } else {
    selectedGroupIds.value = selectedGroupIds.value.filter(id => id !== groupId)
  }
}

const toggleUser = (userId, checked) => {
  if (checked) {
    if (!selectedUserIds.value.includes(userId)) selectedUserIds.value.push(userId)
  } else {
    selectedUserIds.value = selectedUserIds.value.filter(id => id !== userId)
  }
}

const loadData = async () => {
  loading.value = true
  try {
    const permUrl = props.admin
      ? `/admin/agent-profiles/${props.profileId}/permissions`
      : `/agent-profiles/my/${props.profileId}/permissions`
    const [optionsRes, permRes] = await Promise.all([
      api.get('/agent-profiles/options/users'),
      api.get(permUrl)
    ])
    users.value = optionsRes.data.users || []
    groups.value = optionsRes.data.groups || []
    selectedUserIds.value = permRes.data.user_ids || []
    selectedGroupIds.value = permRes.data.group_ids || []
  } catch (e) {
    console.error('加载分享数据失败:', e)
    emit('error', e.response?.data?.detail || e.message || '加载分享数据失败')
  } finally {
    loading.value = false
  }
}

const savePermissions = async () => {
  saving.value = true
  try {
    const permUrl = props.admin
      ? `/admin/agent-profiles/${props.profileId}/permissions`
      : `/agent-profiles/my/${props.profileId}/permissions`
    await api.put(permUrl, {
      user_ids: selectedUserIds.value,
      group_ids: selectedGroupIds.value
    })
    emit('saved')
    emit('close')
  } catch (e) {
    console.error('保存权限失败:', e)
    emit('error', e.response?.data?.detail || e.message || '保存权限失败')
  } finally {
    saving.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.share-modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 200;
  animation: fadeIn 0.15s ease;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

.share-modal-container {
  background: var(--bg-surface);
  border-radius: var(--radius-lg);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
  width: 520px;
  max-width: 95vw;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  animation: slideUp 0.2s ease;
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

.share-modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-light);
}

.share-modal-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  margin: 0;
}

.share-modal-close {
  background: none;
  border: none;
  font-size: 22px;
  color: var(--text-tertiary);
  cursor: pointer;
  padding: 0;
  line-height: 1;
}

.share-modal-close:hover {
  color: var(--text-primary);
}

.share-modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.share-modal-hint {
  color: var(--text-tertiary);
  font-size: 12px;
  font-style: italic;
}

.share-modal-loading {
  text-align: center;
  padding: 40px 0;
  color: var(--text-tertiary);
  font-size: 13px;
}

.share-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.share-section-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-primary);
}

.share-empty-hint {
  color: var(--text-tertiary);
  font-size: 13px;
}

.share-modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 20px;
  border-top: 1px solid var(--border-light);
}

.share-btn {
  padding: 6px 18px;
  border-radius: var(--radius-md);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  font-family: inherit;
  transition: all var(--t-fast);
  display: flex;
  align-items: center;
  gap: 6px;
}

.share-btn-cancel {
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
}

.share-btn-cancel:hover {
  background: var(--bg-muted);
}

.share-btn-save {
  background: var(--gradient-primary);
  border: none;
  color: white;
}

.share-btn-save:hover {
  opacity: 0.9;
  box-shadow: 0 2px 8px rgba(124, 58, 237, 0.3);
}

.share-btn-save:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* ── Reuse permission panel styles from AgentManagementTab ── */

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
</style>
