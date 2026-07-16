<template>
  <!--
    管理后台布局组件

    包含：
    - 左侧导航栏
    - 顶部用户信息栏
    - 主内容区域（router-view）
  -->
  <div class="admin-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ collapsed: isCollapsed }">
      <!-- Logo -->
      <div class="sidebar-header">
        <span v-if="!isCollapsed" class="logo-text">RAG Admin</span>
        <span v-else class="logo-icon">🎯</span>
      </div>

      <!-- 导航菜单 -->
      <nav class="nav-menu">
        <router-link to="/" class="nav-item" exact-active-class="active">
          <span class="icon">📊</span>
          <span v-if="!isCollapsed" class="text">数据概览</span>
        </router-link>

        <router-link to="/knowledge" class="nav-item" active-class="active">
          <span class="icon">📚</span>
          <span v-if="!isCollapsed" class="text">知识库</span>
        </router-link>

        <router-link to="/chat-test" class="nav-item" active-class="active">
          <span class="icon">💬</span>
          <span v-if="!isCollapsed" class="text">对话测试</span>
        </router-link>

        <a href="http://localhost:8000/docs" target="_blank" class="nav-item">
          <span class="icon">📖</span>
          <span v-if="!isCollapsed" class="text">API 文档</span>
        </a>
      </nav>

      <!-- 折叠按钮 -->
      <button @click="toggleCollapse" class="collapse-btn">
        {{ isCollapsed ? '→' : '←' }}
      </button>
    </aside>

    <!-- 主内容区 -->
    <div class="main-content">
      <!-- 顶部栏 -->
      <header class="topbar">
        <div class="topbar-left">
          <h3>{{ pageTitle }}</h3>
        </div>
        <div class="topbar-right">
          <span class="user-info">
            👤 {{ currentUser?.username || 'Admin' }}
            <span class="role-badge">{{ currentUser?.role || 'admin' }}</span>
          </span>
          <button @click="handleLogout" class="logout-btn">
            退出登录
          </button>
        </div>
      </header>

      <!-- 页面内容 -->
      <main class="content-area">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getCurrentUser, logout } from '../api/auth.js'

const route = useRoute()
const router = useRouter()

// 状态
const isCollapsed = ref(false)
const currentUser = getCurrentUser()

// 当前页面标题
const pageTitle = computed(() => {
  const titles = {
    '/': '数据概览',
    '/knowledge': '知识库管理',
    '/chat-test': '对话测试',
  }
  return titles[route.path] || '管理后台'
})

/**
 * 切换侧边栏折叠状态
 */
function toggleCollapse() {
  isCollapsed.value = !isCollapsed.value
}

/**
 * 退出登录
 */
function handleLogout() {
  if (confirm('确定要退出登录吗？')) {
    logout()
  }
}
</script>

<style scoped>
.admin-layout {
  display: flex;
  height: 100vh;
  background: #f3f4f6;
}

/* 侧边栏 */
.sidebar {
  width: 240px;
  background: linear-gradient(180deg, #1e1b4b 0%, #312e81 100%);
  color: white;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
  overflow: hidden;
}

.sidebar.collapsed {
  width: 64px;
}

.sidebar-header {
  padding: 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  text-align: center;
}

.logo-text {
  font-size: 20px;
  font-weight: 700;
}

.logo-icon {
  font-size: 28px;
}

.nav-menu {
  flex: 1;
  padding: 16px 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 20px;
  color: rgba(255, 255, 255, 0.7);
  text-decoration: none;
  transition: all 0.2s;
  border-left: 3px solid transparent;
}

.nav-item:hover {
  background: rgba(255, 255, 255, 0.1);
  color: white;
}

.nav-item.active {
  background: rgba(99, 102, 241, 0.5);
  color: white;
  border-left-color: #818cf8;
}

.icon {
  font-size: 18px;
  min-width: 24px;
  text-align: center;
}

.text {
  font-size: 14px;
  font-weight: 500;
}

.collapse-btn {
  margin: 16px;
  padding: 8px;
  background: rgba(255, 255, 255, 0.1);
  border: none;
  border-radius: 6px;
  color: white;
  cursor: pointer;
  transition: background 0.2s;
}

.collapse-btn:hover {
  background: rgba(255, 255, 255, 0.2);
}

/* 主内容区 */
.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.topbar {
  height: 60px;
  background: white;
  border-bottom: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}

.topbar h3 {
  color: #1f2937;
  font-size: 18px;
}

.topbar-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #374151;
  font-weight: 500;
}

.role-badge {
  padding: 2px 8px;
  background: #ede9fe;
  color: #7c3aed;
  border-radius: 12px;
  font-size: 12px;
}

.logout-btn {
  padding: 6px 16px;
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
  border-radius: 6px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.logout-btn:hover {
  background: #dc2626;
  color: white;
}

.content-area {
  flex: 1;
  overflow-y: auto;
  padding: 0;
}
</style>