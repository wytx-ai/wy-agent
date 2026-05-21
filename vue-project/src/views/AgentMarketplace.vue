<template>
  <div class="marketplace-page">
    <!-- Top nav -->
    <header class="marketplace-header">
      <div class="marketplace-header-left">
        <div class="marketplace-logo-wrap">
          <img src="/wy-agent-mark.svg" :alt="TEXTS.app.brand" class="marketplace-logo-img" />
        </div>
        <h1 class="marketplace-brand">{{ TEXTS.app.title }}</h1>
      </div>
      <div class="marketplace-header-right">
        <div v-if="authStore.userRole === 'admin'" class="admin-avatar-wrap" @click.stop="showAdminDropdown = !showAdminDropdown">
          <span class="marketplace-user-avatar admin-avatar-clickable">{{ authStore.username ? authStore.username.charAt(0).toUpperCase() : 'U' }}</span>
          <span class="marketplace-user-name">{{ authStore.username }}</span>
          <svg class="admin-avatar-arrow" :class="{ open: showAdminDropdown }" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"></polyline></svg>
          <!-- Admin dropdown -->
          <div v-if="showAdminDropdown" class="admin-dropdown">
            <div class="admin-dropdown-item" @click="openUserSettings">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle><path d="M23 21v-2a4 4 0 0 0-3-3.87"></path><path d="M16 3.13a4 4 0 0 1 0 7.75"></path></svg>
              用户管理
            </div>
            <div class="admin-dropdown-item" @click="openMcpSettings">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="2" width="20" height="8" rx="2" ry="2"></rect><rect x="2" y="14" width="20" height="8" rx="2" ry="2"></rect><line x1="6" y1="6" x2="6.01" y2="6"></line><line x1="6" y1="18" x2="6.01" y2="18"></line></svg>
              MCP 管理
            </div>
            <div class="admin-dropdown-item" @click="openAgentSettings">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 2a4 4 0 0 1 4 4v2a4 4 0 0 1-8 0V6a4 4 0 0 1 4-4z"></path><path d="M6 21v-2a6 6 0 0 1 12 0v2"></path><circle cx="12" cy="6" r="1"></circle></svg>
              智能体管理
            </div>
            <div class="admin-dropdown-item" @click="openSkillSettings">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>
              技能管理
            </div>
            <div class="admin-dropdown-item" @click="openAgentConfigSettings">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
              Agent 配置
            </div>
            <div class="admin-dropdown-item" @click="openMonitorSettings">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline></svg>
              运营监控
            </div>
            <div class="admin-dropdown-divider"></div>
            <div class="admin-dropdown-item admin-dropdown-danger" @click="logout">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
              退出登录
            </div>
          </div>
        </div>
        <div v-else class="admin-avatar-wrap" @click.stop="showUserDropdown = !showUserDropdown">
          <span class="marketplace-user-avatar">{{ authStore.username ? authStore.username.charAt(0).toUpperCase() : 'U' }}</span>
          <span class="marketplace-user-name">{{ authStore.username }}</span>
          <svg class="admin-avatar-arrow" :class="{ open: showUserDropdown }" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="6 9 12 15 18 9"></polyline></svg>
          <div v-if="showUserDropdown" class="admin-dropdown">
            <div class="admin-dropdown-item admin-dropdown-danger" @click="logout">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
              退出登录
            </div>
          </div>
        </div>
        <router-link to="/" class="marketplace-chat-link">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
          </svg>
          进入对话
        </router-link>
      </div>
    </header>

    <!-- Search + filter -->
    <div class="marketplace-toolbar">
      <div class="marketplace-search-wrap">
        <svg class="marketplace-search-icon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="11" cy="11" r="8"></circle>
          <path d="M21 21l-4.35-4.35"></path>
        </svg>
        <input
          v-model="searchQuery"
          type="text"
          class="marketplace-search-input"
          placeholder="搜索智能体..."
        />
      </div>
      <div class="marketplace-filters">
        <button
          v-for="tab in filterTabs"
          :key="tab.key"
          class="filter-tab"
          :class="{ active: activeFilter === tab.key }"
          @click="activeFilter = tab.key"
        >
          {{ tab.label }}
        </button>
      </div>
    </div>

    <!-- Agent grid -->
    <div class="marketplace-content">
      <!-- Loading skeleton -->
      <div v-if="isLoading" class="marketplace-grid">
        <div v-for="n in 6" :key="`skel-${n}`" class="agent-card-skeleton">
          <div class="skeleton-icon"></div>
          <div class="skeleton-line w70"></div>
          <div class="skeleton-line w100"></div>
          <div class="skeleton-line w50"></div>
        </div>
      </div>

      <div v-else class="marketplace-grid">
        <!-- Create card -->
        <div class="create-agent-card" @click="router.push('/agent/create')">
          <div class="create-agent-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
              <circle cx="12" cy="12" r="10"></circle>
              <path d="M12 8v8M8 12h8"></path>
            </svg>
          </div>
          <h3 class="create-agent-title">创建我的智能体</h3>
          <p class="create-agent-desc">自定义一个专属于你的AI助手</p>
        </div>

        <!-- Agent cards -->
        <AgentCard
          v-for="agent in filteredAgents"
          :key="agent.id"
          :agent="agent"
          :is-owner="agent.created_by === currentUserId"
          @start-chat="startChatWithAgent"
          @edit="(agent) => router.push(`/agent/${agent.id}/edit`)"
          @delete="deleteAgent"
          @share="(agent) => { shareAgent = agent }"
        />
      </div>

      <!-- Empty state -->
      <div v-if="!isLoading && filteredAgents.length === 0" class="marketplace-empty">
        <span class="marketplace-empty-icon">🔍</span>
        <p>没有找到匹配的智能体</p>
      </div>
    </div>

    <!-- Admin Settings Panels (independent modals) -->
    <AdminSettingsPanel
      v-if="showUserSettings"
      current-tab="users"
      :user-modal-mode="userModalMode"
      :users="users"
      :current-user="currentUser"
      :current-user-id="currentUserId"
      :current-group="currentGroup"
      :user-form="userForm"
      :user-groups="userGroups"
      :group-form="groupForm"
      :password-form="passwordForm"
      @close="closeUserSettings"
      @user-open-create="openUserCreate"
      @user-open-edit="openUserEdit"
      @user-save="saveUser"
      @user-delete="handleDeleteUser"
      @user-toggle-active="toggleUserActive"
      @user-reset-password="openResetPassword"
      @user-confirm-reset-password="resetPassword"
      @user-back-to-list="backToUserList"
      @user-show-groups="showGroups"
      @group-open-create="openGroupCreate"
      @group-open-edit="openGroupEdit"
      @group-save="saveGroup"
      @group-delete="deleteGroup"
      @group-back-to-list="backToGroupList"
      @update:user-form="Object.assign(userForm, $event)"
      @update:group-form="Object.assign(groupForm, $event)"
      @update:password-form="Object.assign(passwordForm, $event)"
    />

    <AdminSettingsPanel
      v-if="showMcpSettings"
      current-tab="mcp"
      :mcp-modal-mode="mcpModalMode"
      :mcp-servers="mcpServers"
      :current-mcp-server="currentMcpServer"
      :mcp-form="mcpForm"
      :test-status="testStatus"
      :test-message="testMessage"
      :mcp-tools="mcpTools"
      :selected-tool="selectedTool"
      :tool-params="toolParams"
      :tool-result="toolResult"
      :tool-loading="toolLoading"
      :all-users="mcpAllUsers"
      :all-user-groups="mcpAllUserGroups"
      :mcp-perm-user-ids="mcpPermUserIds"
      :mcp-perm-group-ids="mcpPermGroupIds"
      :tool-descriptions="toolDescriptions"
      :tool-desc-loading="toolDescLoading"
      :tool-desc-server-tools="toolDescServerTools"
      :tool-desc-tools-loading="toolDescToolsLoading"
      @close="closeMcpSettings"
      @mcp-open-create="openCreateForm"
      @mcp-open-edit="openEditForm"
      @mcp-open-test="openTestPanel"
      @mcp-open-permissions="openPermissionsPanel"
      @mcp-open-tool-descriptions="openToolDescriptions"
      @mcp-delete="deleteMcpServer"
      @mcp-toggle-active="toggleMcpServerActive"
      @mcp-save="saveMcpServer"
      @mcp-back-to-list="backToList"
      @mcp-test-connection="testConnection"
      @mcp-load-tools="loadTools"
      @mcp-select-tool="selectToolForTest"
      @mcp-call-tool="callTool"
      @update:mcp-form="Object.assign(mcpForm, $event)"
      @mcp-toggle-perm-user="togglePermUser($event.userId, $event.checked)"
      @mcp-toggle-perm-group="togglePermGroup($event.groupId, $event.checked)"
      @mcp-save-permissions="currentMcpServer && saveMcpPermissions(currentMcpServer.id)"
      @mcp-save-tool-descriptions="saveToolDescriptions"
      @mcp-skip-tool-descriptions="skipToolDescriptions"
      @mcp-load-tool-descriptions="loadToolDescriptions"
      @update:tool-descriptions="Object.assign(toolDescriptions, $event)"
    />

    <AdminSettingsPanel
      v-if="showAgentSettings"
      current-tab="agents"
      :agent-profile-modal-mode="agentProfileModalMode"
      :agent-profiles="agentProfiles"
      :current-agent-profile="currentAgentProfile"
      :agent-perm-all-users="agentPermAllUsers"
      :agent-perm-all-user-groups="agentPermAllUserGroups"
      :agent-perm-user-ids="agentPermUserIds"
      :agent-perm-group-ids="agentPermGroupIds"
      @close="closeAgentSettings"
      @agent-open-permissions="openAgentPermissionsPanel"
      @agent-delete="deleteAgentProfile"
      @agent-toggle-active="toggleAgentProfileActive"
      @agent-back-to-list="backToAgentList"
      @agent-toggle-perm-user="toggleAgentPermUser($event.userId, $event.checked)"
      @agent-toggle-perm-group="toggleAgentPermGroup($event.groupId, $event.checked)"
      @agent-save-permissions="currentAgentProfile && saveAgentProfilePermissions(currentAgentProfile.id)"
    />

    <AdminSettingsPanel
      v-if="showSkillSettings"
      current-tab="skills"
      :skill-modal-mode="skillModalMode"
      :skill-list="skillList"
      :skill-form="skillForm"
      @close="closeSkillSettings"
      @skill-open-create="openSkillCreateForm"
      @skill-open-edit="openSkillEditForm"
      @skill-delete="deleteSkill"
      @skill-toggle-active="toggleSkillActive"
      @skill-save="saveSkill"
      @skill-back-to-list="backToSkillList"
      @update:skill-form="Object.assign(skillForm, $event)"
    />

    <AdminSettingsPanel
      v-if="showAgentConfigSettings"
      current-tab="config"
      :config-modal-mode="configModalMode"
      :agent-configs="agentConfigs"
      :config-edit-values="configEditValues"
      :config-loading="configLoading"
      :test-llm-status="testLlmStatus"
      :test-llm-message="testLlmMessage"
      @close="closeAgentConfigSettings"
      @config-enter-edit="enterConfigEdit"
      @config-cancel-edit="cancelConfigEdit"
      @config-save="saveAgentConfig"
      @update:config-edit-values="Object.assign(configEditValues, $event)"
      @config-test-llm="testLlm"
    />

    <!-- Agent share modal -->
    <AgentShareModal
      v-if="shareAgent"
      :profile-id="shareAgent.id"
      @close="shareAgent = null"
      @error="toastRef?.error($event)"
      @saved="toastRef?.success('分享设置已保存')"
    />

    <!-- Generic alert/confirm modal -->
    <Modal
      v-model:show="showModal"
      :title="modalTitle"
      :message="modalMessage"
      :details="modalDetails"
      :icon="modalIcon"
      :show-cancel="modalShowCancel"
      :confirm-text="modalConfirmText"
      :cancel-text="modalCancelText"
      @confirm="handleModalConfirm"
      @cancel="handleModalCancel"
    />

    <!-- Toast -->
    <ToastNotification ref="toastRef" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useUserManagement } from '../composables/useUserManagement'
