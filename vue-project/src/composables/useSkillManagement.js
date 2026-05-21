import { ref } from 'vue'
import api from '../api/index.js'

/**
 * 技能管理 composable
 * @param {Object} options
 * @param {Function} options.showAlert - 显示提示弹窗
 * @param {Function} options.showConfirm - 显示确认弹窗
 */
export function useSkillManagement({ showAlert, showConfirm }) {
  const getErrorMessage = (error, fallback) => error.response?.data?.detail || error.message || fallback
  // 模态框状态
  const skillModalMode = ref('list') // 'list' | 'edit' | 'create'

  // 技能列表
  const skills = ref([])
  const currentSkill = ref(null)

  // 表单
  const skillForm = ref({
    name: '',
    content: '',
    description: ''
  })

  // ========== CRUD 操作 ==========

  const loadSkills = async () => {
    try {
      const response = await api.get('/admin/skills')
      skills.value = response.data.skills || []
    } catch (error) {
      console.error('加载技能列表失败:', error)
      showAlert(getErrorMessage(error, '加载技能列表失败'))
    }
  }

  const resetForm = () => {
    skillForm.value = {
      name: '',
      content: '',
      description: ''
    }
    currentSkill.value = null
  }

  const openCreateForm = () => {
    resetForm()
    skillModalMode.value = 'create'
  }

  const openEditForm = (skill) => {
    currentSkill.value = skill
    skillForm.value = {
      name: skill.name,
      content: skill.content || '',
      description: skill.description || ''
    }
    skillModalMode.value = 'edit'
  }

  const saveSkill = async () => {
    if (!skillForm.value.name) {
      showAlert('名称不能为空')
      return
    }

    try {
      if (skillModalMode.value === 'create') {
        await api.post('/admin/skills', skillForm.value)
        showAlert('技能创建成功')
      } else if (skillModalMode.value === 'edit' && currentSkill.value) {
        await api.put(`/admin/skills/${currentSkill.value.id}`, skillForm.value)
        showAlert('技能更新成功')
      }
      await loadSkills()
      skillModalMode.value = 'list'
      resetForm()
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  const deleteSkill = async (skillId) => {
    const confirmed = await showConfirm('确定要删除这个技能吗？')
    if (!confirmed) return

    try {
      await api.delete(`/admin/skills/${skillId}`)
      showAlert('技能已删除')
      await loadSkills()
    } catch (error) {
      const msg = error.response?.data?.detail || '删除失败'
      showAlert(msg)
    }
  }

  const toggleSkillActive = async (skill) => {
    try {
      const newActive = !skill.is_active
      await api.put(`/admin/skills/${skill.id}/active`, { is_active: newActive })
      skill.is_active = newActive
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  const backToList = () => {
    skillModalMode.value = 'list'
    resetForm()
  }

  return {
    // 状态
    skillModalMode,
    skills,
    currentSkill,
    skillForm,

    // CRUD
    loadSkills,
    openCreateForm,
    openEditForm,
    saveSkill,
    deleteSkill,
    toggleSkillActive,
    backToList,
  }
}
