import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'
import api from '../api/index.js'

/**
 * MCP 服务器管理 composable
 * @param {Object} options
 * @param {Function} options.showAlert - 显示提示弹窗
 * @param {Function} options.showConfirm - 显示确认弹窗
 */
export function useMcpManagement({ showAlert, showConfirm }) {
  const authStore = useAuthStore()
  const getErrorMessage = (error, fallback) => error.response?.data?.detail || error.message || fallback

  // 模态框状态
  const showMcpModal = ref(false)
  const mcpModalMode = ref('list') // 'list' | 'edit' | 'create' | 'test' | 'permissions' | 'tool-descriptions'

  // MCP 服务器列表
  const mcpServers = ref([])
  const currentMcpServer = ref(null)

  // 表单
  const mcpForm = ref({
    name: '',
    url: '',
    transport: 'streamable_http',
    description: ''
  })

  // 测试相关状态
  const testStatus = ref(null) // null | 'connecting' | 'connected' | 'error'
  const testMessage = ref('')
  const mcpTools = ref([])
  const selectedTool = ref(null)
  const toolParams = ref({})
  const toolResult = ref(null)
  const toolLoading = ref(false)

  // 权限管理状态
  const allUsers = ref([])
  const allUserGroups = ref([])
  const mcpPermUserIds = ref([])
  const mcpPermGroupIds = ref([])

  // 工具描述编辑状态
  const toolDescriptions = ref({})
  const toolDescLoading = ref(false)
  const toolDescServerTools = ref([])
  const toolDescToolsLoading = ref(false)

  // ========== CRUD 操作 ==========

  const loadMcpServers = async () => {
    try {
      const response = await api.get('/admin/mcp-servers')
      mcpServers.value = response.data.servers || []
    } catch (error) {
      console.error('加载 MCP 服务器列表失败:', error)
      showAlert(getErrorMessage(error, '加载 MCP 服务器列表失败'))
    }
  }

  const openMcpManagement = () => {
    showMcpModal.value = true
    mcpModalMode.value = 'list'
    loadMcpServers()
  }

  const closeMcpModal = () => {
    showMcpModal.value = false
    mcpModalMode.value = 'list'
    resetForm()
    resetTest()
  }

  const resetForm = () => {
    mcpForm.value = {
      name: '',
      url: '',
      transport: 'streamable_http',
      description: ''
    }
    currentMcpServer.value = null
  }

  const resetTest = () => {
    testStatus.value = null
    testMessage.value = ''
    mcpTools.value = []
    selectedTool.value = null
    toolParams.value = {}
    toolResult.value = null
    toolLoading.value = false
  }

  const openCreateForm = () => {
    resetForm()
    mcpModalMode.value = 'create'
  }

  const openEditForm = (server) => {
    currentMcpServer.value = server
    mcpForm.value = {
      name: server.name,
      url: server.url,
      transport: server.transport,
      description: server.description || ''
    }
    mcpModalMode.value = 'edit'
  }

  const saveMcpServer = async () => {
    if (!mcpForm.value.name || !mcpForm.value.url) {
      showAlert('名称和URL不能为空')
      return
    }

    try {
      let savedServer = null
      if (mcpModalMode.value === 'create') {
        const resp = await api.post('/admin/mcp-servers', mcpForm.value)
        savedServer = resp.data.server
      } else if (mcpModalMode.value === 'edit' && currentMcpServer.value) {
        const resp = await api.put(`/admin/mcp-servers/${currentMcpServer.value.id}`, mcpForm.value)
        savedServer = resp.data.server
      }
      await loadMcpServers()
      // 保存后跳转到工具描述编辑
      if (savedServer) {
        currentMcpServer.value = savedServer
        mcpModalMode.value = 'tool-descriptions'
        toolDescServerTools.value = []
        toolDescriptions.value = {}
        toolDescToolsLoading.value = false
      } else {
        showAlert('保存成功')
        mcpModalMode.value = 'list'
        resetForm()
      }
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  const deleteMcpServer = async (serverId) => {
    const confirmed = await showConfirm('确定要删除这个MCP服务器吗？')
    if (!confirmed) return

    try {
      await api.delete(`/admin/mcp-servers/${serverId}`)
      showAlert('MCP服务器已删除')
      await loadMcpServers()
    } catch (error) {
      const msg = error.response?.data?.detail || '删除失败'
      showAlert(msg)
    }
  }

  const toggleMcpServerActive = async (server) => {
    try {
      const newActive = !server.is_active
      await api.put(`/admin/mcp-servers/${server.id}/active`, { is_active: newActive })
      server.is_active = newActive
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  // ========== 测试操作 ==========

  const openTestPanel = (server) => {
    currentMcpServer.value = server
    resetTest()
    mcpModalMode.value = 'test'
  }

  const testConnection = async () => {
    if (!currentMcpServer.value) return

    testStatus.value = 'connecting'
    testMessage.value = '正在连接...'

    try {
      const response = await api.post('/admin/mcp-servers/test-connection', {
        url: currentMcpServer.value.url,
        transport: currentMcpServer.value.transport
      })

      if (response.data.status === 'ok') {
        testStatus.value = 'connected'
        testMessage.value = '连接成功'
      } else {
        testStatus.value = 'error'
        testMessage.value = response.data.message || '连接失败'
      }
    } catch (error) {
      testStatus.value = 'error'
      testMessage.value = error.response?.data?.detail || '连接失败'
    }
  }

  const loadTools = async () => {
    if (!currentMcpServer.value) return

    toolLoading.value = true
    mcpTools.value = []

    try {
      const response = await api.post('/admin/mcp-servers/list-tools', {
        url: currentMcpServer.value.url,
        transport: currentMcpServer.value.transport
      })

      if (response.data.status === 'ok') {
        mcpTools.value = response.data.tools || []
      } else {
        showAlert(response.data.message || '获取工具列表失败')
      }
    } catch (error) {
      showAlert(error.response?.data?.detail || '获取工具列表失败')
    } finally {
      toolLoading.value = false
    }
  }

  const selectToolForTest = (tool) => {
    selectedTool.value = tool
    toolResult.value = null
    // 根据 inputSchema 初始化参数
    toolParams.value = {}
    if (tool.inputSchema && tool.inputSchema.properties) {
      for (const [key, schema] of Object.entries(tool.inputSchema.properties)) {
        if (schema.default !== undefined) {
          toolParams.value[key] = schema.default
        } else {
          toolParams.value[key] = ''
        }
      }
    }
  }

  const callTool = async () => {
    if (!currentMcpServer.value || !selectedTool.value) return

    toolLoading.value = true
    toolResult.value = null

    // 清理参数：去掉空字符串值
    const cleanParams = {}
    for (const [key, value] of Object.entries(toolParams.value)) {
      if (value !== '' && value !== null && value !== undefined) {
        // 尝试转换数值类型
        const schema = selectedTool.value.inputSchema?.properties?.[key]
        if (schema && (schema.type === 'number' || schema.type === 'integer')) {
          const num = Number(value)
          if (!isNaN(num)) {
            cleanParams[key] = num
            continue
          }
        }
        cleanParams[key] = value
      }
    }

    try {
      const response = await api.post('/admin/mcp-servers/call-tool', {
        url: currentMcpServer.value.url,
        transport: currentMcpServer.value.transport,
        tool_name: selectedTool.value.name,
        tool_params: cleanParams
      })

      if (response.data.status === 'ok') {
        toolResult.value = response.data.result
      } else {
        toolResult.value = [response.data.message || '调用失败']
      }
    } catch (error) {
      toolResult.value = [error.response?.data?.detail || '调用失败']
    } finally {
      toolLoading.value = false
    }
  }

  // ========== 工具描述编辑 ==========

  const openToolDescriptions = (server) => {
    currentMcpServer.value = server
    mcpModalMode.value = 'tool-descriptions'
    toolDescServerTools.value = []
    toolDescriptions.value = {}
    toolDescToolsLoading.value = false
  }

  const loadToolDescriptions = async () => {
    if (!currentMcpServer.value) return

    toolDescToolsLoading.value = true
    toolDescServerTools.value = []
    toolDescriptions.value = {}

    try {
      // 并行加载工具列表和已有描述
      const [toolsResp, descResp] = await Promise.all([
        api.post('/admin/mcp-servers/list-tools', {
          url: currentMcpServer.value.url,
          transport: currentMcpServer.value.transport
        }),
        api.get(`/admin/mcp-servers/${currentMcpServer.value.id}/tool-descriptions`)
      ])

      if (toolsResp.data.status === 'ok') {
        toolDescServerTools.value = toolsResp.data.tools || []
      }

      const savedDescs = descResp.data.tool_descriptions || {}
      // 初始化每个工具的描述（已保存的填入，未保存的留空）
      const descs = {}
      for (const tool of toolDescServerTools.value) {
        descs[tool.name] = savedDescs[tool.name] || ''
      }
      toolDescriptions.value = descs
    } catch (error) {
      console.error('加载工具描述失败:', error)
      showAlert(getErrorMessage(error, '加载工具描述失败'))
    } finally {
      toolDescToolsLoading.value = false
    }
  }

  const saveToolDescriptions = async () => {
    if (!currentMcpServer.value) return

    toolDescLoading.value = true
    try {
      // 过滤掉空值
      const filtered = {}
      for (const [name, desc] of Object.entries(toolDescriptions.value)) {
        if (desc && desc.trim()) {
          filtered[name] = desc.trim()
        }
      }
      await api.put(`/admin/mcp-servers/${currentMcpServer.value.id}/tool-descriptions`, {
        tool_descriptions: filtered
      })
      showAlert('工具描述保存成功')
      mcpModalMode.value = 'list'
      resetForm()
    } catch (error) {
      const msg = error.response?.data?.detail || '保存工具描述失败'
      showAlert(msg)
    } finally {
      toolDescLoading.value = false
    }
  }

  const skipToolDescriptions = () => {
    mcpModalMode.value = 'list'
    resetForm()
  }

  const backToList = () => {
    mcpModalMode.value = 'list'
    resetForm()
    resetTest()
  }

  // ========== 权限管理操作 ==========

  const loadMcpPermissions = async (serverId) => {
    try {
      const response = await api.get(`/admin/mcp-servers/${serverId}/permissions`)
      mcpPermUserIds.value = response.data.user_ids || []
      mcpPermGroupIds.value = response.data.group_ids || []
    } catch (error) {
      console.error('加载 MCP 权限失败:', error)
      showAlert(getErrorMessage(error, '加载 MCP 权限失败'))
      mcpPermUserIds.value = []
      mcpPermGroupIds.value = []
    }
  }

  const saveMcpPermissions = async (serverId) => {
    try {
      await api.put(`/admin/mcp-servers/${serverId}/permissions`, {
        user_ids: mcpPermUserIds.value,
        group_ids: mcpPermGroupIds.value
      })
      showAlert('权限设置保存成功')
      mcpModalMode.value = 'list'
    } catch (error) {
      const msg = error.response?.data?.detail || '保存权限失败'
      showAlert(msg)
    }
  }

  const openPermissionsPanel = async (server) => {
    currentMcpServer.value = server
    // 加载用户列表、用户组列表和当前权限
    try {
      const [usersResp, groupsResp] = await Promise.all([
        api.get('/admin/users'),
        api.get('/admin/user-groups')
      ])
      allUsers.value = usersResp.data.users || []
      allUserGroups.value = groupsResp.data.groups || []
    } catch (error) {
      console.error('加载用户/用户组列表失败:', error)
      showAlert(getErrorMessage(error, '加载用户/用户组列表失败'))
    }
    await loadMcpPermissions(server.id)
    mcpModalMode.value = 'permissions'
  }

  const togglePermUser = (userId, checked) => {
    if (checked) {
      if (!mcpPermUserIds.value.includes(userId)) {
        mcpPermUserIds.value = [...mcpPermUserIds.value, userId]
      }
    } else {
      mcpPermUserIds.value = mcpPermUserIds.value.filter(id => id !== userId)
    }
  }

  const togglePermGroup = (groupId, checked) => {
    if (checked) {
      if (!mcpPermGroupIds.value.includes(groupId)) {
        mcpPermGroupIds.value = [...mcpPermGroupIds.value, groupId]
      }
    } else {
      mcpPermGroupIds.value = mcpPermGroupIds.value.filter(id => id !== groupId)
    }
  }

  return {
    // 状态
    showMcpModal,
    mcpModalMode,
    mcpServers,
    currentMcpServer,
    mcpForm,
    testStatus,
    testMessage,
    mcpTools,
    selectedTool,
    toolParams,
    toolResult,
    toolLoading,

    // 权限管理状态
    allUsers,
    allUserGroups,
    mcpPermUserIds,
    mcpPermGroupIds,

    // 工具描述状态
    toolDescriptions,
    toolDescLoading,
    toolDescServerTools,
    toolDescToolsLoading,

    // CRUD
    loadMcpServers,
    openMcpManagement,
    closeMcpModal,
    openCreateForm,
    openEditForm,
    saveMcpServer,
    deleteMcpServer,
    toggleMcpServerActive,

    // 测试
    openTestPanel,
    testConnection,
    loadTools,
    selectToolForTest,
    callTool,
    backToList,

    // 权限管理
    openPermissionsPanel,
    loadMcpPermissions,
    saveMcpPermissions,
    togglePermUser,
    togglePermGroup,

    // 工具描述
    openToolDescriptions,
    loadToolDescriptions,
    saveToolDescriptions,
    skipToolDescriptions,
  }
}
