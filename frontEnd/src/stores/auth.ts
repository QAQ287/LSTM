// vehicle-prediction/src/stores/auth.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import axios from 'axios'
import apiClient from '../api/interceptor'

interface User {
  user_id: number
  username: string
  nickname: string
  avatar_url?: string
  role: string
  created_at: string
  last_login?: string
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('access_token'))
  const user = ref<User | null>(null)
  const isLoading = ref(false)

  const isAuthenticated = computed(() => !!token.value)
  const currentUser = computed(() => user.value)
  const isAdmin = computed(() => user.value?.role === 'admin')

  const setToken = (newToken: string) => {
    token.value = newToken
    localStorage.setItem('access_token', newToken)
    // 同时设置 axios 全局 header 和 apiClient 的 header
    axios.defaults.headers.common['Authorization'] = `Bearer ${newToken}`
  }

  const clearToken = () => {
    token.value = null
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('user_info')
    delete axios.defaults.headers.common['Authorization']
  }

  const setUser = (userData: User) => {
    user.value = userData
    localStorage.setItem('user_info', JSON.stringify(userData))
  }

  const login = async (username: string, password: string, role: string) => {
    isLoading.value = true
    try {
      const response = await apiClient.post('/auth/login', {
        username,
        password,
        role
      })

      const { access_token, user: userData } = response.data

      // 先设置 token（会自动设置 axios header）
      setToken(access_token)
      // 再设置用户信息
      setUser(userData)

      console.log('登录成功，token已设置:', access_token.substring(0, 20) + '...')
      console.log('用户信息:', userData)

      return { success: true, data: userData }
    } catch (error: any) {
      console.error('登录失败:', error)
      clearToken()
      throw new Error(error.response?.data?.detail || '登录失败')
    } finally {
      isLoading.value = false
    }
  }

  const register = async (username: string, password: string, nickname?: string) => {
    isLoading.value = true
    try {
      const response = await apiClient.post('/auth/register', {
        username,
        password,
        nickname
      })

      return { success: true, data: response.data }
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || '注册失败')
    } finally {
      isLoading.value = false
    }
  }

  const logout = () => {
    clearToken()
  }

  const fetchUserProfile = async () => {
    if (!token.value) {
      console.warn('没有 token，无法获取用户信息')
      return
    }

    try {
      const response = await apiClient.get('/user/profile')
      setUser(response.data)
      return response.data
    } catch (error: any) {
      console.error('获取用户信息失败:', error)
      clearToken()
      throw new Error('获取用户信息失败')
    }
  }

  const changePassword = async (oldPassword: string, newPassword: string) => {
    if (!token.value) {
      throw new Error('未登录，请先登录')
    }

    try {
      console.log('正在修改密码...')
      console.log('当前 token:', token.value.substring(0, 20) + '...')

      const result = await apiClient.post('/user/change-password', {
        old_password: oldPassword,
        new_password: newPassword
      })

      console.log('密码修改成功:', result.data)
      return { success: true, message: result.data.message }
    } catch (error: any) {
      console.error('修改密码失败:', error)
      console.error('错误响应:', error.response)
      throw new Error(error.response?.data?.detail || '修改密码失败')
    }
  }

  // 初始化时从localStorage恢复用户信息
  const savedUserInfo = localStorage.getItem('user_info')
  if (savedUserInfo) {
    try {
      user.value = JSON.parse(savedUserInfo)
      console.log('已恢复用户信息:', user.value?.username)
    } catch (e) {
      console.error('解析用户信息失败', e)
    }
  }

  // 初始化时如果有 token，设置 axios header
  if (token.value) {
    axios.defaults.headers.common['Authorization'] = `Bearer ${token.value}`
    console.log('已恢复 token，长度:', token.value.length)
  }

  return {
    token,
    user,
    isLoading,
    isAuthenticated,
    currentUser,
    isAdmin,
    setToken,
    clearToken,
    setUser,
    login,
    logout,
    fetchUserProfile,
    register,
    changePassword
  }
})
