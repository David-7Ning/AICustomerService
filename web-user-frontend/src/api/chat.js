/**
 * 智能客服 API 接口封装
 *
 * 封装所有与后端通信的 HTTP 请求，
 * 统一处理错误、格式化响应数据。
 *
 * 为什么单独抽离 API 层？
 * =====================
 * 1. 复用性：多个组件可以共用同一个请求函数
 * 2. 可维护：后端接口变更只需改这里，不用到处找
 * 3. 可测试：方便 mock 数据进行单元测试
 */

// 后端 API 基础地址
// 开发环境通过 Vite 代理转发，避免跨域问题
const API_BASE = '/api'

/**
 * 发送问题给智能客服（单次问答）
 *
 * @param {string} question - 用户的问题
 * @returns {Promise<{answer: string, sources: Array}>} AI 的回答和参考来源
 */
export async function askQuestion(question) {
  const response = await fetch(`${API_BASE}/chat/ask`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ question }),
  })

  // 检查 HTTP 状态码
  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.detail || '请求失败')
  }

  return response.json()
}