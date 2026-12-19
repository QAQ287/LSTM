<!-- vehicle-prediction/src/components/AuthRequired.vue -->
<template>
  <div class="auth-required">
    <el-result
      icon="warning"
      title="需要登录"
      sub-title="请先登录后再访问此页面"
    >
      <template #extra>
        <el-button type="primary" @click="goToLogin">去登录</el-button>
        <el-button @click="goBack">返回</el-button>
      </template>
    </el-result>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()

const goToLogin = () => {
  router.push('/login')
}

const goBack = () => {
  router.back()
}
</script>

<style scoped>
.auth-required {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 400px;
}
</style>
