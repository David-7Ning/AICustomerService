/**
 * 知识库管理 API
 *
 * 处理文档的上传、列表、删除等操作
 */
import { get, post, del, request } from './index.js'

/**
 * 上传文档到知识库
 *
 * @param {File} file - 要上传的文件
 * @returns {Promise<{message, document}>} 上传结果
 */
export async function uploadDocument(file) {
  const token = localStorage.getItem('admin_token') || ''

  // 文件上传需要使用 FormData，不能 JSON 序列化
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch('/api/knowledge/upload', {
    method: 'POST',
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      // 注意：不要设置 Content-Type，让浏览器自动设置 multipart/form-data boundary
    },
    body: formData,
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))
    throw new Error(error.detail || '上传失败')
  }

  return response.json()
}

/**
 * 获取文档列表（分页）
 *
 * @param {number} page - 页码
 * @param {number} pageSize - 每页数量
 * @returns {Promise<{items, total, page, total_pages}>}
 */
export async function getDocuments(page = 1, pageSize = 20) {
  return get(`/knowledge/documents?page=${page}&page_size=${pageSize}`)
}

/**
 * 删除文档
 *
 * @param {number} docId - 文档 ID
 */
export async function deleteDocument(docId) {
  return del(`/knowledge/${docId}`)
}