/**
 * 智能客服 API（管理后台用）
 *
 * 管理员可以在后台体验客服对话功能
 */
import { post, get } from './index.js'

/**
 * 发送问题给智能客服
 *
 * @param {string} question - 用户的问题
 * @returns {Promise<{answer, sources}>}
 */
export async function askQuestion(question) {
  return post('/chat/ask', { question })
}