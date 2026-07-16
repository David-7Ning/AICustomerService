/**
 * 路由配置

 * 定义所有页面路径和对应的组件
 */
import { createRouter, createWebHistory } from 'vue-router'
import { isLoggedIn } from '../api/auth.js'

// 路由规则
const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../pages/Login.vue'),
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: () => import('../components/AdminLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'Dashboard',
        component: () => import('../pages/Dashboard.vue'),
      },
      {
        path: 'knowledge',
        name: 'Knowledge',
        component: () => import('../pages/Knowledge.vue'),
      },
      {
        path: 'chat-test',
        name: 'ChatTest',
        component: () => import('../pages/ChatTest.vue'),
      },
    ],
  },

  // 兜底：未匹配的路由跳转到首页
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
]

// 创建路由实例
const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 全局路由守卫
router.beforeEach((to, from, next) => {
  // 需要登录但未登录 → 跳转登录页
  if (to.meta.requiresAuth && !isLoggedIn()) {
    next('/login')
  }
  // 已登录访问登录页 → 跳转首页
  else if (to.path === '/login' && isLoggedIn()) {
    next('/')
  }
  else {
    next()
  }
})

export default router