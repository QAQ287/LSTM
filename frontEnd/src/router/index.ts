import { createRouter, createWebHistory } from 'vue-router'
import Layout from '../layouts/MainLayout.vue'
import { useAuthStore } from '../stores/auth'

// 定义角色类型
type Role = 'admin' | 'user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/LoginView.vue'),
    meta: { title: '登录', requiresAuth: false }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('../views/RegisterView.vue'),
    meta: { title: '注册', requiresAuth: false }
  },
  {
    path: '/',
    component: Layout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('../views/DashboardView.vue'),
        meta: { title: '数据看板', icon: 'Odometer', requiresAuth: false }
      },
      {
        path: 'prediction',
        name: 'Prediction',
        component: () => import('../views/PredictionView.vue'),
        meta: { title: '预测分析', icon: 'TrendCharts', requiresAuth: true, roles: ['admin', 'user'] }
      },
      {
        path: 'data',
        name: 'Data',
        component: () => import('../views/DataView.vue'),
        meta: { title: '数据管理', icon: 'DataAnalysis', requiresAuth: true, roles: ['admin', 'user'] }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('../views/SettingsView.vue'),
        meta: { title: '系统设置', icon: 'Setting', requiresAuth: true, roles: ['admin'] }
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('../views/ProfileView.vue'),
        meta: { title: '个人中心', icon: 'User', requiresAuth: true, roles: ['admin', 'user'] }
      },
      {
        path: 'change-password',
        name: 'ChangePassword',
        component: () => import('../views/ChangePasswordView.vue'),
        meta: { title: '修改密码', icon: 'Lock', requiresAuth: true, roles: ['admin', 'user'] }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const requiresAuth = to.meta.requiresAuth === true
  const requiredRoles = (to.meta.roles as Role[]) || []
  
  // 获取认证状态
  const authStore = useAuthStore()
  const isAuthenticated = authStore.isAuthenticated
  const currentRole = authStore.user?.role as Role | undefined

  // 检查是否需要认证
  if (requiresAuth && !isAuthenticated) {
    next({
      path: '/login',
      query: { redirect: to.fullPath }
    })
    return
  }

  // 检查角色权限
  if (requiresAuth && requiredRoles.length > 0 && currentRole) {
    if (!requiredRoles.includes(currentRole)) {
      // 角色不匹配，跳转到403页面或dashboard
      next('/dashboard')
      return
    }
  }

  // 如果已经登录，禁止访问登录页面
  if (to.path === '/login' && isAuthenticated) {
    next('/dashboard')
    return
  }

  next()
})

export default router