import { useMcpManagement } from '../composables/useMcpManagement'
import { useAgentProfileManagement } from '../composables/useAgentProfileManagement'
import { useSkillManagement } from '../composables/useSkillManagement'
import { useAgentConfigManagement } from '../composables/useAgentConfigManagement'
import { TEXTS } from '../constants/texts'
import api from '../api/index.js'
import AgentCard from '../components/AgentCard.vue'
import AgentShareModal from '../components/AgentShareModal.vue'
import ToastNotification from '../components/ToastNotification.vue'
import Modal from '../components/Modal.vue'
import AdminSettingsPanel from '../components/admin/AdminSettingsPanel.vue'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const toastRef = ref(null)

const searchQuery = ref('')
const activeFilter = ref('all')
const isLoading = ref(false)
const showAdminDropdown = ref(false)
const showUserDropdown = ref(false)
const allAgents = ref([])
const myAgents = ref([])
const shareAgent = ref(null)

const filterTabs = [
  { key: 'all', label: '全部' },
  { key: 'official', label: '系统' },
  { key: 'mine', label: '我的' }
]

const currentUserId = computed(() => {
  // Extract user_id from JWT token
  try {
    const payload = JSON.parse(atob(authStore.token.split('.')[1]))
    return payload.user_id
  } catch { return null }
})

