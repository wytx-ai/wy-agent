<template>
  <div class="modal">
    <div class="modal-content" @click.stop>
      <div class="modal-header">
        <h2 class="modal-title">用户管理</h2>
        <button class="close" @click="userManagementStore.closeUserManagement">&times;</button>
      </div>
      <div class="modal-body">
        <div v-if="loading" style="text-align: center; padding: 20px;">
          加载中...
        </div>
        <div v-else>
          <table class="user-table">
            <thead>
              <tr>
                <th>用户名</th>
                <th>邮箱</th>
                <th>姓名</th>
                <th>角色</th>
                <th>状态</th>
                <th>日限制</th>
                <th>今日使用</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in userManagementStore.users" :key="user.id">
                <td>{{ user.username }}</td>
                <td>{{ user.email || '-' }}</td>
                <td>{{ user.full_name || '-' }}</td>
                <td>
                  <span class="role-badge" :class="user.role === 'admin' ? 'role-admin' : 'role-user'">
                    {{ user.role === 'admin' ? '管理员' : '用户' }}
                  </span>
                </td>
                <td>
                  <span class="role-badge" :class="user.is_active ? 'role-user' : 'role-admin'">
                    {{ user.is_active ? '活跃' : '禁用' }}
                  </span>
                </td>
                <td>
                  <input
                    type="number"
                    class="limit-input"
                    v-model="userLimits[user.id]"
                    :id="`daily_${user.id}`"
                    min="0"
                    max="10000"
                  />
                </td>
                <td class="usage-info">
                  {{ userUsage[user.id] || '加载中...' }}
                </td>
                <td>
                  <button
                    class="save-btn"
                    @click="saveUserLimits(user.id)"
                    :disabled="saving[user.id]"
                  >
                    {{ saving[user.id] ? '保存中...' : '保存' }}
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, watch } from 'vue'
import { useUserManagementStore } from '../stores/userManagement'

export default {
  name: 'UserManagementModal',
  emits: ['notify'],
  setup(props, { emit }) {
    const userManagementStore = useUserManagementStore()
    const loading = ref(false)
    const userLimits = ref({})
    const userUsage = ref({})
    const saving = ref({})

    // 加载用户数据
    const loadUsers = async () => {
      loading.value = true
      try {
        await userManagementStore.loadUsers()
        
        // 初始化用户限制
        userManagementStore.users.forEach(user => {
          userLimits.value[user.id] = user.daily_chat_limit
        })
        
        // 加载每个用户的使用统计
        for (const user of userManagementStore.users) {
          await loadUserUsage(user.id)
        }
      } catch (error) {
        console.error('加载用户列表失败:', error)
      } finally {
        loading.value = false
      }
    }

    // 加载用户使用统计
    const loadUserUsage = async (userId) => {
      try {
        const usage = await userManagementStore.loadUserUsage(userId)
        if (usage) {
          userUsage.value[userId] = `${usage.daily_count || 0}/${usage.daily_limit || 0}`
        }
      } catch (error) {
        console.error('加载用户使用统计失败:', error)
        userUsage.value[userId] = '加载失败'
      }
    }

    // 保存用户限制
    const saveUserLimits = async (userId) => {
      saving.value[userId] = true
      try {
        const dailyLimit = userLimits.value[userId]
        const result = await userManagementStore.updateUserLimits(userId, dailyLimit)
        if (result.success) {
          emit('notify', { message: result.message, title: '操作成功', icon: '✅' })
        } else {
          emit('notify', { message: result.message, title: '操作失败', icon: '❌' })
        }
        // 重新加载使用统计
        await loadUserUsage(userId)
      } catch (error) {
        emit('notify', { message: '更新失败: ' + error.message, title: '操作失败', icon: '❌' })
      } finally {
        saving.value[userId] = false
      }
    }

    // 处理模态框点击
    const handleModalClick = (event) => {
      if (event.target === event.currentTarget) {
        userManagementStore.closeUserManagement()
      }
    }

    // 监听模态框显示状态
    watch(() => userManagementStore.showUserManagement, (show) => {
      if (show) {
        loadUsers()
      }
    })

    onMounted(() => {
      if (userManagementStore.showUserManagement) {
        loadUsers()
      }
    })

    return {
      userManagementStore,
      loading,
      userLimits,
      userUsage,
      saving,
      saveUserLimits,
      handleModalClick
    }
  }
}
</script>



