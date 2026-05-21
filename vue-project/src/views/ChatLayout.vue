<!--
  聊天页面主入口（路由 "/" 指向此组件）。
  负责整体布局编排：侧边栏(AppSidebar)、聊天区(ChatArea)、弹窗等。
  聊天消息的渲染和输入交互在 components/ChatArea.vue 中实现。
-->
<template>
  <div class="container">
    <!-- Mobile sidebar backdrop -->
    <div
      class="sidebar-backdrop"
      :class="{ visible: sidebarOpen }"
      @click="sidebarOpen = false"
    ></div>

    <!-- Sidebar -->
    <AppSidebar
      :is-open="sidebarOpen"
      :conversations="isAdminViewMode ? adminConversations : chatStore.conversations"
      :search-results="searchResults"
      :current-conversation-id="chatStore.currentConversationId"
      :current-agent-id="currentAgentId"
      :current-agent-name="currentConversationAgent?.name || ''"
      :username="isAdminViewMode ? adminViewUsername : authStore.username"
      :is-loading="isLoadingConversations"
      :readonly="isAdminViewMode"
      @new-conversation="handleNewConversation"
      @select-conversation="onSelectConversation"
      @delete-conversation="deleteConversation"
      @search="searchConversations"
      @clear-search="clearSearch"
      @sign-out="logout"
    />

    <!-- Main chat area -->
    <ChatArea
      ref="chatAreaRef"
      :messages="displayMessages"
      :current-chat-title="currentChatTitle"
      :is-generating="isGenerating"
      :is-loading="isInitializing"
      :has-conversation="!!chatStore.currentConversationId"
      :highlight-keyword="chatStore.highlightKeyword"
      :feedback-states="feedbackStates"
      :welcome-title="TEXTS.app.welcomeTitle"
      :welcome-subtitle="TEXTS.app.welcomeSubtitle"
      :current-agent="currentConversationAgent"
      :default-agent="defaultAgentProfile"
      :agents="activeAgentProfiles"
      :is-admin="authStore.userRole === 'admin'"
      :username="authStore.username"
      :restricted-mcp-names="restrictedMcpNames"
      :readonly="isAdminViewMode"
      @send="sendMessage"
      @stop="stopGeneration"
      @toggle-sidebar="sidebarOpen = !sidebarOpen"
      @feedback="handleFeedbackClick"
      @edit="editMessage"
      @switch-agent="handleSwitchAgent"
      @sign-out="logout"
      @open-admin="handleOpenAdmin"
    />

    <!-- Feedback Modal -->
    <FeedbackModal
      :show="showFeedbackModal"
      :feedback-type="feedbackType"
      v-model="feedbackText"
      @update:show="showFeedbackModal = $event"
      @confirm="submitFeedback"
      @cancel="cancelFeedback"
    />

    <!-- Limit Modal -->
    <LimitModal
      :show="showLimitModal"
      :current-usage="currentUsage"
      :daily-limit="dailyLimit"
      @close="closeLimitModal"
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

    <!-- Admin Settings Panels (modals in chat page) -->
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
      @close="showUserSettings = false"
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
      @close="showMcpSettings = false"
      @mcp-open-create="openMcpCreateForm"
      @mcp-open-edit="openMcpEditForm"
      @mcp-open-test="openTestPanel"
      @mcp-open-permissions="openMcpPermissionsPanel"
      @mcp-delete="deleteMcpServer"
      @mcp-toggle-active="toggleMcpServerActive"
      @mcp-save="saveMcpServer"
      @mcp-back-to-list="backToMcpList"
      @mcp-test-connection="testConnection"
      @mcp-load-tools="loadTools"
      @mcp-select-tool="selectToolForTest"
      @mcp-call-tool="callTool"
      @update:mcp-form="Object.assign(mcpForm, $event)"
      @mcp-toggle-perm-user="toggleMcpPermUser($event.userId, $event.checked)"
      @mcp-toggle-perm-group="toggleMcpPermGroup($event.groupId, $event.checked)"
      @mcp-save-permissions="currentMcpServer && saveMcpPermissions(currentMcpServer.id)"
    />

    <AdminSettingsPanel
      v-if="showAgentSettings"
      current-tab="agents"
      :agent-profile-modal-mode="agentProfileModalMode"
      :agent-profiles="agentProfiles"
      :agent-profile-form="agentProfileForm"
      :available-mcp-servers="availableMcpServers"
      :available-skills="availableSkills"
      :current-agent-profile="currentAgentProfile"
      :agent-perm-all-users="agentPermAllUsers"
      :agent-perm-all-user-groups="agentPermAllUserGroups"
      :agent-perm-user-ids="agentPermUserIds"
      :agent-perm-group-ids="agentPermGroupIds"
      @close="showAgentSettings = false"
      @agent-open-create="openAgentCreateForm"
      @agent-open-edit="openAgentEditForm"
      @agent-open-permissions="openAgentPermissionsPanel"
      @agent-delete="deleteAgentProfile"
      @agent-toggle-active="toggleAgentProfileActive"
      @agent-save="saveAgentProfile"
      @agent-back-to-list="backToAgentList"
      @update:agent-profile-form="Object.assign(agentProfileForm, $event)"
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
      @close="showSkillSettings = false"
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
      @close="showAgentConfigSettings = false"
      @config-enter-edit="enterConfigEdit"
      @config-cancel-edit="cancelConfigEdit"
      @config-save="saveAgentConfig"
      @update:config-edit-values="Object.assign(configEditValues, $event)"
      @config-test-llm="testLlm"
    />

    <!-- Toast notifications -->
    <ToastNotification ref="toastRef" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { marked } from 'marked'