const filteredAgents = computed(() => {
  let list = allAgents.value
  if (activeFilter.value === 'all') {
    // "全部"：已发布的所有智能体 + 自己的草稿（去重）
    const publishedIds = new Set(list.map(a => a.id))
    const myDrafts = myAgents.value.filter(a => a.status === 'draft' && !publishedIds.has(a.id))
    list = [...myDrafts, ...list]
  } else if (activeFilter.value === 'official') {
    list = list.filter(a => a.is_system)
  } else if (activeFilter.value === 'mine') {
    list = myAgents.value
  }
  if (searchQuery.value.trim()) {
    const q = searchQuery.value.toLowerCase()
    list = list.filter(a =>
      a.name.toLowerCase().includes(q) ||
      (a.description || '').toLowerCase().includes(q)
    )
  }
  return list
})

// ── Alert / Confirm ──
const showModal = ref(false)
const modalTitle = ref('提示')
const modalMessage = ref('')
const modalDetails = ref(null)
const modalIcon = ref('')
const modalShowCancel = ref(false)
const modalConfirmText = ref('确定')
const modalCancelText = ref('取消')
const modalCallback = ref(null)

const showAlert = (message, title = '提示', icon = '') => {
  modalTitle.value = title; modalMessage.value = message; modalIcon.value = icon
  modalShowCancel.value = false; modalCallback.value = null; showModal.value = true
}

