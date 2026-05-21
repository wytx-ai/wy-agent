import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'
import api from '../api/index.js'

/**
 * 智能体配置管理 composable
 * @param {Object} options
 * @param {Function} options.showAlert - 显示提示弹窗
 * @param {Function} options.showConfirm - 显示确认弹窗
 */
export function useAgentProfileManagement({ showAlert, showConfirm }) {
  const authStore = useAuthStore()
  const getErrorMessage = (error, fallback) => error.response?.data?.detail || error.message || fallback

  // 管理弹窗状态
  const showAgentProfileModal = ref(false)
  const agentProfileModalMode = ref('list') // 'list' | 'edit' | 'create' | 'permissions'

  // 智能体列表
  const agentProfiles = ref([])        // admin: 所有配置
  const activeAgentProfiles = ref([])   // 用户可见的启用配置
  const currentAgentProfile = ref(null)

  // 表单
  const agentProfileForm = ref({
    name: '',
    description: '',
    icon: '🤖',
    system_prompt: '',
    mcp_server_ids: [],
    skill_ids: []
  })

  // 辅助数据：可选的 MCP服务器和技能列表（创建/编辑时使用）
  const availableMcpServers = ref([])
  const availableSkills = ref([])

  // 新建对话时选择智能体
  const showAgentSelectModal = ref(false)

  // ========== 权限管理状态 ==========
  const agentPermAllUsers = ref([])
  const agentPermAllUserGroups = ref([])
  const agentPermUserIds = ref([])
  const agentPermGroupIds = ref([])

  // ========== Admin CRUD ==========

  const loadAgentProfiles = async () => {
    try {
      const response = await api.get('/admin/agent-profiles')
      agentProfiles.value = response.data.profiles || []
    } catch (error) {
      console.error('加载智能体配置失败:', error)
      showAlert(getErrorMessage(error, '加载智能体配置失败'))
    }
  }

  const loadActiveAgentProfiles = async () => {
    try {
      const response = await api.get('/agent-profiles')
      activeAgentProfiles.value = response.data.profiles || []
    } catch (error) {
      console.error('加载智能体列表失败:', error)
      showAlert(getErrorMessage(error, '加载智能体列表失败'))
    }
  }

  const loadFormOptions = async () => {
    // 加载可选的 MCP服务器和技能
    try {
      const [mcpRes, skillsRes] = await Promise.all([
        api.get('/admin/mcp-servers'),
        api.get('/admin/skills')
      ])
      availableMcpServers.value = mcpRes.data.servers || []
      availableSkills.value = skillsRes.data.skills || []
    } catch (error) {
      console.error('加载表单选项失败:', error)
      showAlert(getErrorMessage(error, '加载表单选项失败'))
    }
  }

  const loadUsersAndGroups = async () => {
    try {
      const [usersResp, groupsResp] = await Promise.all([
        api.get('/admin/users'),
        api.get('/admin/user-groups')
      ])
      agentPermAllUsers.value = usersResp.data.users || []
      agentPermAllUserGroups.value = groupsResp.data.groups || []
    } catch (error) {
      console.error('加载用户/用户组列表失败:', error)
      showAlert(getErrorMessage(error, '加载用户/用户组列表失败'))
    }
  }

  const openAgentProfileManagement = () => {
    showAgentProfileModal.value = true
    agentProfileModalMode.value = 'list'
    loadAgentProfiles()
  }

  const closeAgentProfileModal = () => {
    showAgentProfileModal.value = false
    agentProfileModalMode.value = 'list'
    resetForm()
  }

  const resetForm = () => {
    agentProfileForm.value = {
      name: '',
      description: '',
      icon: '🤖',
      system_prompt: '',
      mcp_server_ids: [],
      skill_ids: []
    }
    currentAgentProfile.value = null
    agentPermUserIds.value = []
    agentPermGroupIds.value = []
  }

  const openCreateForm = async () => {
    resetForm()
    await Promise.all([loadFormOptions(), loadUsersAndGroups()])
    agentProfileModalMode.value = 'create'
  }

  const openEditForm = async (profile) => {
    currentAgentProfile.value = profile
    agentProfileForm.value = {
      name: profile.name,
      description: profile.description || '',
      icon: profile.icon || '🤖',
      system_prompt: profile.system_prompt || '',
      mcp_server_ids: (profile.mcp_servers || []).map(s => s.id),
      skill_ids: (profile.skills || []).map(s => s.id)
    }
    await Promise.all([loadFormOptions(), loadUsersAndGroups()])
    // 加载当前权限
    await loadAgentProfilePermissions(profile.id)
    agentProfileModalMode.value = 'edit'
  }

  const saveAgentProfile = async () => {
    if (!agentProfileForm.value.name) {
      showAlert('智能体名称不能为空')
      return
    }

    try {
      const payload = {
        name: agentProfileForm.value.name,
        description: agentProfileForm.value.description,
        icon: agentProfileForm.value.icon || '🤖',
        system_prompt: agentProfileForm.value.system_prompt || '',
        mcp_server_ids: agentProfileForm.value.mcp_server_ids || [],
        skill_ids: agentProfileForm.value.skill_ids || [],
        permitted_user_ids: agentPermUserIds.value,
        permitted_group_ids: agentPermGroupIds.value
      }

      if (agentProfileModalMode.value === 'create') {
        await api.post('/admin/agent-profiles', payload)
        showAlert('智能体创建成功')
      } else if (agentProfileModalMode.value === 'edit' && currentAgentProfile.value) {
        await api.put(`/admin/agent-profiles/${currentAgentProfile.value.id}`, payload)
        showAlert('智能体更新成功')
      }
      await loadAgentProfiles()
      agentProfileModalMode.value = 'list'
      resetForm()
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  const deleteAgentProfile = async (profileId) => {
    const confirmed = await showConfirm('确定要删除这个智能体配置吗？')
    if (!confirmed) return

    try {
      await api.delete(`/admin/agent-profiles/${profileId}`)
      showAlert('智能体已删除')
      await loadAgentProfiles()
    } catch (error) {
      const msg = error.response?.data?.detail || '删除失败'
      showAlert(msg)
    }
  }

  const toggleAgentProfileActive = async (profile) => {
    try {
      const newActive = !profile.is_active
      await api.put(`/admin/agent-profiles/${profile.id}/active`, { is_active: newActive })
      profile.is_active = newActive
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  const backToList = () => {
    agentProfileModalMode.value = 'list'
    resetForm()
  }

  // ========== 权限管理操作 ==========

  const loadAgentProfilePermissions = async (profileId) => {
    try {
      const response = await api.get(`/admin/agent-profiles/${profileId}/permissions`)
      agentPermUserIds.value = response.data.user_ids || []
      agentPermGroupIds.value = response.data.group_ids || []
    } catch (error) {
      console.error('加载智能体权限失败:', error)
      showAlert(getErrorMessage(error, '加载智能体权限失败'))
      agentPermUserIds.value = []
      agentPermGroupIds.value = []
    }
  }

  const saveAgentProfilePermissions = async (profileId) => {
    try {
      await api.put(`/admin/agent-profiles/${profileId}/permissions`, {
        user_ids: agentPermUserIds.value,
        group_ids: agentPermGroupIds.value
      })
      showAlert('权限设置保存成功')
      agentProfileModalMode.value = 'list'
    } catch (error) {
      const msg = error.response?.data?.detail || '保存权限失败'
      showAlert(msg)
    }
  }

  const openAgentPermissionsPanel = async (profile) => {
    currentAgentProfile.value = profile
    await loadUsersAndGroups()
    await loadAgentProfilePermissions(profile.id)
    agentProfileModalMode.value = 'permissions'
  }

  const toggleAgentPermUser = (userId, checked) => {
    if (checked) {
      if (!agentPermUserIds.value.includes(userId)) {
        agentPermUserIds.value = [...agentPermUserIds.value, userId]
      }
    } else {
      agentPermUserIds.value = agentPermUserIds.value.filter(id => id !== userId)
    }
  }

  const toggleAgentPermGroup = (groupId, checked) => {
    if (checked) {
      if (!agentPermGroupIds.value.includes(groupId)) {
        agentPermGroupIds.value = [...agentPermGroupIds.value, groupId]
      }
    } else {
      agentPermGroupIds.value = agentPermGroupIds.value.filter(id => id !== groupId)
    }
  }

  // ========== 用户自建智能体 ==========

  const myAgentProfiles = ref([])

  const loadMyAgentProfiles = async () => {
    try {
      const response = await api.get('/agent-profiles/my')
      myAgentProfiles.value = response.data.profiles || []
    } catch (error) {
      console.error('加载我的智能体失败:', error)
      showAlert(getErrorMessage(error, '加载我的智能体失败'))
    }
  }

  const createUserAgentProfile = async (data) => {
    try {
      const response = await api.post('/agent-profiles', data)
      return response.data
    } catch (error) {
      const msg = error.response?.data?.detail || '创建失败'
      showAlert(msg)
      return null
    }
  }

  const updateUserAgentProfile = async (profileId, data) => {
    try {
      const response = await api.put(`/agent-profiles/my/${profileId}`, data)
      return response.data
    } catch (error) {
      const msg = error.response?.data?.detail || '更新失败'
      showAlert(msg)
      return null
    }
  }

  const deleteUserAgentProfile = async (profileId) => {
    const confirmed = await showConfirm('确定要删除这个智能体吗？')
    if (!confirmed) return false
    try {
      await api.delete(`/agent-profiles/my/${profileId}`)
      return true
    } catch (error) {
      const msg = error.response?.data?.detail || '删除失败'
      showAlert(msg)
      return false
    }
  }

  // ========== 新建对话时选择智能体 ==========

  const openAgentSelectForNewConversation = async () => {
    await loadActiveAgentProfiles()
    // 如果没有配置任何智能体，无法创建对话
    if (activeAgentProfiles.value.length === 0) {
      showAlert('暂无可用智能体，请联系管理员在系统设置中配置智能体', '提示')
      return null
    }
    // 如果只有一个，直接使用（不管是否标记为默认）
    if (activeAgentProfiles.value.length === 1) {
      return activeAgentProfiles.value[0].id
    }
    // 多个智能体，弹出选择框
    showAgentSelectModal.value = true
    return 'show_modal' // 表示需要用户选择
  }

  const closeAgentSelectModal = () => {
    showAgentSelectModal.value = false
  }

  return {
    // 管理弹窗
    showAgentProfileModal,
    agentProfileModalMode,
    agentProfiles,
    activeAgentProfiles,
    currentAgentProfile,
    agentProfileForm,
    availableMcpServers,
    availableSkills,

    // Admin CRUD
    loadAgentProfiles,
    loadActiveAgentProfiles,
    openAgentProfileManagement,
    closeAgentProfileModal,
    openCreateForm,
    openEditForm,
    saveAgentProfile,
    deleteAgentProfile,
    toggleAgentProfileActive,
    backToList,

    // 权限管理
    agentPermAllUsers,
    agentPermAllUserGroups,
    agentPermUserIds,
    agentPermGroupIds,
    openAgentPermissionsPanel,
    saveAgentProfilePermissions,
    toggleAgentPermUser,
    toggleAgentPermGroup,

    // 新建对话选择
    showAgentSelectModal,
    openAgentSelectForNewConversation,
    closeAgentSelectModal,

    // 用户自建智能体
    myAgentProfiles,
    loadMyAgentProfiles,
    createUserAgentProfile,
    updateUserAgentProfile,
    deleteUserAgentProfile,
  }
}