import { useAuthStore } from '../stores/auth'
import { useChatStore } from '../stores/chat'
import { useAgentProfileManagement } from '../composables/useAgentProfileManagement'
import { useUserManagement } from '../composables/useUserManagement'
import { useMcpManagement } from '../composables/useMcpManagement'
import { useSkillManagement } from '../composables/useSkillManagement'
import { useAgentConfigManagement } from '../composables/useAgentConfigManagement'
import Modal from '../components/Modal.vue'
import ToastNotification from '../components/ToastNotification.vue'
import AppSidebar from '../components/AppSidebar.vue'
import ChatArea from '../components/ChatArea.vue'
import FeedbackModal from '../components/FeedbackModal.vue'
import LimitModal from '../components/LimitModal.vue'
import AdminSettingsPanel from '../components/admin/AdminSettingsPanel.vue'
import { TEXTS } from '../constants/texts'
import api from '../api/index.js'

// Configure marked
marked.setOptions({
  breaks: true, gfm: true, tables: true, pedantic: false, sanitize: false, smartLists: true, smartypants: false
})

// Stores
const authStore = useAuthStore()
const chatStore = useChatStore()
const router = useRouter()
const route = useRoute()

// ── Core state ──
const sidebarOpen = ref(false)
const currentChatTitle = ref(TEXTS.app.defaultChatTitle)
const isGenerating = ref(false)
const currentAbortController = ref(null)
const currentAssistantContent = ref('')
const lastUserMessage = ref('')
const isLoadingConversations = ref(false)
const isInitializing = ref(true)

// ── Admin readonly view ──
const isAdminViewMode = ref(false)
const adminConversations = ref([])
const adminViewUsername = ref('')
const adminFeedbackTexts = ref({}) // { messageId: 'feedback text' }

// Theme
const isDark = ref(localStorage.getItem('theme') === 'dark')
const toggleTheme = () => {
  isDark.value = !isDark.value
  document.documentElement.setAttribute('data-theme', isDark.value ? 'dark' : '')
  localStorage.setItem('theme', isDark.value ? 'dark' : '')
}

// ── Reactive messages array ──
const displayMessages = ref([])
let msgIdCounter = 0

// ── MCP 权限提示 ──
const restrictedMcpNames = ref([])

const loadMcpAccess = async (agentId) => {
  if (!agentId) { restrictedMcpNames.value = []; return }
  try {
    const response = await api.get(`/agent-profiles/${agentId}/mcp-access`)
    restrictedMcpNames.value = (response.data.restricted || []).map(s => s.name)
  } catch (e) {
    restrictedMcpNames.value = []
  }
}

