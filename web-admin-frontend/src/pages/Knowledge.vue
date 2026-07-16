<template>
  <!--
    知识库管理页面

    功能：
    - 文件上传（拖拽或点击）
    - 文档列表展示
    - 删除文档
    - 上传进度显示
  -->
  <div class="knowledge-page">
    <div class="page-header">
      <h2>📚 知识库管理</h2>
      <p>上传文档到知识库，AI 将基于这些内容回答用户问题</p>
    </div>

    <!-- 上传区域 -->
    <div
      class="upload-area"
      :class="{ dragging: isDragging }"
      @dragover.prevent="isDragging = true"
      @dragleave.prevent="isDragging = false"
      @drop.prevent="handleDrop"
      @click="triggerFileInput"
    >
      <input
        ref="fileInput"
        type="file"
        accept=".pdf,.txt,.md,.docx"
        @change="handleFileSelect"
        style="display: none"
      />
      <div class="upload-icon">📤</div>
      <p>拖拽文件到这里，或 <span class="highlight">点击上传</span></p>
      <small>支持 PDF、TXT、MD、DOCX 格式，最大 50MB</small>
    </div>

    <!-- 上传状态 -->
    <div v-if="uploadStatus" :class="['upload-status', uploadStatus.type]">
      {{ uploadStatus.message }}
    </div>

    <!-- 文档列表 -->
    <div class="documents-section">
      <div class="section-header">
        <h3>已上传文档 ({{ total }})</h3>
        <button @click="loadDocuments" class="refresh-btn">🔄 刷新</button>
      </div>

      <!-- 加载中 -->
      <div v-if="isLoading" class="loading-state">
        加载中...
      </div>

      <!-- 空状态 -->
      <div v-else-if="documents.length === 0" class="empty-state">
        📭 暂无文档，请先上传
      </div>

      <!-- 文档表格 -->
      <table v-else class="docs-table">
        <thead>
          <tr>
            <th>文件名</th>
            <th>类型</th>
            <th>大小</th>
            <th>分块数</th>
            <th>状态</th>
            <th>上传时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="doc in documents" :key="doc.id">
            <td class="filename">{{ doc.filename }}</td>
            <td>{{ doc.file_type?.toUpperCase() }}</td>
            <td>{{ formatSize(doc.file_size) }}</td>
            <td>{{ doc.chunk_count }}</td>
            <td>
              <span :class="['status', doc.status]">{{ statusText(doc.status) }}</span>
            </td>
            <td>{{ formatTime(doc.created_at) }}</td>
            <td>
              <button
                @click="handleDelete(doc.id, doc.filename)"
                class="delete-btn"
              >
                🗑️ 删除
              </button>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- 分页 -->
      <div v-if="totalPages > 1" class="pagination">
        <button
          @click="changePage(currentPage - 1)"
          :disabled="currentPage <= 1"
        >
          ‹ 上一页
        </button>
        <span>{{ currentPage }} / {{ totalPages }}</span>
        <button
          @click="changePage(currentPage + 1)"
          :disabled="currentPage >= totalPages"
        >
          下一页 ›
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getDocuments, deleteDocument, uploadDocument } from '../api/knowledge.js'

// 数据状态
const documents = ref([])
const isLoading = ref(false)
const currentPage = ref(1)
const pageSize = 10
const total = ref(0)
const totalPages = ref(0)

// 上传状态
const isDragging = ref(false)
const fileInput = ref(null)
const uploadStatus = ref(null)

/**
 * 加载文档列表
 */
async function loadDocuments() {
  isLoading.value = true
  try {
    const result = await getDocuments(currentPage.value, pageSize)
    documents.value = result.items || []
    total.value = result.total || 0
    totalPages.value = result.total_pages || 1
  } catch (error) {
    console.error('加载失败:', error)
    alert('加载文档列表失败')
  } finally {
    isLoading.value = false
  }
}

/**
 * 触发文件选择对话框
 */
function triggerFileInput() {
  fileInput.value?.click()
}

/**
 * 处理文件选择
 */
async function handleFileSelect(event) {
  const file = event.target.files[0]
  if (file) await handleUpload(file)
}

/**
 * 处理拖拽上传
 */
async function handleDrop(event) {
  isDragging.value = false
  const file = event.dataTransfer.files[0]
  if (file) await handleUpload(file)
}

/**
 * 执行上传
 */
