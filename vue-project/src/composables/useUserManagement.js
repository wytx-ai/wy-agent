import { ref } from 'vue'
import api from '../api/index.js'

/**
 * 用户管理 composable
 * @param {Object} options
 * @param {Function} options.showAlert - 显示提示弹窗
 * @param {Function} options.showConfirm - 显示确认弹窗
 */
export function useUserManagement({ showAlert, showConfirm }) {
  const getErrorMessage = (error, fallback) => error.response?.data?.detail || error.message || fallback
  // 视图模式: user-list | user-create | user-edit | group-list | group-create | group-edit | reset-password
  const userModalMode = ref('user-list')

  // 用户列表与当前编辑用户
  const users = ref([])
  const currentUser = ref(null)

  // 用户表单
  const userForm = ref({
    username: '', password: '', full_name: '', role: 'user',
    daily_chat_limit: 50, is_active: true, group_id: null
  })

  // 用户组列表与表单
  const userGroups = ref([])
  const groupForm = ref({ name: '', description: '', daily_chat_limit: 50, user_ids: [] })
  const currentGroup = ref(null)

  // 密码重置表单
  const passwordForm = ref({ new_password: '' })

  // ========== 用户 CRUD ==========

  const loadUsers = async () => {
    try {
      const response = await api.get('/admin/users')
      users.value = response.data.users || []
    } catch (error) {
      console.error('加载用户列表失败:', error)
      showAlert(getErrorMessage(error, '加载用户列表失败'))
    }
  }

  const loadUserGroups = async () => {
    try {
      const response = await api.get('/admin/user-groups')
      userGroups.value = response.data.groups || []
    } catch (error) {
      console.error('加载用户组列表失败:', error)
      showAlert(getErrorMessage(error, '加载用户组列表失败'))
    }
  }

  const resetUserForm = () => {
    userForm.value = {
      username: '', password: '', full_name: '', role: 'user',
      daily_chat_limit: 50, is_active: true, group_id: null
    }
    currentUser.value = null
  }

  const resetGroupForm = () => {
    groupForm.value = { name: '', description: '', daily_chat_limit: 50, user_ids: [] }
    currentGroup.value = null
  }

  // 打开创建用户表单
  const openUserCreate = async () => {
    resetUserForm()
    await loadUserGroups()
    userModalMode.value = 'user-create'
  }

  // 打开编辑用户表单
  const openUserEdit = async (user) => {
    currentUser.value = user
    await loadUserGroups()
    userForm.value = {
      username: user.username,
      password: '',
      full_name: user.full_name || '',
      role: user.role,
      daily_chat_limit: user.daily_chat_limit,
      is_active: user.is_active,
      group_id: user.group_id || null
    }
    userModalMode.value = 'user-edit'
  }

  // 保存用户（创建或编辑）
  const saveUser = async () => {
    if (!userForm.value.username) {
      showAlert('用户名不能为空')
      return
    }
    if (userModalMode.value === 'user-create' && !userForm.value.password) {
      showAlert('密码不能为空')
      return
    }

    try {
      if (userModalMode.value === 'user-create') {
        await api.post('/admin/users', userForm.value)
        showAlert('用户创建成功')
      } else if (userModalMode.value === 'user-edit' && currentUser.value) {
        const { username, password, ...updates } = userForm.value
        await api.put(`/admin/users/${currentUser.value.id}`, updates)
        showAlert('用户信息更新成功')
      }
      await loadUsers()
      userModalMode.value = 'user-list'
      resetUserForm()
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  // 删除用户
  const deleteUser = async (userId, username) => {
    const confirmed = await showConfirm(`确定要删除用户 "${username}" 吗？此操作不可恢复。`)
    if (!confirmed) return

    try {
      await api.delete(`/admin/users/${userId}`)
      showAlert('用户已删除')
      await loadUsers()
    } catch (error) {
      const msg = error.response?.data?.detail || '删除失败'
      showAlert(msg)
    }
  }

  // 切换用户启用/禁用
  const toggleUserActive = async (user) => {
    try {
      const newActive = !user.is_active
      await api.put(`/admin/users/${user.id}/active`, { is_active: newActive })
      user.is_active = newActive
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  // ========== 密码重置 ==========

  const openResetPassword = (user) => {
    currentUser.value = user
    passwordForm.value = { new_password: '' }
    userModalMode.value = 'reset-password'
  }

  const resetPassword = async () => {
    if (!passwordForm.value.new_password) {
      showAlert('新密码不能为空')
      return
    }
    try {
      await api.put(`/admin/users/${currentUser.value.id}/password`, {
        new_password: passwordForm.value.new_password
      })
      showAlert('密码重置成功')
      userModalMode.value = 'user-list'
      passwordForm.value = { new_password: '' }
    } catch (error) {
      const msg = error.response?.data?.detail || '重置密码失败'
      showAlert(msg)
    }
  }

  // ========== 用户组 CRUD ==========

  const showGroups = async () => {
    await loadUserGroups()
    userModalMode.value = 'group-list'
  }

  const openGroupCreate = async () => {
    resetGroupForm()
    await loadUsers()
    userModalMode.value = 'group-create'
  }

  const openGroupEdit = async (group) => {
    currentGroup.value = group
    await loadUsers()
    // 加载该组的现有成员
    let memberIds = []
    try {
      const resp = await api.get(`/admin/user-groups/${group.id}/members`)
      memberIds = resp.data.member_ids || []
    } catch (e) {
      console.error('加载组成员失败:', e)
      showAlert(getErrorMessage(e, '加载组成员失败'))
    }
    groupForm.value = {
      name: group.name,
      description: group.description || '',
      daily_chat_limit: group.daily_chat_limit,
      user_ids: memberIds
    }
    userModalMode.value = 'group-edit'
  }

  const saveGroup = async () => {
    if (!groupForm.value.name) {
      showAlert('用户组名称不能为空')
      return
    }

    try {
      if (userModalMode.value === 'group-create') {
        await api.post('/admin/user-groups', groupForm.value)
        showAlert('用户组创建成功')
      } else if (userModalMode.value === 'group-edit' && currentGroup.value) {
        await api.put(`/admin/user-groups/${currentGroup.value.id}`, groupForm.value)
        showAlert('用户组更新成功')
      }
      await loadUserGroups()
      await loadUsers()
      userModalMode.value = 'group-list'
      resetGroupForm()
    } catch (error) {
      const msg = error.response?.data?.detail || '操作失败'
      showAlert(msg)
    }
  }

  const deleteGroup = async (groupId) => {
    const confirmed = await showConfirm('确定要删除这个用户组吗？')
    if (!confirmed) return

    try {
      await api.delete(`/admin/user-groups/${groupId}`)
      showAlert('用户组已删除')
      await loadUserGroups()
    } catch (error) {
      const msg = error.response?.data?.detail || '删除失败'
      showAlert(msg)
    }
  }

  // ========== 视图导航 ==========

  const backToUserList = () => {
    userModalMode.value = 'user-list'
    resetUserForm()
    resetGroupForm()
    passwordForm.value = { new_password: '' }
  }

  const backToGroupList = () => {
    userModalMode.value = 'group-list'
    resetGroupForm()
  }

  return {
    // 状态
    userModalMode,
    users,
    currentUser,
    userForm,
    userGroups,
    groupForm,
    currentGroup,
    passwordForm,

    // 用户 CRUD
    loadUsers,
    openUserCreate,
    openUserEdit,
    saveUser,
    deleteUser,
    toggleUserActive,

    // 密码重置
    openResetPassword,
    resetPassword,

    // 用户组
    loadUserGroups,
    showGroups,
    openGroupCreate,
    openGroupEdit,
    saveGroup,
    deleteGroup,

    // 导航
    backToUserList,
    backToGroupList,
  }
}