// Feedback states: { [messageId]: 1 or -1 }
const feedbackStates = ref({})

// ── Search ──
const searchResults = ref([])

const searchConversations = async (query) => {
  if (!query || !query.trim()) { searchResults.value = []; return }
  try {
    const response = await api.post('/conversations/search', { query })
    searchResults.value = response.data.conversations || []
  } catch (error) {
    console.error('搜索失败:', error)
    searchResults.value = []
  }
}

const clearSearch = () => {
  searchResults.value = []
  chatStore.highlightKeyword = ''
}

// ── Agent state ──
const selectedAgent = ref(null)

// Determine current agent ID from selectedAgent, route query, or current conversation
const currentAgentId = computed(() => {
  // 1. Explicitly selected agent
  if (selectedAgent.value) return selectedAgent.value.id
  // 2. Route query param (from redirect or direct link)
  if (route.query.agent) return Number(route.query.agent) || route.query.agent
  // 3. From current conversation
  if (chatStore.currentConversationId) {
    const conv = chatStore.conversations.find(c => c.id === chatStore.currentConversationId)
    if (conv && conv.agent_profile_id) return conv.agent_profile_id
  }
  return null
})

const currentConversationAgent = computed(() => {
  const agentId = currentAgentId.value
  if (agentId) {
    // Try to find full profile from activeAgentProfiles
    const profile = activeAgentProfiles.value.find(p => p.id === agentId)
    if (profile) return { id: profile.id, name: profile.name, icon: profile.icon || '🤖', description: profile.description || '' }
  }
  if (selectedAgent.value) return selectedAgent.value
  if (!chatStore.currentConversationId) return null
  const conv = chatStore.conversations.find(c => c.id === chatStore.currentConversationId)
  if (conv && conv.agent_name) {
    return { id: conv.agent_profile_id, name: conv.agent_name, icon: conv.agent_icon || '🤖', description: '' }
  }
  return null
})

const defaultAgentProfile = computed(() => {
  return activeAgentProfiles.value.find(p => p.is_default) || activeAgentProfiles.value[0] || null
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
  activeAgentProfiles,
  loadActiveAgentProfiles,
  agentProfileModalMode, agentProfiles, currentAgentProfile,
  agentProfileForm, availableMcpServers, availableSkills,
  loadAgentProfiles,
  openCreateForm: openAgentCreateForm, openEditForm: openAgentEditForm,
  saveAgentProfile, deleteAgentProfile, toggleAgentProfileActive,
  backToList: backToAgentList,
  agentPermAllUsers, agentPermAllUserGroups,
  agentPermUserIds, agentPermGroupIds,
  openAgentPermissionsPanel, saveAgentProfilePermissions,
  toggleAgentPermUser, toggleAgentPermGroup,
} = useAgentProfileManagement({ showAlert, showConfirm })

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
  loadMcpServers: loadMcpServerList, openCreateForm: openMcpCreateForm, openEditForm: openMcpEditForm,
  saveMcpServer, deleteMcpServer, toggleMcpServerActive, openTestPanel, testConnection,
  loadTools, selectToolForTest, callTool, backToList: backToMcpList,
  allUsers: mcpAllUsers, allUserGroups: mcpAllUserGroups,
  mcpPermUserIds, mcpPermGroupIds,
  openPermissionsPanel: openMcpPermissionsPanel, saveMcpPermissions,
  togglePermUser: toggleMcpPermUser, togglePermGroup: toggleMcpPermGroup,
} = useMcpManagement({ showAlert, showConfirm })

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

// ── Admin settings state ──
const showUserSettings = ref(false)
const showMcpSettings = ref(false)
const showAgentSettings = ref(false)
const showSkillSettings = ref(false)
const showAgentConfigSettings = ref(false)

const currentUserId = computed(() => {
  try {
    const payload = JSON.parse(atob(authStore.token.split('.')[1]))
    return payload.user_id
  } catch { return null }
})

