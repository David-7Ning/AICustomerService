/**
 * 认证相关 API
 *
 * 处理登录、注册等认证操作
 */
import { post } from './index.js'

/**
 * 管理员登录
 *
 * @param {string} username - 用户名
 * @param {string} password - 密码
 * @returns {Promise<{access_token, username, role}>} 登录成功信息
 */
export async function login(username, password) {
  const result = await post('/auth/login', { username, password })

  // 存储登录信息
  localStorage.setItem('admin_token', result.access_token)
  localStorage.setItem('admin_user', JSON.stringify({
    username: result.username,
    role: result.role,
  }))

  return result
}

/**
 * 检查是否已登录
 */
export function isLoggedIn() {
  return !!localStorage.getItem('admin_token')
}

/**
 * 获取当前用户信息
 */
export function getCurrentUser() {
  const userStr = localStorage.getItem('admin_user')
  return userStr ? JSON.parse(userStr) : null
}

/**
 * 退出登录
 */
export function logout() {
  localStorage.removeItem('admin_token')
  localStorage.removeItem('admin_user')
  window.location.href = '/login'
}