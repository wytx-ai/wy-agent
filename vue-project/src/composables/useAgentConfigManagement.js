import { ref } from 'vue'
import api from '../api/index.js'
import { loadPlatformConfig } from '../constants/texts.js'

/**
 * Agent Server 配置管理 composable
 * @param {Object} options
 * @param {Function} options.showAlert - 显示提示弹窗
 */
export function useAgentConfigManagement({ showAlert }) {
  const getErrorMessage = (error, fallback) => error.response?.data?.detail || error.message || fallback
  const configModalMode = ref('view') // 'view' | 'edit'
  const configs = ref([])
  const editValues = ref({}) // {key: editedValue}
  const loading = ref(false)

  // LLM 测试相关状态
  const testLlmStatus = ref('idle') // 'idle' | 'testing' | 'success' | 'error'
  const testLlmMessage = ref('')

  const loadAgentConfig = async () => {
    loading.value = true
    try {
      const response = await api.get('/admin/agent-config')
      configs.value = response.data.configs || []
    } catch (error) {
      console.error('加载 Agent 配置失败:', error)
      showAlert(getErrorMessage(error, '加载 Agent 配置失败'))
    } finally {
      loading.value = false
    }
  }

  const enterEdit = () => {
    // 初始化编辑值
    const vals = {}
    for (const c of configs.value) {
      vals[c.key] = c.value
    }
    editValues.value = vals
    configModalMode.value = 'edit'
  }

  const cancelEdit = () => {
    configModalMode.value = 'view'
    editValues.value = {}
  }

  const saveAgentConfig = async () => {
    try {
      // 只提交有变化的
      const updates = {}
      for (const c of configs.value) {
        if (editValues.value[c.key] !== undefined && editValues.value[c.key] !== c.value) {
          updates[c.key] = editValues.value[c.key]
        }
      }
      if (Object.keys(updates).length === 0) {
        showAlert('没有需要保存的修改')
        configModalMode.value = 'view'
        return
      }
      await api.put('/admin/agent-config', { updates })
      showAlert('配置保存成功')
      await loadAgentConfig()
      // 如果修改了平台名称，立即刷新前端显示
      if ('platform_name' in updates) {
        await loadPlatformConfig()
      }
      configModalMode.value = 'view'
      editValues.value = {}
    } catch (error) {
      const msg = error.response?.data?.detail || '保存失败'
      showAlert(msg)
    }
  }

  const testLlm = async () => {
    testLlmStatus.value = 'testing'
    testLlmMessage.value = ''
    try {
      // 编辑模式下传入当前编辑的值，查看模式下不传参数（用数据库已保存的值）
      const payload = {}
      if (configModalMode.value === 'edit') {
        if (editValues.value.llm_model_name) payload.model_name = editValues.value.llm_model_name
        if (editValues.value.llm_api_base) payload.api_base = editValues.value.llm_api_base
        if (editValues.value.llm_api_key) payload.api_key = editValues.value.llm_api_key
      }
      const response = await api.post('/admin/agent-config/test-llm', payload)
      const data = response.data
      if (data.status === 'ok') {
        testLlmStatus.value = 'success'
        testLlmMessage.value = data.message
      } else {
        testLlmStatus.value = 'error'
        testLlmMessage.value = data.message || '测试失败'
      }
    } catch (error) {
      testLlmStatus.value = 'error'
      testLlmMessage.value = error.response?.data?.detail || '请求失败，请检查网络'
    }
  }

  return {
    configModalMode,
    configs,
    editValues,
    loading,
    loadAgentConfig,
    enterEdit,
    cancelEdit,
    saveAgentConfig,
    testLlmStatus,
    testLlmMessage,
    testLlm,
  }
}
