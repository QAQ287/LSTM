<!-- vehicle-prediction/src/views/ProfileView.vue -->
<template>
  <div class="profile-container">
    <el-card class="profile-card">
      <template #header>
        <div class="card-header">
          <span>个人中心</span>
        </div>
      </template>

      <el-form :model="userForm" label-width="100px" class="profile-form">
        <el-form-item label="用户名">
          <el-input v-model="userForm.username" disabled />
        </el-form-item>

        <el-form-item label="邮箱">
          <el-input v-model="userForm.email" placeholder="请输入邮箱" />
        </el-form-item>

        <el-form-item label="手机号">
          <el-input v-model="userForm.phone" placeholder="请输入手机号" />
        </el-form-item>

        <el-form-item label="昵称">
          <el-input v-model="userForm.nickname" placeholder="请输入昵称" />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="saveProfile">保存信息</el-button>
          <el-button @click="resetForm">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { userAPI } from '../api/user'

const authStore = useAuthStore()

const userForm = reactive({
  username: '',
  email: '',
  phone: '',
  nickname: ''
})

// 保存原始数据用于重置
let originalData = {
  username: '',
  email: '',
  phone: '',
  nickname: ''
}

// 加载用户信息
const loadUserProfile = async () => {
  try {
    // 先从 store 中获取当前用户信息
    const currentUser = authStore.currentUser
    
    if (currentUser) {
      userForm.username = currentUser.username
      userForm.email = currentUser.email || ''
      userForm.phone = currentUser.phone || ''
      userForm.nickname = currentUser.nickname || ''
      
      // 保存原始数据
      originalData = {
        username: currentUser.username,
        email: currentUser.email || '',
        phone: currentUser.phone || '',
        nickname: currentUser.nickname || ''
      }
    } else {
      // 如果 store 中没有，调用 API 获取
      const profile = await authStore.fetchUserProfile()
      if (profile) {
        userForm.username = profile.username
        userForm.email = profile.email || ''
        userForm.phone = profile.phone || ''
        userForm.nickname = profile.nickname || ''
        
        originalData = {
          username: profile.username,
          email: profile.email || '',
          phone: profile.phone || '',
          nickname: profile.nickname || ''
        }
      }
    }
  } catch (error: any) {
    console.error('加载用户信息失败:', error)
    ElMessage.error('加载用户信息失败')
  }
}

// 保存个人信息
const saveProfile = async () => {
  try {
    await userAPI.updateUserProfile({
      email: userForm.email,
      phone: userForm.phone,
      nickname: userForm.nickname
    })
    
    // 更新成功后刷新用户信息
    await authStore.fetchUserProfile()
    
    // 更新原始数据
    originalData = {
      username: userForm.username,
      email: userForm.email,
      phone: userForm.phone,
      nickname: userForm.nickname
    }
    
    ElMessage.success('个人信息保存成功')
  } catch (error: any) {
    console.error('保存失败:', error)
    ElMessage.error(error.message || '保存失败')
  }
}

// 重置表单
const resetForm = () => {
  userForm.username = originalData.username
  userForm.email = originalData.email
  userForm.phone = originalData.phone
  userForm.nickname = originalData.nickname
  ElMessage.info('已重置表单')
}

// 组件挂载时加载用户信息
onMounted(() => {
  loadUserProfile()
})
</script>

<style scoped>
.profile-container {
  padding: 20px;
}

.profile-card {
  max-width: 700px;
  margin: 0 auto;
}

.card-header {
  font-size: 18px;
  font-weight: bold;
}

.profile-form {
  margin-top: 20px;
  padding: 10px;
}

.profile-form :deep(.el-form-item) {
  margin-bottom: 22px;
}
</style>