const showConfirm = (message, title = '确认', icon = '❓') => {
  modalTitle.value = title; modalMessage.value = message; modalIcon.value = icon
  modalShowCancel.value = true; modalCallback.value = null; showModal.value = true
  return new Promise((resolve) => { modalCallback.value = resolve })
}

const handleModalConfirm = () => { if (modalCallback.value) modalCallback.value(true) }
const handleModalCancel = () => { if (modalCallback.value) modalCallback.value(false) }

// ── Composables ──
const {
  userModalMode, users, currentUser, userForm,
  userGroups, groupForm, currentGroup, passwordForm,
  loadUsers, openUserCreate, openUserEdit, saveUser, deleteUser, toggleUserActive,
  openResetPassword, resetPassword,
  loadUserGroups, showGroups, openGroupCreate, openGroupEdit, saveGroup, deleteGroup,
  backToUserList, backToGroupList,
} = useUserManagement({ showAlert, showConfirm })

const {
  mcpModalMode, mcpServers, currentMcpServer, mcpForm,
  testStatus, testMessage, mcpTools, selectedTool, toolParams, toolResult, toolLoading,
  loadMcpServers, openCreateForm, openEditForm, saveMcpServer, deleteMcpServer,
  toggleMcpServerActive, openTestPanel, testConnection, loadTools, selectToolForTest,
  callTool, backToList,
  allUsers: mcpAllUsers, allUserGroups: mcpAllUserGroups,
  mcpPermUserIds, mcpPermGroupIds,
  openPermissionsPanel, saveMcpPermissions, togglePermUser, togglePermGroup,
  toolDescriptions, toolDescLoading, toolDescServerTools, toolDescToolsLoading,
  openToolDescriptions, loadToolDescriptions, saveToolDescriptions, skipToolDescriptions,
} = useMcpManagement({ showAlert, showConfirm })