async function handleUpload(file) {
  // 验证文件类型
  const allowedTypes = ['.pdf', '.txt', '.md', '.docx']
  const ext = '.' + file.name.split('.').pop().toLowerCase()
  if (!allowedTypes.includes(ext)) {
    uploadStatus.value = { type: 'error', message: `不支持的格式: ${ext}` }
    return
  }

  // 验证文件大小（50MB）
  if (file.size > 50 * 1024 * 1024) {
    uploadStatus.value = { type: 'error', message: '文件过大，最大允许 50MB' }
    return
  }

  uploadStatus.value = { type: 'info', message: `正在上传: ${file.name}...` }

  try {
    const result = await uploadDocument(file)
    uploadStatus.value = { type: 'success', message: `✅ 上传成功！分块数: ${result.document.chunk_count}` }

    // 刷新列表
    await loadDocuments()

    // 3秒后清除提示
    setTimeout(() => { uploadStatus.value = null }, 3000)
  } catch (error) {
    uploadStatus.value = { type: 'error', message: `❌ 上传失败: ${error.message}` }
  }
}

/**
 * 删除文档
 */
async function handleDelete(docId, filename) {
  if (!confirm(`确定要删除 "${filename}" 吗？\n删除后相关的向量数据也会被移除。`)) return

  try {
    await deleteDocument(docId)
    alert('删除成功')
    await loadDocuments()
  } catch (error) {
    alert(`删除失败: ${error.message}`)
  }
}

/**
 * 换页
 */
function changePage(page) {
  if (page >= 1 && page <= totalPages.value) {
    currentPage.value = page
    loadDocuments()
  }
}

// 工具函数
function formatSize(bytes) {
  if (!bytes) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

function statusText(status) {
  const map = { pending: '待处理', processing: '处理中', completed: '已完成', failed: '失败' }
  return map[status] || status
}

function formatTime(isoString) {
  if (!isoString) return '-'
  return new Date(isoString).toLocaleString('zh-CN')
}

// 页面加载时获取数据
onMounted(loadDocuments)
</script>

<style scoped>
.knowledge-page {
  padding: 24px;
  max-width: 1200px;
}

.page-header h2 {
  color: #1f2937;
  margin-bottom: 8px;
}

.page-header p {
  color: #6b7280;
  margin-bottom: 24px;
}

/* 上传区域 */
.upload-area {
  border: 2px dashed #d1d5db;
  border-radius: 12px;
  padding: 48px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  background: #fafafa;
  margin-bottom: 24px;
}

.upload-area:hover,
.upload-area.dragging {
  border-color: #667eea;
  background: #eef2ff;
}

.upload-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.upload-area p {
  color: #374151;
  font-size: 16px;
}

.highlight {
  color: #667eea;
  font-weight: 600;
}

.upload-area small {
  color: #9ca3af;
  margin-top: 8px;
  display: block;
}

/* 上传状态 */
.upload-status {
  padding: 12px 16px;
  border-radius: 8px;
  margin-bottom: 16px;
  text-align: center;
}

.upload-status.info {
  background: #dbeafe;
  color: #1e40af;
}

.upload-status.success {
  background: #d1fae5;
  color: #065f46;
}

.upload-status.error {
  background: #fee2e2;
  color: #991b1b;
}

/* 文档区域 */
.documents-section {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.section-header h3 {
  color: #374151;
}

.refresh-btn {
  padding: 6px 12px;
  background: #f3f4f6;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.2s;
}

.refresh-btn:hover {
  background: #e5e7eb;
}

.loading-state,
.empty-state {
  text-align: center;
  padding: 40px;
  color: #9ca3af;
}

.docs-table {
  width: 100%;
  border-collapse: collapse;
}

.docs-table th,
.docs-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #e5e7eb;
}

.docs-table th {
  color: #6b7280;
  font-weight: 600;
  font-size: 13px;
}

.filename {
  max-width: 250px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status {
  padding: 4px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
}

.status.completed { background: #d1fae5; color: #065f46; }
.status.pending,
.status.processing { background: #fef3c7; color: #92400e; }
.status.failed { background: #fee2e2; color: #991b1b; }

.delete-btn {
  padding: 6px 12px;
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
}

.delete-btn:hover {
  background: #dc2626;
  color: white;
}

/* 分页 */
.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 16px;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #e5e7eb;
}

.pagination button {
  padding: 8px 16px;
  background: white;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  cursor: pointer;
}

.pagination button:not(:disabled):hover {
  background: #667eea;
  color: white;
  border-color: #667eea;
}

.pagination button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
</style>