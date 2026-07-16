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
  max-width: 900px;
  margin: 0 auto;
  background: #ffffff;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  overflow: hidden;
}

/* 头部样式 */
.chat-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 24px;
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.header-avatar {
  width: 44px;
  height: 44px;
  background: rgba(255, 255, 255, 0.15);
  backdrop-filter: blur(10px);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.header-info h2 {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  letter-spacing: -0.3px;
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
  padding: 24px;
  scroll-behavior: smooth;
  background: #f9fafb;
}

/* 欢迎消息 */
.welcome-message {
  text-align: center;
  padding: 48px 24px;
  color: #6b7280;
}

.welcome-icon {
  font-size: 56px;
  margin-bottom: 20px;
  animation: float 3s ease-in-out infinite;
}

@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-10px); }
}

.welcome-message h3 {
  color: #111827;
  margin-bottom: 10px;
  font-size: 22px;
  font-weight: 600;
}

.welcome-message p {
  line-height: 1.7;
  margin: 10px 0;
  font-size: 15px;
  color: #6b7280;
}

/* 单条消息 */
.message {
  display: flex;
  gap: 14px;
  margin-bottom: 24px;
  animation: slideIn 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes slideIn {
  from {
    opacity: 0;
    transform: translateY(15px) scale(0.98);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

/* 用户消息靠右 */
.message.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: linear-gradient(135deg, #e5e7eb 0%, #d1d5db 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06);
}

.content {
  max-width: 72%;
}

/* 消息气泡 */
.bubble {
  padding: 14px 18px;
  border-radius: 16px;
  line-height: 1.65;
  word-wrap: break-word;
  font-size: 15px;
  transition: all 0.2s;
}

.bubble:hover {
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
}

.message.user .bubble {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border-top-right-radius: 6px;
  box-shadow: 0 4px 12px rgba(59, 130, 246, 0.25);
}

.message.assistant .bubble {
  background: white;
  color: #374151;
  border-top-left-radius: 6px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  border: 1px solid #f3f4f6;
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
  padding: 18px !important;
}

.dot {
  width: 9px;
  height: 9px;
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
  box-shadow: 0 2px 4px rgba(59, 130, 246, 0.3);
}

.dot:nth-child(1) { animation-delay: -0.32s; }
.dot:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% {
    transform: scale(0);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}

/* 输入区域 */
.input-area {
  padding: 20px 24px;
  background: white;
  border-top: 1px solid #f3f4f6;
}

.input-form {
  display: flex;
  gap: 14px;
  align-items: flex-end;
}

textarea {
  flex: 1;
  padding: 14px 20px;
  border: 2px solid #e5e7eb;
  border-radius: 14px;
  resize: none;
  font-size: 15px;
  line-height: 1.5;
  outline: none;
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
  font-family: inherit;
  background: #f9fafb;
}

textarea:focus {
  border-color: #3b82f6;
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.08);
  background: white;
}

textarea::placeholder {
  color: #9ca3af;
}

textarea:disabled {
  background: #f3f4f6;
  cursor: not-allowed;
}

.send-btn {
  padding: 12px 28px;
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
  border: none;
  border-radius: 12px;
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
  white-space: nowrap;
  letter-spacing: 0.2px;
  box-shadow: 0 2px 8px rgba(59, 130, 246, 0.25);
}

.send-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(59, 130, 246, 0.35);
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
}

.send-btn:active:not(:disabled) {
  transform: translateY(0);
  box-shadow: 0 2px 8px rgba(59, 130, 246, 0.25);
}

.send-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  transform: none;
  box-shadow: none;
}

.disclaimer {
  text-align: center;
  font-size: 13px;
  color: #9ca3af;
  margin: 10px 0 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .chat-container {
    max-width: 100%;
  }

  .messages-wrapper {
    padding: 16px;
  }

  .content {
    max-width: 85%;
  }

  .input-area {
    padding: 16px;
  }

  textarea {
    padding: 12px 16px;
    font-size: 14px;
  }

  .send-btn {
    padding: 12px 22px;
    font-size: 14px;
  }
}
</style>