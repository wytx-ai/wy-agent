import { ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import api from '../api/index.js'

/**
 * 提示词管理 composable
 * @param {Object} options
 * @param {Function} options.showAlert - 显示提示弹窗
 * @param {Function} options.showConfirm - 显示确认弹窗
 */
export function usePromptManagement({ showAlert, showConfirm }) {
  const router = useRouter()
  const route = useRoute()
  const authStore = useAuthStore()

  // 下拉菜单
  const showPromptDropdown = ref(false)
  const promptDropdownRef = ref(null)

  // 模态框
  const showPromptModal = ref(false)
  const promptModalTab = ref('system') // 'system' | 'my' | 'user'
  const promptModalMode = ref('view') // 'view' | 'edit' | 'create' | 'systemDetail'
  const currentPrompt = ref(null)
  const promptForm = ref({
    name: '',
    content: '',
    description: '',
    is_active: false
  })

  // 提示词列表
  const systemPrompts = ref([])
  const myPrompts = ref([])
  const allUserPrompts = ref([])
  const currentUserPromptId = ref(null)
  const currentPromptName = ref('系统默认')
  const viewedSystemPrompt = ref(null)

  // 监听提示词管理标签页切换
  watch(promptModalTab, async (newTab) => {
    if (newTab === 'user' && authStore.userRole === 'admin' && allUserPrompts.value.length === 0) {
      await loadAllUserPrompts()
    }
  })

  // 点击外部关闭下拉菜单
  const handleClickOutside = (event) => {
    if (promptDropdownRef.value && !promptDropdownRef.value.contains(event.target)) {
      closePromptDropdown()
    }
  }

  const viewSystemPromptDetail = (prompt) => {
    viewedSystemPrompt.value = prompt
    promptModalMode.value = 'systemDetail'
  }

  const viewUserPromptDetail = (prompt) => {
    viewedSystemPrompt.value = prompt
    promptModalMode.value = 'systemDetail'
  }

  const closeSystemPromptDetail = () => {
    viewedSystemPrompt.value = null
    promptModalMode.value = 'view'
  }

  const togglePromptDropdown = () => {
    showPromptDropdown.value = !showPromptDropdown.value
  }

  const closePromptDropdown = () => {
    showPromptDropdown.value = false
  }

  const selectPrompt = async (promptId) => {
    closePromptDropdown()
    await setCurrentPrompt(promptId)
    await loadAvailablePrompts()
  }

  const openPromptEditor = async (type) => {
    closePromptDropdown()
    if (authStore.userRole === 'admin') {
      promptModalTab.value = type === 'user' ? 'user' : 'system'
    } else {
      promptModalTab.value = type === 'my' ? 'my' : 'system'
    }
    promptModalMode.value = 'view'
    router.push({ path: '/prompt-management' })
  }

  const closePromptEditor = () => {
    showPromptModal.value = false
    if (route.path === '/prompt-management') {
      router.push('/')
    }
  }

  const initPromptEditorFromRoute = async () => {
    promptModalTab.value = 'system'
    promptModalMode.value = 'view'
    showPromptModal.value = true
    if (systemPrompts.value.length === 0 || myPrompts.value.length === 0) {
      loadAvailablePrompts()
    }
    if (authStore.userRole === 'admin' && promptModalTab.value === 'user' && allUserPrompts.value.length === 0) {
      loadAllUserPrompts()
    }
  }

  const loadAvailablePrompts = async () => {
    try {
      if (authStore.userRole === 'admin') {
        const systemResponse = await api.get('/admin/prompts/system')
        systemPrompts.value = systemResponse.data.prompts || []
      } else {
        const systemResponse = await api.get('/prompts/system')
        systemPrompts.value = systemResponse.data.prompts || []
      }

      const myResponse = await api.get('/prompts/my')
      myPrompts.value = myResponse.data.prompts || []

      if (authStore.userRole === 'admin') {
        try {
          const allUserResponse = await api.get('/admin/prompts/user')
          allUserPrompts.value = allUserResponse.data.prompts || []
        } catch (error) {
          console.error('加载所有用户提示词失败:', error)
          allUserPrompts.value = []
        }
      }

      try {
        const currentResponse = await api.get('/prompts/my/current')
        currentUserPromptId.value = currentResponse.data.current_prompt_id || null
        if (currentUserPromptId.value && currentResponse.data.prompt) {
          currentPromptName.value = currentResponse.data.prompt.name || '未命名'
        } else {
          const defaultPrompt = systemPrompts.value.find(p => p.is_default)
          currentPromptName.value = defaultPrompt ? defaultPrompt.name : '系统默认'
        }
      } catch (error) {
        currentUserPromptId.value = null
        const defaultPrompt = systemPrompts.value.find(p => p.is_default)
        currentPromptName.value = defaultPrompt ? defaultPrompt.name : '系统默认'
      }
    } catch (error) {
      console.error('加载可用提示词失败:', error)
      systemPrompts.value = []
      myPrompts.value = []
      currentPromptName.value = '系统默认'
    }
  }

  // ========== 系统提示词管理（管理员） ==========

  const loadSystemPrompts = async () => {
    try {
      const response = await api.get('/admin/prompts/system')
      systemPrompts.value = response.data.prompts || []
    } catch (error) {
      console.error('加载系统提示词失败:', error)
      showAlert('加载系统提示词失败', '错误', '❌')
    }
  }

  const loadAllUserPrompts = async () => {
    try {
      const response = await api.get('/admin/prompts/user')
      allUserPrompts.value = response.data.prompts || []
    } catch (error) {
      console.error('加载所有用户提示词失败:', error)
      showAlert('加载用户提示词失败', '错误', '❌')
    }
  }

  const convertUserPromptToSystem = async (prompt) => {
    const confirmed = await showConfirm(
      `确定要将"${prompt.name}"转为系统提示词吗？\n\n原用户提示词将保留，系统将创建一个新的系统提示词。`,
      '转为系统提示词',
      '❓'
    )
    if (!confirmed) return

    try {
      await api.post(`/admin/prompts/user/${prompt.id}/convert-to-system`, {
        name: `${prompt.name}（来自用户）`
      })
      showAlert('用户提示词已成功转为系统提示词', '转换成功', '✅')
      await loadSystemPrompts()
      await loadAllUserPrompts()
      promptModalTab.value = 'system'
      promptModalMode.value = 'view'
    } catch (error) {
      console.error('转换用户提示词失败:', error)
      const errorMsg = error.response?.data?.detail || '转换失败，请重试'
      showAlert(errorMsg, '转换失败', '❌')
    }
  }

  const createSystemPrompt = () => {
    promptModalMode.value = 'create'
    promptModalTab.value = 'system'
    currentPrompt.value = null
    promptForm.value = { name: '', content: '', description: '', is_active: false }
  }

  const editSystemPrompt = (prompt) => {
    promptModalMode.value = 'edit'
    promptModalTab.value = 'system'
    currentPrompt.value = prompt
    promptForm.value = {
      name: prompt.name,
      content: prompt.content,
      description: prompt.description || '',
      is_active: prompt.is_active !== false
    }
    showPromptModal.value = true
  }

  const saveSystemPrompt = async () => {
    if (!promptForm.value.name.trim() || !promptForm.value.content.trim()) {
      showAlert('提示词名称和内容不能为空', '验证失败', '⚠️')
      return
    }
    try {
      if (promptModalMode.value === 'create') {
        await api.post('/admin/prompts/system', promptForm.value)
        showAlert('系统提示词创建成功', '创建成功', '✅')
      } else {
        await api.put(`/admin/prompts/system/${currentPrompt.value.id}`, promptForm.value)
        showAlert('系统提示词更新成功', '更新成功', '✅')
      }
      await loadAvailablePrompts()
      promptModalMode.value = 'view'
    } catch (error) {
      console.error('保存系统提示词失败:', error)
      showAlert('保存失败: ' + (error.response?.data?.detail || '未知错误'), '保存失败', '❌')
    }
  }

  const deleteSystemPrompt = async (promptId) => {
    if (!confirm('确定要删除这个系统提示词吗？这将影响所有用户。')) return
    try {
      await api.delete(`/admin/prompts/system/${promptId}`)
      showAlert('系统提示词删除成功', '删除成功', '✅')
      await loadAvailablePrompts()
    } catch (error) {
      console.error('删除系统提示词失败:', error)
      showAlert('删除失败: ' + (error.response?.data?.detail || '未知错误'), '删除失败', '❌')
    }
  }

  const setDefaultSystemPrompt = async (promptId) => {
    try {
      await api.put(`/admin/prompts/system/${promptId}/default`)
      showAlert('默认提示词设置成功', '设置成功', '✅')
      await loadAvailablePrompts()
    } catch (error) {
      console.error('设置默认提示词失败:', error)
      showAlert('设置失败: ' + (error.response?.data?.detail || '未知错误'), '设置失败', '❌')
    }
  }

  const toggleSystemPromptActive = async (promptId, isActive) => {
    try {
      await api.put(`/admin/prompts/system/${promptId}/active`, { is_active: isActive })
      showAlert(`提示词已${isActive ? '启用' : '禁用'}`, '操作成功', '✅')
      await loadAvailablePrompts()
    } catch (error) {
      console.error('切换提示词状态失败:', error)
      showAlert('操作失败: ' + (error.response?.data?.detail || '未知错误'), '操作失败', '❌')
    }
  }

  const onSystemPromptsOrderChange = async () => {
    try {
      const prompt_orders = systemPrompts.value.map((prompt, index) => ({
        id: prompt.id,
        sort_order: index
      }))
      await api.put('/admin/prompts/system/batch-order', { prompt_orders })
      showAlert('排序已更新', '更新成功', '✅')
    } catch (error) {
      console.error('更新排序失败:', error)
      showAlert('排序更新失败: ' + (error.response?.data?.detail || '未知错误'), '更新失败', '❌')
      await loadAvailablePrompts()
    }
  }

  // ========== 个人提示词管理 ==========

  const loadMyPrompts = async () => {
    await loadAvailablePrompts()
  }

  const createMyPrompt = () => {
    promptModalMode.value = 'create'
    promptModalTab.value = 'my'
    currentPrompt.value = null
    promptForm.value = { name: '', content: '', description: '' }
  }

  const editMyPrompt = (prompt) => {
    promptModalMode.value = 'edit'
    promptModalTab.value = 'my'
    currentPrompt.value = prompt
    promptForm.value = {
      name: prompt.name,
      content: prompt.content,
      description: prompt.description || ''
    }
    showPromptModal.value = true
  }

  const saveMyPrompt = async () => {
    if (!promptForm.value.name.trim() || !promptForm.value.content.trim()) {
      showAlert('提示词名称和内容不能为空', '验证失败', '⚠️')
      return
    }
    try {
      if (promptModalMode.value === 'create') {
        await api.post('/prompts/my', promptForm.value)
        showAlert('提示词创建成功', '创建成功', '✅')
      } else {
        await api.put(`/prompts/my/${currentPrompt.value.id}`, promptForm.value)
        showAlert('提示词更新成功', '更新成功', '✅')
      }
      await loadAvailablePrompts()
      promptModalMode.value = 'view'
    } catch (error) {
      console.error('保存提示词失败:', error)
      showAlert('保存失败: ' + (error.response?.data?.detail || '未知错误'), '保存失败', '❌')
    }
  }

  const deleteMyPrompt = async (promptId) => {
    if (!confirm('确定要删除这个提示词吗？')) return
    try {
      await api.delete(`/prompts/my/${promptId}`)
      showAlert('提示词删除成功', '删除成功', '✅')
      await loadMyPrompts()
      await loadAvailablePrompts()
    } catch (error) {
      console.error('删除提示词失败:', error)
      showAlert('删除失败: ' + (error.response?.data?.detail || '未知错误'), '删除失败', '❌')
    }
  }

  // ========== 提示词选择 ==========

  const setCurrentPrompt = async (promptId) => {
    try {
      const requestData = { prompt_id: promptId === null || promptId === undefined ? null : parseInt(promptId, 10) }
      const response = await api.put('/prompts/my/current', requestData)
      currentUserPromptId.value = response.data.current_prompt_id
      await loadAvailablePrompts()
      showAlert('当前提示词设置成功。新消息将立即使用新的提示词。', '设置成功', '✅')
      closePromptDropdown()
    } catch (error) {
      console.error('设置当前提示词失败:', error)
      let errorMessage = '未知错误'
      if (error.response) {
        if (error.response.data) {
          if (typeof error.response.data === 'string') {
            errorMessage = error.response.data
          } else if (error.response.data.detail) {
            if (Array.isArray(error.response.data.detail)) {
              console.error('验证错误详情:', error.response.data.detail)
              const errors = error.response.data.detail.map(e => {
                if (typeof e === 'string') return e
                if (e.msg) return `${e.loc?.join('.') || ''}: ${e.msg}`
                return JSON.stringify(e)
              }).join('; ')
              errorMessage = errors || '请求参数验证失败'
            } else {
              errorMessage = error.response.data.detail
            }
          } else if (error.response.data.message) {
            errorMessage = error.response.data.message
          } else {
            errorMessage = JSON.stringify(error.response.data)
          }
        } else {
          errorMessage = `HTTP ${error.response.status}: ${error.response.statusText}`
        }
      } else if (error.message) {
        errorMessage = error.message
      }
      showAlert('设置失败: ' + errorMessage, '设置失败', '❌')
    }
  }

  return {
    // 下拉菜单
    showPromptDropdown,
    promptDropdownRef,
    handleClickOutside,
    togglePromptDropdown,
    closePromptDropdown,
    selectPrompt,

    // 模态框
    showPromptModal,
    promptModalTab,
    promptModalMode,
    currentPrompt,
    promptForm,
    viewedSystemPrompt,

    // 提示词列表
    systemPrompts,
    myPrompts,
    allUserPrompts,
    currentUserPromptId,
    currentPromptName,

    // 提示词管理操作
    openPromptEditor,
    closePromptEditor,
    initPromptEditorFromRoute,
    loadAvailablePrompts,
    viewSystemPromptDetail,
    viewUserPromptDetail,
    closeSystemPromptDetail,

    // 系统提示词（管理员）
    loadSystemPrompts,
    loadAllUserPrompts,
    convertUserPromptToSystem,
    createSystemPrompt,
    editSystemPrompt,
    saveSystemPrompt,
    deleteSystemPrompt,
    setDefaultSystemPrompt,
    toggleSystemPromptActive,
    onSystemPromptsOrderChange,

    // 个人提示词
    loadMyPrompts,
    createMyPrompt,
    editMyPrompt,
    saveMyPrompt,
    deleteMyPrompt,

    // 选择
    setCurrentPrompt
  }
}
