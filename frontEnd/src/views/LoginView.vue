<!-- vehicle-prediction/src/views/LoginView.vue -->
<template>
  <div class="login-container">
    <div class="login-box">
      <div class="login-header">
        <el-icon :size="48" color="#409EFF"><Van /></el-icon>
        <h2>车辆流量预测系统</h2>
        <p>基于LSTM的短时交通流量预测</p>
      </div>

      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        class="login-form"
      >
        <el-form-item prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="请输入用户名"
            prefix-icon="User"
            size="large"
            clearable
            @blur="checkUsernameExists"
            @input="handleUsernameInput"
          />
          <div v-if="usernameStatus" class="username-status" :class="usernameStatus">
            <span v-if="usernameStatus === 'loading'">
              <el-icon :size="16" class="status-icon"><Loading /></el-icon>
              检测中...
            </span>
            <span v-else-if="usernameStatus === 'exists'">
              <el-icon :size="16" class="status-icon"><Check /></el-icon>
              用户名存在
            </span>
            <span v-else-if="usernameStatus === 'not_exists'">
              <el-icon :size="16" class="status-icon"><Warning /></el-icon>
              用户名不存在，请先注册
            </span>
          </div>
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            prefix-icon="Lock"
            size="large"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-form-item prop="role">
          <el-select
            v-model="loginForm.role"
            placeholder="请选择您的角色"
            prefix-icon="UserFilled"
            size="large"
            class="role-select"
          >
            <el-option label="管理员" value="admin">
              <div class="role-option">
                <el-icon><UserFilled /></el-icon>
                <span>管理员</span>
              </div>
            </el-option>
            <el-option label="普通用户" value="user">
              <div class="role-option">
                <el-icon><User /></el-icon>
                <span>普通用户</span>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-checkbox v-model="rememberMe">记住我</el-checkbox>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="login-btn"
            @click="handleLogin"
          >
            {{ loading ? '登录中...' : '登 录' }}
          </el-button>
        </el-form-item>

        <div class="login-footer">
          <el-link type="primary" @click="goToRegister">注册账号</el-link>
          <el-link type="info" @click="goBack">返回首页</el-link>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import apiClient from '../api/interceptor'

const router = useRouter()
const authStore = useAuthStore()

const loginFormRef = ref<FormInstance>()
const loading = ref(false)
const rememberMe = ref(false)
const usernameStatus = ref<string>('') // 'loading', 'exists', 'not_exists', ''
const debounceTimer = ref<number | null>(null)

const loginForm = reactive({
  username: '',
  password: '',
  role: ''
})

const loginRules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度在3-20个字符之间', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在6-20个字符之间', trigger: 'blur' }
  ],
  role: [
    { required: true, message: '请选择您的角色', trigger: 'change' }
  ]
}

const handleUsernameInput = () => {
  // 清除之前的状态
  usernameStatus.value = ''
  
  // 如果有正在等待的请求，取消它
  if (debounceTimer.value) {
    clearTimeout(debounceTimer.value)
  }
  
  // 如果用户名长度足够，延迟500ms后检测
  if (loginForm.username.length >= 3) {
    debounceTimer.value = window.setTimeout(() => {
      checkUsernameExists()
    }, 500)
  }
}

const checkUsernameExists = async () => {
  if (!loginForm.username.trim()) {
    usernameStatus.value = ''
    return
  }
  
  usernameStatus.value = 'loading'
  
  try {
    const response = await apiClient.get('/auth/check-username', {
      params: { username: loginForm.username }
    })
    
    if (response.data.exists) {
      usernameStatus.value = 'exists'
      // 登录页面：用户存在，允许继续输入密码
      console.log('用户名存在，可以继续登录')
    } else {
      usernameStatus.value = 'not_exists'
      // 登录页面：用户不存在，提示注册
      console.log('用户名不存在，建议注册')
    }
  } catch (error) {
    console.error('检查用户名失败:', error)
    usernameStatus.value = ''
  }
}

const handleLogin = async () => {
  if (!loginFormRef.value) return

  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        await authStore.login(loginForm.username, loginForm.password, loginForm.role)
        ElMessage.success('登录成功')

        if (rememberMe.value) {
          localStorage.setItem('rememberMe', 'true')
        } else {
          localStorage.removeItem('rememberMe')
        }

        router.push('/dashboard')
      } catch (error: any) {
        ElMessage.error(error.message || '登录失败，请检查用户名、密码和角色')
      } finally {
        loading.value = false
      }
    }
  })
}

const goToRegister = () => {
  router.push('/register')
}

const goBack = () => {
  router.push('/')
}
</script>

<style scoped>
.login-container {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-box {
  width: 420px;
  padding: 40px;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.login-header {
  text-align: center;
  margin-bottom: 30px;
}

.login-header h2 {
  margin: 15px 0 5px;
  font-size: 24px;
  color: #303133;
}

.login-header p {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

.login-form {
  margin-top: 30px;
}

.login-btn {
  width: 100%;
}

.login-footer {
  display: flex;
  justify-content: space-between;
  margin-top: 10px;
}

.username-status {
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 4px;
  margin-top: 8px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.username-status.loading {
  color: #909399;
  background-color: #f5f7fa;
}

.username-status.exists {
  color: #67c23a;
  background-color: #f0f9eb;
}

.username-status.not_exists {
  color: #e6a23c;
  background-color: #fdf6ec;
}

.status-icon {
  vertical-align: middle;
}

.role-select {
  width: 100%;
}

.role-option {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
