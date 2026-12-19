import axios from 'axios'
import apiClient from './interceptor'

export interface PasswordChangeRequest {
  old_password: string
  new_password: string
}

export interface UserProfileUpdateRequest {
  nickname?: string
  avatar_url?: string
}

export interface UserResponse {
  user_id: number
  username: string
  nickname?: string
  avatar_url?: string
  role: string
  created_at?: string
  last_login?: string
}

export const userAPI = {
  /**
   * 修改密码
   */
  async changePassword(data: PasswordChangeRequest): Promise<{ message: string }> {
    const response = await apiClient.post('/user/change-password', data)
    return response.data
  },

  /**
   * 获取用户信息
   */
  async getUserProfile(): Promise<UserResponse> {
    const response = await apiClient.get('/user/profile')
    return response.data
  },

  /**
   * 更新用户资料
   */
  async updateUserProfile(data: UserProfileUpdateRequest): Promise<{ message: string }> {
    const response = await apiClient.put('/user/profile', data)
    return response.data
  },

  /**
   * 获取操作日志
   */
  async getUserLogs(page: number = 1, page_size: number = 20): Promise<{
    data: any[]
    total: number
    page: number
    page_size: number
  }> {
    const response = await apiClient.get('/user/logs', {
      params: { page, page_size }
    })
    return response.data
  }
}

export default apiClient
