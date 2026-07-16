<template>
  <!--
    智能客服聊天窗口组件

    功能：
    - 显示聊天消息列表（用户 + AI）
    - 输入框发送问题
    - 加载状态显示
    - 参考来源展示
    - 自动滚动到最新消息
  -->
  <div class="chat-container">
    <!-- 聊天头部 -->
    <div class="chat-header">
      <div class="header-avatar">🤖</div>
      <div class="header-info">
        <h2>智能客服</h2>
        <span class="status" :class="{ online: isOnline }">
          {{ isOnline ? '在线' : '离线' }}
        </span>
      </div>
    </div>

    <!-- 消息列表区域 -->
    <div class="messages-wrapper" ref="messagesContainer">
      <!-- 欢迎消息（首次加载显示） -->
      <div v-if="messages.length === 0" class="welcome-message">
        <div class="welcome-icon">💬</div>
        <h3>你好！我是智能客服助手</h3>
        <p>我可以帮您解答关于产品使用、退款、发票等问题。</p>
        <p>试试问我：<br/>"如何申请退款？"<br/>"怎么开发票？"</p>
      </div>

      <!-- 消息列表 -->
      <div
        v-for="(message, index) in messages"
        :key="index"
        class="message"
        :class="message.role"
      >
        <!-- 头像 -->
        <div class="avatar">
          {{ message.role === 'user' ? '👤' : '🤖' }}
        </div>

        <!-- 消息内容 -->
        <div class="content">
          <div class="bubble" v-html="formatMessage(message.content)"></div>

          <!-- AI 回答的参考来源 -->
          <div v-if="message.sources && message.sources.length > 0" class="sources">
            <details>
              <summary>📚 参考来源 ({{ message.sources.length }}条)</summary>
              <div
                v-for="(source, idx) in message.sources"
                :key="idx"
                class="source-item"
              >
                <small>{{ source.metadata?.source || '知识库' }}</small>
                <p>{{ source.content }}</p>
              </div>
            </details>
          </div>
        </div>
      </div>

      <!-- 加载中指示器 -->
      <div v-if="isLoading" class="message assistant">
        <div class="avatar">🤖</div>
        <div class="content">
          <div class="bubble loading">
            <span class="dot"></span>
            <span class="dot"></span>
            <span class="dot"></span>
          </div>
        </div>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="input-area">
      <form @submit.prevent="sendMessage" class="input-form">
        <textarea
          v-model="inputMessage"
          @keydown.enter.exact.prevent="sendMessage"
          placeholder="输入您的问题... (按 Enter 发送)"
          rows="1"
          ref="inputField"
          :disabled="isLoading"
        ></textarea>
        <button
          type="submit"
          class="send-btn"
          :disabled="!inputMessage.trim() || isLoading"
        >
          {{ isLoading ? '思考中...' : '发送' }}
        </button>
      </form>
      <p class="disclaimer">
        ⚠️ 回答基于知识库生成，仅供参考
      </p>
    </div>
  </div>
</template>

<script setup>
/**
 * ChatWindow 组件 - 智能客服对话窗口
 *
 * 核心功能：
 * 1. 管理消息状态（messages 数组）
 * 2. 处理用户输入和发送
 * 3. 调用后端 API 获取回答
 * 4. 格式化显示 Markdown 内容
 * 5. 自动滚动到最新消息
 */
import { ref, nextTick, onMounted } from 'vue'
import { askQuestion } from '../api/chat.js'

// 响应式数据
const messages = ref([])           // 消息列表
const inputMessage = ref('')       // 当前输入
const isLoading = ref(false)       // 是否正在加载
const isOnline = ref(true)         // 服务是否在线
const messagesContainer = ref(null) // 消息容器 DOM 引用
const inputField = ref(null)       // 输入框 DOM 引用

/**
 * 发送消息
 *
 * 流程：
 * 1. 验证输入不为空
 * 2. 将用户消息添加到列表
 * 3. 清空输入框
 * 4. 调用 API 获取 AI 回答
 * 5. 将 AI 回答添加到列表
 * 6. 滚动到底部
 */
