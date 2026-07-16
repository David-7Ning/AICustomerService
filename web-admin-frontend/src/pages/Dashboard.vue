<template>
  <!--
    仪表盘 - 数据概览

    显示系统关键指标：
    - 知识库文档数量
    - 总分块数量
    - 对话次数统计
    - 系统状态
  -->
  <div class="dashboard">
    <h2>📊 数据概览</h2>

    <!-- 统计卡片 -->
    <div class="stats-grid">
      <!-- 文档数 -->
      <div class="stat-card">
        <div class="stat-icon">📚</div>
        <div class="stat-info">
          <span class="stat-value">{{ stats.documentCount }}</span>
          <span class="stat-label">知识库文档</span>
        </div>
      </div>

      <!-- 分块数 -->
      <div class="stat-card">
        <div class="stat-icon">📄</div>
        <div class="stat-info">
          <span class="stat-value">{{ stats.chunkCount }}</span>
          <span class="stat-label">总分块数</span>
        </div>
      </div>

      <!-- 服务状态 -->
      <div class="stat-card">
        <div class="stat-icon" :class="{ online: stats.isOnline }">🟢</div>
        <div class="stat-info">
          <span class="stat-value">{{ stats.isOnline ? '正常' : '异常' }}</span>
          <span class="stat-label">服务状态</span>
        </div>
      </div>

      <!-- Embedding 模型 -->
      <div class="stat-card">
        <div class="stat-icon">🧠</div>
        <div class="stat-info">
          <span class="stat-value small">BGE-zh</span>
          <span class="stat-label">向量模型</span>
        </div>
      </div>

      <!-- LLM -->
      <div class="stat-card">
        <div class="stat-icon">🤖</div>
        <div class="stat-info">
          <span class="stat-value small">DeepSeek</span>
          <span class="stat-label">语言模型</span>
        </div>
      </div>
    </div>

    <!-- 快捷操作 -->
    <div class="quick-actions">
      <h3>⚡ 快捷操作</h3>
      <div class="actions-grid">
        <router-link to="/knowledge" class="action-btn">
          📤 上传文档
        </router-link>
        <router-link to="/chat-test" class="action-btn">
          💬 测试对话
        </router-link>
        <a href="/docs" target="_blank" class="action-btn">
          📖 API 文档
        </a>
      </div>
    </div>

    <!-- 最近上传的文档 -->
    <div class="recent-docs">
      <h3>📋 最近上传</h3>
      <div v-if="recentDocs.length === 0" class="empty-state">
        暂无文档，<router-link to="/knowledge">去上传</router-link>
      </div>
      <table v-else class="docs-table">
        <thead>
          <tr>
            <th>文件名</th>
            <th>类型</th>
            <th>分块数</th>
            <th>状态</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="doc in recentDocs" :key="doc.id">
            <td>{{ doc.filename }}</td>
            <td>{{ doc.file_type?.toUpperCase() }}</td>
            <td>{{ doc.chunk_count }}</td>
            <td>
              <span :class="['status', doc.status]">
                {{ statusText(doc.status) }}
              </span>
            </td>
            <td>{{ formatTime(doc.created_at) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getDocuments } from '../api/knowledge.js'

// 统计数据
const stats = ref({
  documentCount: 0,
  chunkCount: 0,
  isOnline: true,
})

// 最近文档
const recentDocs = ref([])

/**
 * 加载仪表盘数据
 */
async function loadDashboardData() {
  try {
    const result = await getDocuments(1, 5)
    recentDocs.value = result.items || []

    // 计算统计数据
    stats.value.documentCount = result.total || 0
    stats.value.chunkCount = result.items.reduce((sum, doc) => sum + (doc.chunk_count || 0), 0)
  } catch (error) {
    console.error('加载数据失败:', error)
    stats.value.isOnline = false
  }
}

/**
 * 状态文本映射
 */
function statusText(status) {
  const map = {
    pending: '待处理',
    processing: '处理中',
    completed: '已完成',
    failed: '失败',
  }
  return map[status] || status
}

/**
 * 格式化时间
 */
function formatTime(isoString) {
  if (!isoString) return '-'
  return new Date(isoString).toLocaleString('zh-CN')
}

// 页面加载时获取数据
onMounted(loadDashboardData)
</script>

<style scoped>
.dashboard {
  padding: 24px;
}

h2 {
  color: #1f2937;
  margin-bottom: 24px;
}

/* 统计卡片网格 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 20px;
  margin-bottom: 32px;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  transition: transform 0.2s;
}

.stat-card:hover {
  transform: translateY(-2px);
}

.stat-icon {
  font-size: 36px;
}

.stat-icon.online {
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 28px;
  font-weight: 700;
  color: #1f2937;
}

.stat-value.small {
  font-size: 18px;
}

.stat-label {
  font-size: 14px;
  color: #6b7280;
  margin-top: 4px;
}

/* 快捷操作 */
.quick-actions {
  background: white;
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 32px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.quick-actions h3 {
  color: #374151;
  margin-bottom: 16px;
}

.actions-grid {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.action-btn {
  padding: 10px 20px;
  background: #f3f4f6;
  border-radius: 8px;
  text-decoration: none;
  color: #374151;
  font-weight: 500;
  transition: all 0.2s;
}

.action-btn:hover {
  background: #667eea;
  color: white;
}

/* 最近文档 */
.recent-docs {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.recent-docs h3 {
  color: #374151;
  margin-bottom: 16px;
}

.empty-state {
  text-align: center;
  color: #9ca3af;
  padding: 40px;
}

.empty-state a {
  color: #667eea;
  text-decoration: none;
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

.status {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 13px;
  font-weight: 500;
}

.status.completed {
  background: #d1fae5;
  color: #065f46;
}

.status.pending,
.status.processing {
  background: #fef3c7;
  color: #92400e;
}

.status.failed {
  background: #fee2e2;
  color: #991b1b;
}
</style>