const {
  agentProfileModalMode, agentProfiles, currentAgentProfile,
  loadAgentProfiles,
  deleteAgentProfile, toggleAgentProfileActive,
  backToList: backToAgentList,
  agentPermAllUsers, agentPermAllUserGroups,
  agentPermUserIds, agentPermGroupIds,
  openAgentPermissionsPanel, saveAgentProfilePermissions,
  toggleAgentPermUser, toggleAgentPermGroup,
} = useAgentProfileManagement({ showAlert, showConfirm })

const {
  skillModalMode, skills: skillList, skillForm,
  loadSkills, openCreateForm: openSkillCreateForm, openEditForm: openSkillEditForm,
  saveSkill, deleteSkill, toggleSkillActive, backToList: backToSkillList,
} = useSkillManagement({ showAlert, showConfirm })

const {
  configModalMode, configs: agentConfigs, editValues: configEditValues, loading: configLoading,
  loadAgentConfig, enterEdit: enterConfigEdit, cancelEdit: cancelConfigEdit, saveAgentConfig,
  testLlmStatus, testLlmMessage, testLlm,
} = useAgentConfigManagement({ showAlert })

// ── Admin settings (independent modals) ──
const showUserSettings = ref(false)
const showMcpSettings = ref(false)
const showAgentSettings = ref(false)
const showSkillSettings = ref(false)
const showAgentConfigSettings = ref(false)
const openUserSettings = async () => {
  showAdminDropdown.value = false
  showUserSettings.value = true
  await Promise.all([loadUsers(), loadUserGroups()])
  if (router.currentRoute.value.name !== 'AdminSettings') router.push({ name: 'AdminSettings' })
}

const openMcpSettings = async () => {
  showAdminDropdown.value = false
  showMcpSettings.value = true
  loadMcpServers()
  if (router.currentRoute.value.name !== 'AdminSettingsMcp') router.push({ name: 'AdminSettingsMcp' })
}

const openAgentSettings = async () => {
  showAdminDropdown.value = false
  showAgentSettings.value = true
  loadAgentProfiles()
  if (router.currentRoute.value.name !== 'AdminSettingsAgents') router.push({ name: 'AdminSettingsAgents' })
}

const openSkillSettings = async () => {
  showAdminDropdown.value = false
  showSkillSettings.value = true
  loadSkills()
  if (router.currentRoute.value.name !== 'AdminSettingsSkills') router.push({ name: 'AdminSettingsSkills' })
}

const closeUserSettings = () => {
  showUserSettings.value = false
  if (router.currentRoute.value.name === 'AdminSettings') router.replace({ name: 'AgentMarketplace' })
}

const closeMcpSettings = () => {
  showMcpSettings.value = false
  if (router.currentRoute.value.name === 'AdminSettingsMcp') router.replace({ name: 'AgentMarketplace' })
}

const closeAgentSettings = () => {
  showAgentSettings.value = false
  if (router.currentRoute.value.name === 'AdminSettingsAgents') router.replace({ name: 'AgentMarketplace' })
}

const closeSkillSettings = () => {
  showSkillSettings.value = false
  if (router.currentRoute.value.name === 'AdminSettingsSkills') router.replace({ name: 'AgentMarketplace' })
}

const openAgentConfigSettings = async () => {
  showAdminDropdown.value = false
  showAgentConfigSettings.value = true
  loadAgentConfig()
  if (router.currentRoute.value.name !== 'AdminSettingsAgentConfig') router.push({ name: 'AdminSettingsAgentConfig' })
}

const closeAgentConfigSettings = () => {
  showAgentConfigSettings.value = false
  if (router.currentRoute.value.name === 'AdminSettingsAgentConfig') router.replace({ name: 'AgentMarketplace' })
}