async function sendMessage() {
  const question = inputMessage.value.trim()

  // 验证输入
  if (!question || isLoading.value) return

  // 添加用户消息
  messages.value.push({
    role: 'user',
    content: question,
  })

  // 清空输入并禁用
  inputMessage.value = ''
  isLoading.value = true

  // 滚动到底部
  await scrollToBottom()

  try {
    // 调用后端 API
    const result = await askQuestion(question)

    // 添加 AI 回答
    messages.value.push({
      role: 'assistant',
      content: result.answer,
      sources: result.sources,
    })
  } catch (error) {
    console.error('问答失败:', error)
    // 添加错误提示
    messages.value.push({
      role: 'assistant',
      content: `抱歉，出了点问题：${error.message}`,
    })
  } finally {
    isLoading.value = false
    await scrollToBottom()
  }
}

/**
 * 格式化消息内容
 *
 * 简单处理：将换行符转为 <br/>
 * 生产环境可引入 marked 库解析完整 Markdown
 */
function formatMessage(content) {
  if (!content) return ''
  return content
    .replace(/\n/g, '<br>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
}

/**
 * 滚动到消息列表底部
 *
 * 使用 nextTick 确保 DOM 更新完成后再滚动
 */
async function scrollToBottom() {
  await nextTick()
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

// 组件挂载时聚焦输入框
onMounted(() => {
  if (inputField.value) {
    inputField.value.focus()
  }
})
</script>

<style scoped>
/* 容器样式 */
.chat-container {
  display: flex;
  flex-direction: column;
  height: 100vh;
  max-width: 800px;
  margin: 0 auto;
  background: #f5f7fa;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}

/* 头部样式 */
.chat-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.header-avatar {
  width: 48px;
  height: 48px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.header-info h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
}

.status {
  font-size: 12px;
  opacity: 0.9;
}

.status.online::before {
  content: '●';
  color: #4ade80;
  margin-right: 4px;
}

/* 消息区域 */
.messages-wrapper {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  scroll-behavior: smooth;
}

/* 欢迎消息 */
.welcome-message {
  text-align: center;
  padding: 40px 20px;
  color: #6b7280;
}

.welcome-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.welcome-message h3 {
  color: #374151;
  margin-bottom: 8px;
}

.welcome-message p {
  line-height: 1.6;
  margin: 8px 0;
}

/* 单条消息 */
.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
  animation: fadeIn 0.3s ease-in;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 用户消息靠右 */
.message.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
}

.content {
  max-width: 70%;
}

/* 消息气泡 */
.bubble {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  word-wrap: break-word;
}

.message.user .bubble {
  background: #667eea;
  color: white;
  border-top-right-radius: 4px;
}

.message.assistant .bubble {
  background: white;
  color: #374151;
  border-top-left-radius: 4px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

/* 参考来源 */
.sources {
  margin-top: 8px;
}

.sources details {
  background: #fef3c7;
  border-radius: 8px;
  padding: 8px 12px;
  cursor: pointer;
}

.sources summary {
  font-size: 13px;
  color: #92400e;
  font-weight: 500;
}

.source-item {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed #fcd34d;
}

.source-item small {
  color: #b45309;
  font-weight: 500;
}

.source-item p {
  margin: 4px 0 0;
  font-size: 13px;
  color: #78350f;
  line-height: 1.4;
}

/* 加载动画 */
.loading {
  display: flex;
  gap: 6px;
  padding: 16px !important;
}

.dot {
  width: 8px;
  height: 8px;
  background: #667eea;
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
}

.dot:nth-child(1) { animation-delay: -0.32s; }
.dot:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% {
    transform: scale(0);
  }
  40% {
    transform: scale(1);
  }
}

/* 输入区域 */
.input-area {
  padding: 16px 20px;
  background: white;
  border-top: 1px solid #e5e7eb;
}

.input-form {
  display: flex;
  gap: 12px;
  align-items: flex-end;
}

textarea {
  flex: 1;
  padding: 12px 16px;
  border: 2px solid #e5e7eb;
  border-radius: 24px;
  resize: none;
  font-size: 15px;
  line-height: 1.4;
  outline: none;
  transition: border-color 0.2s;
  font-family: inherit;
}

textarea:focus {
  border-color: #667eea;
}

textarea:disabled {
  background: #f9fafb;
}

.send-btn {
  padding: 10px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 24px;
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.send-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
}

.send-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.disclaimer {
  text-align: center;
  font-size: 12px;
  color: #9ca3af;
  margin: 8px 0 0;
}
</style>