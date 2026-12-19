<template>
  <div class="register-container">
    <div class="register-box">
      <div class="register-header">
        <el-icon :size="48" color="#409EFF"><Van /></el-icon>
        <h2>车辆流量预测系统</h2>
        <p>创建您的账号以开始使用</p>
      </div>

      <el-form
        ref="registerFormRef"
        :model="registerForm"
        :rules="registerRules"
        class="register-form"
      >
        <el-form-item prop="username">
          <el-input
            v-model="registerForm.username"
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
              <el-icon :size="16" class="status-icon"><Close /></el-icon>
              用户名已被注册，请选择其他用户名
            </span>
            <span v-else-if="usernameStatus === 'not_exists'">
              <el-icon :size="16" class="status-icon"><Check /></el-icon>
              用户名可用
            </span>
          </div>
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="registerForm.password"
            type="password"
            placeholder="请输入密码"
            prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>

        <el-form-item prop="confirmPassword">
          <el-input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="请确认密码"
            prefix-icon="Lock"
            size="large"
            show-password
          />
        </el-form-item>

        <el-form-item prop="nickname">
          <el-input
            v-model="registerForm.nickname"
            placeholder="请输入昵称（可选）"
            prefix-icon="Star"
            size="large"
            clearable
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loading"
            class="register-btn"
            @click="handleRegister"
          >
            {{ loading ? '注册中...' : '注 册' }}
          </el-button>
        </el-form-item>

        <div class="register-footer">
          <el-link type="primary" @click="goToLogin">已有账号？立即登录</el-link>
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

const registerFormRef = ref<FormInstance>()
const loading = ref(false)
const usernameStatus = ref<string>('') // 'loading', 'exists', 'not_exists', ''
const debounceTimer = ref<number | null>(null)

const registerForm = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  nickname: ''
})

const validateConfirmPassword = (rule: any, value: string, callback: any) => {
  if (value === '') {
    callback(new Error('请再次输入密码'))
  } else if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const handleUsernameInput = () => {
  // 清除之前的状态
  usernameStatus.value = ''
  
  // 如果有正在等待的请求，取消它
  if (debounceTimer.value) {
    clearTimeout(debounceTimer.value)
  }
  
  // 如果用户名长度足够，延迟500ms后检测
  if (registerForm.username.length >= 3) {
    debounceTimer.value = window.setTimeout(() => {
      checkUsernameExists()
    }, 500)
  }
}

const checkUsernameExists = async () => {
  if (!registerForm.username.trim()) {
    usernameStatus.value = ''
    return
  }
  
  usernameStatus.value = 'loading'
  
  try {
    const response = await apiClient.get('/auth/check-username', {
      params: { username: registerForm.username }
    })
    
    if (response.data.exists) {
      usernameStatus.value = 'exists'
      // 注册页面：用户已存在，不能注册
      console.log('用户名已被注册')
    } else {
      usernameStatus.value = 'not_exists'
      // 注册页面：用户不存在，可以注册
      console.log('用户名可用')
    }
  } catch (error) {
    console.error('检查用户名失败:', error)
    usernameStatus.value = ''
  }
}

const registerRules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度在3-20个字符之间', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在6-20个字符之间', trigger: 'blur' }
  ],
  confirmPassword: [
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const handleRegister = async () => {
  if (!registerFormRef.value) return

  await registerFormRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        await authStore.register(
          registerForm.username,
          registerForm.password,
          registerForm.nickname || undefined
        )
        ElMessage.success('注册成功！请登录')

        setTimeout(() => {
          router.push('/login')
        }, 1500)
      } catch (error: any) {
        ElMessage.error(error.message || '注册失败，请稍后重试')
      } finally {
        loading.value = false
      }
    }
  })
}

const goToLogin = () => {
  router.push('/login')
}

const goBack = () => {
  router.push('/')
}
</script>

<style scoped>
.register-container {
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.register-box {
  width: 420px;
  padding: 40px;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.register-header {
  text-align: center;
  margin-bottom: 30px;
}

.register-header h2 {
  margin: 15px 0 5px;
  font-size: 24px;
  color: #303133;
}

.register-header p {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

.register-form {
  margin-top: 30px;
}

.register-btn {
  width: 100%;
}

.register-footer {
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
  color: #f56c6c;
  background-color: #fef0f0;
}

.username-status.not_exists {
  color: #67c23a;
  background-color: #f0f9eb;
}

.status-icon {
  vertical-align: middle;
}
</style>