const openMonitorSettings = () => {
  showAdminDropdown.value = false
  router.push({ name: 'AdminMonitor' })
}

// ── User management event handlers ──
const handleDeleteUser = (user) => {
  if (user.id === currentUserId.value) { showAlert('不能删除自己的账户'); return }
  deleteUser(user.id, user.username)
}

// ── Agent CRUD (marketplace) ──

const loadAgents = async () => {
  isLoading.value = true
  try {
    const [activeRes, myRes] = await Promise.all([
      api.get('/agent-profiles'),
      api.get('/agent-profiles/my')
    ])
    allAgents.value = activeRes.data.profiles || []
    myAgents.value = myRes.data.profiles || []
  } catch (e) {
    console.error('加载智能体列表失败:', e)
    toastRef.value?.error(e.response?.data?.detail || e.message || '加载智能体列表失败')
  } finally {
    isLoading.value = false
  }
}

const startChatWithAgent = async (agent) => {
  // Navigate to chat page with agent in query param
  router.push({ path: '/', query: { agent: agent.id } })
}

const deleteAgent = async (agent) => {
  const confirmed = await showConfirm(`确定要删除智能体「${agent.name}」吗？`, '删除确认', '🗑️')
  if (!confirmed) return
  try {
    await api.delete(`/agent-profiles/my/${agent.id}`)
    toastRef.value?.success('智能体已删除')
    await loadAgents()
  } catch (e) {
    const msg = e.response?.data?.detail || '删除失败'
    toastRef.value?.error(msg)
  }
}

const logout = () => {
  authStore.logout()
  router.push('/login')
}

const closeDropdown = () => { showAdminDropdown.value = false; showUserDropdown.value = false }

onMounted(async () => {
  document.addEventListener('click', closeDropdown)
  if (!authStore.checkAuth()) {
    router.push('/login')
    return
  }
  await loadAgents()

  // Handle admin settings routes
  const openSettingsByTab = {
    AdminSettings: openUserSettings,
    AdminSettingsMcp: openMcpSettings,
    AdminSettingsAgents: openAgentSettings,
    AdminSettingsSkills: openSkillSettings,
    AdminSettingsAgentConfig: openAgentConfigSettings
  }
  if (authStore.userRole === 'admin' && openSettingsByTab[route.name]) {
    await openSettingsByTab[route.name]()
  }

  watch(() => route.name, async (newName) => {
    if (openSettingsByTab[newName] && authStore.userRole === 'admin') {
      const showMap = {
        AdminSettings: showUserSettings,
        AdminSettingsMcp: showMcpSettings,
        AdminSettingsAgents: showAgentSettings,
        AdminSettingsSkills: showSkillSettings,
        AdminSettingsAgentConfig: showAgentConfigSettings
      }
      if (!showMap[newName].value) {
        await openSettingsByTab[newName]()
      }
    }
  })
})

onUnmounted(() => {
  document.removeEventListener('click', closeDropdown)
})
</script>

<style scoped>
.marketplace-page {
  min-height: 100vh;
  background: var(--bg-base);
  display: flex;
  flex-direction: column;
}

/* Header */
.marketplace-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 32px;
  height: 56px;
  background: var(--bg-surface);
  border-bottom: 1px solid var(--border-light);
  position: sticky;
  top: 0;
  z-index: 10;
}

.marketplace-header-left {
  display: flex;
  align-items: center;
  gap: 0;
}

.marketplace-logo-wrap {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.marketplace-logo-img {
  height: 32px;
  width: auto;
}

.marketplace-brand {
  font-size: 14px;
  font-weight: 700;
  color: var(--primary);
  letter-spacing: 0.01em;
  margin-left: 10px;
  padding-left: 10px;
  border-left: 1px solid var(--border-default);
  line-height: 1;
}

.marketplace-header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.marketplace-user {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: var(--text-secondary);
}

.marketplace-user-avatar {
  width: 28px;
  height: 28px;
  background: var(--gradient-primary);
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
}

.marketplace-chat-link {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  background: var(--gradient-primary);
  color: white;
  text-decoration: none;
  border-radius: var(--radius-full);
  font-size: 13px;
  font-weight: 500;
  transition: all var(--t-fast);
}

.marketplace-chat-link:hover {
  opacity: 0.9;
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);
}

