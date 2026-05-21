import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useAuthStore } from './auth'

export const useUserManagementStore = defineStore('userManagement', () => {
  const authStore = useAuthStore()
  
  const users = ref([])
  const showModal = ref(false)

  // 完全按照原始HTML的loadUserList函数
  const loadUserList = async () => {
    try {
      const response = await fetch('/admin/users', {
        headers: {
          'Authorization': `Bearer ${authStore.token}`
        }
      })
      
      if (response.ok) {
        const data = await response.json()
        users.value = data.users || []
        return data.users || []
      } else {
        console.error('加载用户列表失败')
        return []
      }
    } catch (error) {
      console.error('加载用户列表失败:', error)
      return []
    }
  }

  // 完全按照原始HTML的loadUserUsage函数
  const loadUserUsage = async (userId) => {
    try {
      const response = await fetch(`/admin/users/${userId}/usage`, {
        headers: {
          'Authorization': `Bearer ${authStore.token}`
        }
      })
      
      if (response.ok) {
        const data = await response.json()
        const usage = data.usage
        const usageElement = document.getElementById(`usage_daily_${userId}`)
        if (usageElement) {
          usageElement.textContent = `${usage.daily_count || 0}/${usage.daily_limit || 0}`
        }
        return data.usage
      }
    } catch (error) {
      console.error('加载用户使用统计失败:', error)
      const usageElement = document.getElementById(`usage_daily_${userId}`)
      if (usageElement) {
        usageElement.textContent = '加载失败'
      }
    }
  }

  // 完全按照原始HTML的saveUserLimits函数
  const saveUserLimits = async (userId, dailyLimit) => {
    try {
      const response = await fetch(`/admin/users/${userId}/limits`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${authStore.token}`
        },
        body: JSON.stringify({
          daily_limit: parseInt(dailyLimit)
        })
      })
      
      if (response.ok) {
        return { success: true, message: '用户限制更新成功' }
      } else {
        return { success: false, message: '更新失败' }
      }
    } catch (error) {
      return { success: false, message: '更新失败: ' + error }
    }
  }

  const openUserManagement = () => {
    showModal.value = true
  }

  const closeUserManagement = () => {
    showModal.value = false
  }

  // 删除用户
  const deleteUser = async (userId) => {
    try {
      const response = await fetch(`/admin/users/${userId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${authStore.token}`
        }
      })
      
      if (response.ok) {
        const data = await response.json()
        return { success: true, message: data.message }
      } else {
        const error = await response.json()
        return { success: false, message: error.detail || '删除用户失败' }
      }
    } catch (error) {
      console.error('删除用户失败:', error)
      return { success: false, message: '删除用户失败，请稍后重试' }
    }
  }

  // 新增方法用于Vue组件
  const loadUsers = async () => {
    return await loadUserList()
  }

  const updateUserLimits = async (userId, dailyLimit) => {
    return await saveUserLimits(userId, dailyLimit)
  }

  return {
    users,
    showModal,
    loadUserList,
    loadUsers,
    loadUserUsage,
    saveUserLimits,
    updateUserLimits,
    deleteUser,
    openUserManagement,
    closeUserManagement
  }
})