const handleOpenAdmin = async (tab) => {
  if (tab === 'users') {
    showUserSettings.value = true
    await Promise.all([loadUsers(), loadUserGroups()])
  } else if (tab === 'mcp') {
    showMcpSettings.value = true
    loadMcpServerList()
  } else if (tab === 'agents') {
    showAgentSettings.value = true
    loadAgentProfiles()
  } else if (tab === 'skills') {
    showSkillSettings.value = true
    loadSkills()
  } else if (tab === 'config') {
    showAgentConfigSettings.value = true
    loadAgentConfig()
  } else if (tab === 'monitor') {
    router.push({ name: 'AdminMonitor' })
  }
}

const handleDeleteUser = (user) => {
  if (user.id === currentUserId.value) { showAlert('不能删除自己的账户'); return }
  deleteUser(user.id, user.username)
}

// ── Limit modal ──
const showLimitModal = ref(false)
const currentUsage = ref('')
const dailyLimit = ref('')

const showLimitModalFunc = (message, usage = '', limit = '') => {
  currentUsage.value = usage; dailyLimit.value = limit; showLimitModal.value = true
}
const closeLimitModal = () => { showLimitModal.value = false }

// ── Feedback ──
const showFeedbackModal = ref(false)
const feedbackMessageId = ref(null)
const feedbackText = ref('')
const feedbackType = ref(1)
const toastRef = ref(null)

const handleFeedbackClick = (messageId, type) => {
  if (isAdminViewMode.value) {
    const text = adminFeedbackTexts.value[messageId]
    const currentState = feedbackStates.value[messageId]
    if (currentState) {
      const typeLabel = currentState === 1 ? '点赞' : '点踩'
      showAlert(text || '（无反馈描述）', `用户${typeLabel}反馈`, currentState === 1 ? '👍' : '👎')
    }
    return
  }
  feedbackMessageId.value = messageId; feedbackText.value = ''; feedbackType.value = type
  showFeedbackModal.value = true
}

const submitFeedback = async () => {
  if (!feedbackText.value.trim()) { showAlert(feedbackType.value === 1 ? '请填写反馈内容' : '请填写问题描述', '提示', '⚠️'); return }
  const result = await chatStore.submitFeedback(feedbackMessageId.value, feedbackType.value, feedbackText.value)
  if (result.success) {
    feedbackStates.value[feedbackMessageId.value] = feedbackType.value
    showFeedbackModal.value = false; feedbackText.value = ''
    toastRef.value?.success('感谢您的反馈！')
  } else { showAlert('提交反馈失败: ' + result.error, '反馈失败', '❌') }
}

const cancelFeedback = () => { showFeedbackModal.value = false; feedbackText.value = '' }

// ── Chat / Conversation management ──
const chatAreaRef = ref(null)

const createConversation = async (agentProfileId = null) => {
  currentChatTitle.value = '新对话'; displayMessages.value = []
  await chatStore.createConversation(agentProfileId)
}

const handleNewConversation = async () => {
  if (isAdminViewMode.value) return
  sidebarOpen.value = false
  let agentId = currentAgentId.value
  if (agentId) {
    const profile = activeAgentProfiles.value.find(p => p.id === agentId)
    if (profile) {
      selectedAgent.value = { id: profile.id, name: profile.name, icon: profile.icon || '🤖', description: profile.description || '' }
    }
  } else {
    await loadActiveAgentProfiles()
    if (activeAgentProfiles.value.length === 0) { showAlert('暂无可用智能体', '提示'); return }
    const defaultProfile = activeAgentProfiles.value.find(p => p.is_default) || activeAgentProfiles.value[0]
    agentId = defaultProfile.id
    selectedAgent.value = { id: defaultProfile.id, name: defaultProfile.name, icon: defaultProfile.icon || '🤖', description: defaultProfile.description || '' }
  }
  await createConversation(agentId)
  await chatStore.loadConversations()
}

// Removed: selectAgentFromDropdown (agent selection is now done via marketplace)

const handleSwitchAgent = async (agent) => {
  if (isGenerating.value) { showAlert('当前正在生成回复，请等待完成或停止生成', '正在生成中', '⏳'); return }
  selectedAgent.value = { id: agent.id, name: agent.name, icon: agent.icon || '🤖', description: agent.description || '' }
  // Clear current conversation - start fresh with this agent
  chatStore.currentConversationId = null
  displayMessages.value = []
  currentChatTitle.value = TEXTS.app.defaultChatTitle
  feedbackStates.value = {}
  // Remove agent query param from URL without navigation
  if (route.query.agent) {
    router.replace({ query: {} })
  }
}

