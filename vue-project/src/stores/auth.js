import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/index.js'  // 导入配置好的axios实例

export const useAuthStore = defineStore('auth', () => {
  const token = ref('')
  const username = ref('')
  const userRole = ref('')
  const userInfo = ref(null)
  const isLoggedIn = ref(false)

  const login = async (loginUsername, loginPassword) => {
    try {
      const formData = new FormData()
      formData.append('username', loginUsername)
      formData.append('password', loginPassword)
      
      const response = await api.post('/auth/login', formData)
      
      if (response.status === 200) {
        const data = response.data
        token.value = data.token
        username.value = data.username
        userRole.value = data.role || 'user'
        userInfo.value = data
        isLoggedIn.value = true
        
        localStorage.setItem('authToken', token.value)
        localStorage.setItem('username', username.value)
        localStorage.setItem('userRole', userRole.value)
        
        return { success: true, data: data }
      } else {
        return { success: false, error: '登录失败，请检查用户名和密码' }
      }
    } catch (error) {
      return { success: false, error: '登录失败: ' + error.message }
    }
  }

  const logout = () => {
    token.value = ''
    username.value = ''
    userRole.value = ''
    userInfo.value = null
    isLoggedIn.value = false
    
    localStorage.removeItem('authToken')
    localStorage.removeItem('username')
    localStorage.removeItem('userRole')
  }

  const checkAuth = () => {
    const savedToken = localStorage.getItem('authToken')
    const savedUsername = localStorage.getItem('username')
    const savedUserRole = localStorage.getItem('userRole')
    
    if (savedToken) {
      // 检查token是否过期
      if (isTokenExpired(savedToken)) {
        console.log('Token已过期，自动登出')
        logout()
        return false
      }
      
      token.value = savedToken
      username.value = savedUsername
      userRole.value = savedUserRole || 'user'
      isLoggedIn.value = true
      return true
    }
    return false
  }

  // 检查token是否过期
  const isTokenExpired = (tokenToCheck = token.value) => {
    if (!tokenToCheck) return true
    
    try {
      const payload = JSON.parse(atob(tokenToCheck.split('.')[1]))
      const currentTime = Math.floor(Date.now() / 1000)
      return payload.exp && payload.exp < currentTime
    } catch (e) {
      return true
    }
  }

  return {
    token,
    username,
    userRole,
    userInfo,
    isLoggedIn,
    login,
    logout,
    checkAuth,
    isTokenExpired
  }
})