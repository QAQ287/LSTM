<!-- vehicle-prediction/src/views/ChangePasswordView.vue -->
<template>
  <div class="password-container">
    <el-card class="password-card">
      <template #header>
        <div class="card-header">
          <span>修改密码</span>
          <el-text type="info" size="small">为了账号安全，请定期更换密码</el-text>
        </div>
      </template>

      <el-form
        :model="passwordForm"
        :rules="passwordRules"
        ref="passwordFormRef"
        label-width="100px"
        class="password-form"
      >
        <el-alert
          title="安全提示"
          type="warning"
          :closable="false"
          show-icon
          style="margin-bottom: 20px"
        >
          <p>• 修改密码需要验证原密码</p>
          <p>• 新密码长度必须在6-20个字符之间</p>
          <p>• 建议使用字母、数字和特殊字符的组合</p>
        </el-alert>

        <el-form-item label="原密码" prop="oldPassword">
          <el-input
            v-model="passwordForm.oldPassword"
            type="password"
            placeholder="请输入原密码"
            show-password
            clearable
            @keyup.enter="changePassword"
          />
        </el-form-item>

        <el-form-item label="新密码" prop="newPassword">
          <el-input
            v-model="passwordForm.newPassword"
            type="password"
            placeholder="请输入新密码"
            show-password
            clearable
          />
          <el-progress
            :percentage="passwordStrength"
            :color="passwordStrengthColor"
            :stroke-width="6"
            style="margin-top: 8px"
          />
          <el-text size="small" type="info">{{ passwordStrengthText }}</el-text>
        </el-form-item>

        <el-form-item label="确认密码" prop="confirmPassword">
          <el-input
            v-model="passwordForm.confirmPassword"
            type="password"
            placeholder="请再次输入新密码"
            show-password
            clearable
            @keyup.enter="changePassword"
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            @click="changePassword"
            :loading="loading"
          >
            修改密码
          </el-button>
          <el-button @click="resetForm" :disabled="loading">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { userAPI } from '../api/user'

const passwordFormRef = ref<FormInstance>()
const loading = ref(false)

const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: ''
})

// 密码强度计算
const passwordStrength = computed(() => {
  const password = passwordForm.newPassword
  if (!password) return 0

  let strength = 0
  // 长度评分
  if (password.length >= 6) strength += 25
  if (password.length >= 10) strength += 10
  if (password.length >= 15) strength += 15

  // 复杂度评分
  if (/[a-z]/.test(password)) strength += 10
  if (/[A-Z]/.test(password)) strength += 10
  if (/[0-9]/.test(password)) strength += 10
  if (/[^a-zA-Z0-9]/.test(password)) strength += 20

  return Math.min(100, strength)
})

const passwordStrengthColor = computed(() => {
  if (passwordStrength.value < 40) return '#F56C6C'
  if (passwordStrength.value < 70) return '#E6A23C'
  return '#67C23A'
})

const passwordStrengthText = computed(() => {
  if (passwordStrength.value < 40) return '密码强度：弱'
  if (passwordStrength.value < 70) return '密码强度：中'
  return '密码强度：强'
})

// 自定义验证规则
const validateConfirmPassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请再次输入新密码'))
  } else if (value !== passwordForm.newPassword) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const validateOldPassword = (rule: any, value: any, callback: any) => {
  if (value === '') {
    callback(new Error('请输入原密码'))
  } else if (value === passwordForm.newPassword) {
    callback(new Error('新密码不能与原密码相同'))
  } else {
    callback()
  }
}

const passwordRules: FormRules = {
  oldPassword: [
    { required: true, message: '请输入原密码', trigger: 'blur' },
    { validator: validateOldPassword, trigger: 'blur' }
  ],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度在6-20个字符之间', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认新密码', trigger: 'blur' },
    { validator: validateConfirmPassword, trigger: 'blur' }
  ]
}

const changePassword = async () => {
  if (!passwordFormRef.value) return

  try {
    await passwordFormRef.value.validate()

    // 二次确认
    await ElMessageBox.confirm(
      '修改密码后需要重新登录，是否继续？',
      '确认修改',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    loading.value = true

    // 调用后端API修改密码
    await userAPI.changePassword({
      old_password: passwordForm.oldPassword,
      new_password: passwordForm.newPassword
    })

    ElMessage.success('密码修改成功！请使用新密码重新登录')

    // 清除token并跳转到登录页
    localStorage.removeItem('access_token')
    localStorage.removeItem('user_info')

    setTimeout(() => {
      window.location.href = '/login'
    }, 1500)

  } catch (error: any) {
    if (error === 'cancel') {
      // 用户取消操作
      return
    }

    console.error('修改密码失败:', error)
    // 错误提示已由全局拦截器统一处理，此处不再重复弹出
  } finally {
    loading.value = false
  }
}

const resetForm = () => {
  passwordFormRef.value?.resetFields()
}

</script>

<style scoped>
.password-container {
  padding: 20px;
  display: flex;
  justify-content: center;
  align-items: flex-start;
  min-height: calc(100vh - 100px);
}

.password-card {
  width: 100%;
  max-width: 550px;
  margin-top: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 18px;
  font-weight: bold;
}

.password-form {
  margin-top: 20px;
}

:deep(.el-alert__content) {
  padding: 0;
}

:deep(.el-alert__content p) {
  margin: 4px 0;
  line-height: 1.6;
}
</style>