/* Admin avatar dropdown */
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
  background: var(--bg-muted);
}

.admin-avatar-clickable {
  flex-shrink: 0;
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
  z-index: 100;
  animation: dropdownIn 0.15s ease;
}

@keyframes dropdownIn {
  from { opacity: 0; transform: translateY(-4px); }
  to { opacity: 1; transform: translateY(0); }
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

/* Toolbar */
.marketplace-toolbar {
  padding: 20px 32px 12px;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.marketplace-search-wrap {
  position: relative;
  flex: 1;
  max-width: 400px;
}

.marketplace-search-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-tertiary);
  pointer-events: none;
}

.marketplace-search-input {
  width: 100%;
  padding: 10px 12px 10px 38px;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);
  font-size: 14px;
  background: var(--bg-surface);
  color: var(--text-primary);
  outline: none;
  transition: all var(--t-fast);
  font-family: var(--font-sans);
}

.marketplace-search-input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.08);
}

.marketplace-filters {
  display: flex;
  gap: 4px;
  background: var(--bg-muted);
  border-radius: var(--radius-full);
  padding: 3px;
}

.filter-tab {
  padding: 6px 16px;
  border: none;
  background: transparent;
  border-radius: var(--radius-full);
  font-size: 13px;
  font-weight: 500;
  color: var(--text-tertiary);
  cursor: pointer;
  transition: all var(--t-fast);
  font-family: var(--font-sans);
}

.filter-tab.active {
  background: var(--bg-surface);
  color: var(--text-primary);
  box-shadow: var(--shadow-sm);
}

.filter-tab:hover:not(.active) {
  color: var(--text-secondary);
}

/* Grid */
.marketplace-content {
  flex: 1;
  padding: 12px 32px 32px;
}

.marketplace-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

/* Create card */
.create-agent-card {
  background: var(--bg-surface);
  border: 2px dashed var(--border-default);
  border-radius: var(--radius-lg);
  padding: 28px 20px;
  cursor: pointer;
  transition: all var(--t-fast);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 10px;
  min-height: 180px;
}

.create-agent-card:hover {
  border-color: var(--primary);
  background: var(--primary-50);
}

.create-agent-icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--primary-50);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--primary);
  transition: all var(--t-fast);
}

.create-agent-card:hover .create-agent-icon {
  background: var(--gradient-primary);
  color: white;
  transform: scale(1.05);
}

.create-agent-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.create-agent-desc {
  font-size: 13px;
  color: var(--text-tertiary);
}

/* Skeleton */
.agent-card-skeleton {
  background: var(--bg-surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.skeleton-icon {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md);
  background: linear-gradient(90deg, var(--bg-muted) 25%, var(--bg-subtle) 50%, var(--bg-muted) 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}

.skeleton-line {
  height: 14px;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--bg-muted) 25%, var(--bg-subtle) 50%, var(--bg-muted) 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}

.w70 { width: 70%; }
.w100 { width: 100%; }
.w50 { width: 50%; }

@keyframes shimmer {
  0% { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}

/* Empty state */
.marketplace-empty {
  text-align: center;
  padding: 60px 20px;
  color: var(--text-tertiary);
}

.marketplace-empty-icon {
  font-size: 40px;
  display: block;
  margin-bottom: 12px;
}

/* Responsive */
@media (max-width: 767px) {
  .marketplace-header {
    padding: 0 16px;
    height: 48px;
  }
  .marketplace-brand {
    display: none;
  }
  .marketplace-user-name {
    display: none;
  }
  .marketplace-toolbar {
    padding: 12px 16px 8px;
    flex-direction: column;
    align-items: stretch;
  }
  .marketplace-search-wrap {
    max-width: none;
  }
  .marketplace-content {
    padding: 8px 16px 24px;
  }
  .marketplace-grid {
    grid-template-columns: 1fr;
  }
}

@media (min-width: 768px) and (max-width: 1023px) {
  .marketplace-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