const onSelectConversation = async (conv) => {
  sidebarOpen.value = false
  if (isGenerating.value) { showAlert('当前正在生成回复，请等待完成或停止生成', '正在生成中', '⏳'); return }
  chatStore.currentConversationId = conv.id
  currentChatTitle.value = conv.title
  feedbackStates.value = {}
  if (!isAdminViewMode.value) {
    // Update selectedAgent to match the conversation's agent
    if (conv.agent_profile_id) {
      const profile = activeAgentProfiles.value.find(p => p.id === conv.agent_profile_id)
      if (profile) {
        selectedAgent.value = { id: profile.id, name: profile.name, icon: profile.icon || '🤖', description: profile.description || '' }
      } else {
        selectedAgent.value = { id: conv.agent_profile_id, name: conv.agent_name || '', icon: conv.agent_icon || '🤖', description: '' }
      }
    } else {
      selectedAgent.value = null
    }
  }
  await loadConversationHistory(conv.id)
}

const loadConversationHistory = async (conversationId) => {
  displayMessages.value = []
  try {
    const response = await fetch(`/conversations/${conversationId}/history`, {
      headers: { 'Authorization': `Bearer ${authStore.token}` }
    })
    if (response.ok) {
      const data = await response.json()
      for (const hist_msg of data.history) {
        if (hist_msg.user_message) {
          displayMessages.value.push({
            id: msgIdCounter++, role: 'user', content: hist_msg.user_message,
            messageId: hist_msg.id, completed: true, isStreaming: false, renderedHtml: null
          })
        }
        if (hist_msg.assistant_message) {
          let content = hist_msg.assistant_message
          const renderedHtml = chatStore.processAndRenderContent(content)
          displayMessages.value.push({
            id: msgIdCounter++, role: 'assistant', content: content,
            messageId: hist_msg.id, completed: true, isStreaming: false, renderedHtml
          })
          if (hist_msg.id) {
            try {
              if (isAdminViewMode.value) {
                const res = await api.get(`/admin/conversations/${conversationId}/messages/${hist_msg.id}/feedback`)
                if (res.data?.has_feedback && res.data.feedbacks?.length > 0) {
                  const fb = res.data.feedbacks[0]
                  feedbackStates.value[hist_msg.id] = fb.feedback_type
                  if (fb.feedback_text) adminFeedbackTexts.value[hist_msg.id] = fb.feedback_text
                }
              } else {
                const feedbackData = await chatStore.getFeedback(hist_msg.id)
                if (feedbackData?.has_feedback && feedbackData.feedback) {
                  feedbackStates.value[hist_msg.id] = feedbackData.feedback.feedback_type
                }
              }
            } catch (e) { /* ignore */ }
          }
        }
      }
    }
  } catch (error) { console.error('加载会话历史失败:', error) }
}

const deleteConversation = async (conversationId) => {
  const confirmed = await showConfirm('确定要删除这个会话吗？', '删除会话', '🗑️')
  if (!confirmed) return
  try {
    await api.delete(`/conversations/${conversationId}`)
    toastRef.value?.success('会话已删除')
    await chatStore.loadConversations()
    if (conversationId === chatStore.currentConversationId) {
      chatStore.currentConversationId = null; currentChatTitle.value = ''; displayMessages.value = []
      const agentId = currentAgentId.value
      const sameAgentConv = agentId
        ? chatStore.conversations.find(c => c.agent_profile_id === agentId)
        : chatStore.conversations[0]
      if (sameAgentConv) {
        await onSelectConversation(sameAgentConv)
      } else {
        selectedAgent.value = null
        currentChatTitle.value = TEXTS.app.defaultChatTitle
      }
    }
  } catch (error) {
    showAlert(error.response?.data?.detail || '删除会话失败', '删除失败', '❌')
  }
}

