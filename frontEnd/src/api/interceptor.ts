// vehicle-prediction/src/api/interceptor.ts
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

const apiClient = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    return response
  },
  (error) => {
    if (error.response) {
      switch (error.response.status) {
        case 400:
          ElMessage.error(error.response.data.detail || '请求参数错误')
          break
        case 401:
          ElMessage.error('未授权访问，请先登录')
          localStorage.removeItem('access_token')
          localStorage.removeItem('user_info')
          delete axios.defaults.headers.common['Authorization']
          setTimeout(() => {
            router.push('/login')
          }, 1500)
          break
        case 403:
          ElMessage.error('权限不足')
          break
        case 404:
          // 不显示404错误，前端页面会优雅降级使用模拟数据
          break
        case 500:
          ElMessage.error('服务器错误')
          break
        default:
          // 不显示默认错误，让调用方处理
          break
      }
    } else if (error.request) {
      // 网络错误，不显示消息，前端会优雅降级
    } else {
      // 请求配置错误，不显示消息
    }

    return Promise.reject(error)
  }
)

export default apiClient
