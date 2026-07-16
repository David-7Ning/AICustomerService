/**
 * API 基础封装
 *
 * 统一处理：
 * - Token 自动附加到请求头
 * - 响应错误统一处理
 * - 请求/响应拦截
 */

const API_BASE = '/api'

/**
 * 获取存储的 Token
 */
function getToken() {
  return localStorage.getItem('admin_token') || ''
}

/**
 * 通用请求函数
 *
 * @param {string} url - 请求路径
 * @param {object} options - fetch 配置
 * @returns {Promise<any>} 解析后的 JSON 数据
 */
async function request(url, options = {}) {
  const token = getToken()

  const response = await fetch(`${API_BASE}${url}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })

  // 处理 HTTP 错误
  if (!response.ok) {
    if (response.status === 401) {
      // Token 过期或无效，清除并跳转登录
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_user')
      window.location.href = '/login'
      throw new Error('登录已过期')
    }

    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || `请求失败 (${response.status})`)
  }

  return response.json()
}

// 导出各种请求方法
export const get = (url) => request(url)
export const post = (url, data) => request(url, { method: 'POST', body: JSON.stringify(data) })
export const del = (url) => request(url, { method: 'DELETE' })

// 导出原始 request 函数用于特殊场景（如文件上传）
export { request }