// ── Edit message ──
const editMessage = async (messageId, newContent) => {
  if (!chatStore.currentConversationId || isGenerating.value) return
  try {
    // Call backend to edit and delete subsequent messages
    await api.put(`/conversations/${chatStore.currentConversationId}/messages/${messageId}`, {
      content: newContent
    })
    // Truncate displayMessages: remove the edited message and everything after it
    const idx = displayMessages.value.findIndex(m => m.messageId === messageId)
    if (idx !== -1) {
      displayMessages.value.splice(idx)
    }
    // Resend with the new content
    await sendMessage(newContent)
  } catch (error) {
    console.error('编辑消息失败:', error)
    showAlert('编辑消息失败: ' + (error.response?.data?.detail || error.message), '编辑失败', '❌')
  }
}

// ── Send message (SSE) ──
const sendMessage = async (message) => {
  if (!message.trim()) return
  if (!chatStore.currentConversationId) {
    // Use currentAgentId from route/selectedAgent if available
    let agentId = currentAgentId.value
    if (!agentId) {
      await loadActiveAgentProfiles()
      if (activeAgentProfiles.value.length === 0) { showAlert('暂无可用智能体', '提示'); return }
      const defaultProfile = activeAgentProfiles.value.find(p => p.is_default) || activeAgentProfiles.value[0]
      agentId = defaultProfile.id
      selectedAgent.value = { id: defaultProfile.id, name: defaultProfile.name, icon: defaultProfile.icon || '🤖', description: defaultProfile.description || '' }
    }
    await createConversation(agentId); await chatStore.loadConversations()
    if (!chatStore.currentConversationId) { showAlert('创建会话失败', '提示'); return }
  }

  currentAbortController.value = new AbortController()
  isGenerating.value = true; currentAssistantContent.value = ''; lastUserMessage.value = message

  displayMessages.value.push({
    id: msgIdCounter++, role: 'user', content: message,
    messageId: null, completed: true, isStreaming: false, renderedHtml: null
  })

  const assistantMsgId = msgIdCounter++
  displayMessages.value.push({
    id: assistantMsgId, role: 'assistant', content: '',
    messageId: null, completed: false, isStreaming: true, renderedHtml: ''
  })

  const isFirstMessage = displayMessages.value.filter(m => m.role === 'user').length === 1

  try {
    const response = await fetch(`/chat/${chatStore.currentConversationId}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${authStore.token}` },
      body: JSON.stringify({ message }),
      signal: currentAbortController.value.signal
    })

    if (response.status === 429) {
      const errorData = await response.json().catch(() => ({}))
      const errorMessage = errorData.detail || '今日对话次数已达上限'
      const match = errorMessage.match(/\((\d+)\/(\d+)\)/)
      showLimitModalFunc(errorMessage, match?.[1] || '', match?.[2] || '')
      displayMessages.value = displayMessages.value.filter(m => m.id !== assistantMsgId)
      return
    }
    if (response.status === 401) { showAlert('登录已过期', '登录过期', '⚠️'); logout(); return }
    if (response.status === 500) {
      const errorData = await response.json().catch(() => ({}))
      showAlert(errorData.detail || '服务器内部错误', '服务器错误', '❌')
      displayMessages.value = displayMessages.value.filter(m => m.id !== assistantMsgId)
      return
    }

    if (response.ok) {
      if (isFirstMessage) {
        const shortTitle = message.length > 30 ? message.substring(0, 30) + '...' : message
        currentChatTitle.value = shortTitle
        api.put(`/conversations/${chatStore.currentConversationId}`, { title: shortTitle }).catch(() => {})
        chatStore.loadConversations()
      }
      await handleSSEStream(response, assistantMsgId)
    }
  } catch (error) {
    if (error.name === 'AbortError') {
      const msg = displayMessages.value.find(m => m.id === assistantMsgId)
      if (msg) {
        msg.isStreaming = false; msg.completed = true
        if (!msg.renderedHtml) msg.renderedHtml = '<div style="color: var(--danger); font-style: italic;">[生成已停止]</div>'
      }
    } else { console.error('发送消息失败:', error); showAlert('发送消息失败', '发送失败', '❌') }
  } finally { isGenerating.value = false; currentAbortController.value = null }
}

// Handle SSE stream
const handleSSEStream = async (response, assistantMsgId) => {
  if (!response.body) return
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let accumulatedMessages = []
  const agentscopeMsgMap = new Map()

  const updateAssistantMsg = (content) => {
    const msg = displayMessages.value.find(m => m.id === assistantMsgId)
    if (!msg) return
    const html = chatStore.processAndRenderContent(content)
    msg.content = typeof content === 'string' ? content : JSON.stringify(content)
    msg.renderedHtml = html; currentAssistantContent.value = content
  }

  const finalizeMessage = (messageId) => {
    const msg = displayMessages.value.find(m => m.id === assistantMsgId)
    if (!msg) return
    msg.isStreaming = false; msg.completed = true
    if (messageId) {
      msg.messageId = messageId
      // Also assign messageId to the preceding user message so it can be edited
      const idx = displayMessages.value.indexOf(msg)
      if (idx > 0) {
        const prev = displayMessages.value[idx - 1]
        if (prev.role === 'user' && !prev.messageId) prev.messageId = messageId
      }
    }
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

          if (Array.isArray(data)) {
            accumulatedMessages = data
            const content = chatStore.buildAssistantContentFromChunk(data)
            if (content) updateAssistantMsg(content)
            continue
          }

          if (data.type === 'system_notice') {
            // MCP 权限提示：在助手消息之前插入一条系统通知
            displayMessages.value.push({
              id: msgIdCounter++, role: 'system_notice', content: data.content,
              messageId: null, completed: true, isStreaming: false, renderedHtml: null
            })
            continue
          }

          if (data.type === 'agent_msg') {
            const msg = data.msg
            if (msg?.id) {
              agentscopeMsgMap.set(msg.id, msg)
              const msgsArray = Array.from(agentscopeMsgMap.values())
              const renderMessages = chatStore.convertAgentscopeMsgsToMessageArray(msgsArray)
              updateAssistantMsg(renderMessages)
            }
            continue
          }

          if (data.type === 'assistant_content') {
            if (data.content?.id) {
              agentscopeMsgMap.set(data.content.id, data.content)
              const msgsArray = Array.from(agentscopeMsgMap.values())
              const renderMessages = chatStore.convertAgentscopeMsgsToMessageArray(msgsArray)
              updateAssistantMsg(renderMessages)
            } else if (data.content) { updateAssistantMsg(data.content) }
            continue
          }

          if (data.type === 'stopped') {
            if (accumulatedMessages.length > 0) {
              const content = chatStore.buildAssistantContentFromChunk(accumulatedMessages)
              if (content) updateAssistantMsg(content)
            }
            finalizeMessage(data.message_id || null)
            reader.cancel(); return
          }

          if (data.type === 'done') { finalizeMessage(data.message_id || null); continue }
          if (data.type === 'error') { console.error('SSE错误:', data.message); continue }

          if (data.role === 'assistant') {
            const content = data.content || ''
            const function_call = data.function_call
            if (function_call) {
              const function_id = data.extra?.function_id
              const existingIdx = accumulatedMessages.findIndex(msg => msg.role === 'assistant' && msg.function_call?.name === function_call.name && msg.extra?.function_id === function_id)
              if (existingIdx !== -1) accumulatedMessages[existingIdx] = data
              else accumulatedMessages.push(data)
            } else if (content) {
              const lastIdx = accumulatedMessages.length - 1
              if (lastIdx >= 0 && accumulatedMessages[lastIdx].role === 'assistant' && !accumulatedMessages[lastIdx].function_call) {
                accumulatedMessages[lastIdx] = { ...accumulatedMessages[lastIdx], content: accumulatedMessages[lastIdx].content + content }
              } else { accumulatedMessages.push(data) }
            }
            updateAssistantMsg(accumulatedMessages)
          } else if (data.role === 'function') {
            const existingIdx = accumulatedMessages.findIndex(msg => msg.role === 'function' && msg.name === data.name && msg.extra?.function_id === data.extra?.function_id)
            if (existingIdx !== -1) accumulatedMessages[existingIdx] = data
            else accumulatedMessages.push(data)
            updateAssistantMsg(accumulatedMessages)
          }
        } catch (e) { console.error('Failed to parse SSE data:', e) }
      }
    }
  } catch (error) {
    if (error.name !== 'AbortError') console.error('SSE读取错误:', error)
  } finally {
    try { reader.cancel() } catch (_) {}
    const msg = displayMessages.value.find(m => m.id === assistantMsgId)
    if (msg && !msg.completed) { msg.isStreaming = false; msg.completed = true }
  }
}

const stopGeneration = async () => {
  isGenerating.value = false
  if (currentAbortController.value) { currentAbortController.value.abort(); currentAbortController.value = null }
  if (chatStore.currentConversationId) {
    try { await api.post(`/chat/${chatStore.currentConversationId}/stop`) } catch (_) {}
  }
  const content = currentAssistantContent.value
  const hasContent = content && (typeof content === 'string' ? content.trim() : (Array.isArray(content) && content.length > 0))
  if (chatStore.currentConversationId && hasContent) {
    try {
      let partialJson
      if (Array.isArray(content)) partialJson = JSON.stringify(content)
      else partialJson = JSON.stringify([{ role: 'assistant', content: String(content || ''), extra: {} }])
      await api.post(`/chat/${chatStore.currentConversationId}`, {
        message: lastUserMessage.value || '[部分响应 - 用户中断]',
        partial_response: partialJson, is_partial: true
      })
    } catch (_) {}
  }
}

// ── Logout ──
const logout = () => { authStore.logout(); router.push({ name: 'Login' }) }

// ── MCP 权限监听：切换智能体时加载权限信息 ──
watch(currentAgentId, (newId) => {
  loadMcpAccess(newId)
}, { immediate: true })

// ── Lifecycle ──
let authCheckInterval = null

onMounted(async () => {
  if (isDark.value) document.documentElement.setAttribute('data-theme', 'dark')
  if (!authStore.checkAuth()) { router.push({ name: 'Login' }); return }

  // Admin readonly view mode
  if (route.query.admin_view === '1' && authStore.userRole === 'admin') {
    isAdminViewMode.value = true
    const viewUserId = route.query.view_user_id
    try {
      const res = await api.get(`/admin/users/${viewUserId}/conversations`)
      adminConversations.value = res.data.conversations || []
      adminViewUsername.value = adminConversations.value[0]?.full_name || adminConversations.value[0]?.username || '用户'
    } catch (e) {
      console.error('加载用户对话列表失败', e)
    }
    if (route.query.conversation_id) {
      chatStore.currentConversationId = Number(route.query.conversation_id)
      await loadConversationHistory(chatStore.currentConversationId)
      const conv = adminConversations.value.find(c => c.id === chatStore.currentConversationId)
      if (conv) currentChatTitle.value = conv.title || '无标题'
    }
    isInitializing.value = false
    return
  }

  isLoadingConversations.value = true
  await chatStore.loadConversations()
  isLoadingConversations.value = false

  authCheckInterval = setInterval(() => {
    if (authStore.isLoggedIn && authStore.isTokenExpired()) logout()
  }, 5 * 60 * 1000)

  await loadActiveAgentProfiles()

  // Handle agent from query param (e.g. /?agent=123)
  if (route.query.agent) {
    const agentId = Number(route.query.agent) || route.query.agent
    const profile = activeAgentProfiles.value.find(p => p.id === agentId)
    if (profile) {
      selectedAgent.value = { id: profile.id, name: profile.name, icon: profile.icon || '🤖', description: profile.description || '' }
      chatStore.currentConversationId = null
      displayMessages.value = []
      currentChatTitle.value = TEXTS.app.defaultChatTitle
    }
  } else {
    // No agent specified — use default agent
    if (activeAgentProfiles.value.length > 0 && !selectedAgent.value) {
      const defaultProfile = activeAgentProfiles.value.find(p => p.is_default) || activeAgentProfiles.value[0]
      selectedAgent.value = { id: defaultProfile.id, name: defaultProfile.name, icon: defaultProfile.icon || '🤖', description: defaultProfile.description || '' }
    }
  }

  isInitializing.value = false
})

onUnmounted(() => {
  if (authCheckInterval) clearInterval(authCheckInterval)
  if (currentAbortController.value) { currentAbortController.value.abort(); currentAbortController.value = null }
})
</script>
