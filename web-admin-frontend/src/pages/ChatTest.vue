<template>
  <!--
    客服对话测试页面

    管理员可以在后台直接体验智能客服功能，
    用于测试知识库效果和调试问题。
  -->
  <div class="chat-test-page">
    <div class="page-header">
      <h2>💬 客服对话测试</h2>
      <p>模拟用户提问，测试 RAG 系统回答效果</p>
    </div>

    <!-- 聊天区域 -->
    <div class="chat-wrapper">
      <ChatWindow />
    </div>
  </div>
</template>

<script setup>
/**
 * ChatTest 页面
 *
 * 复用用户端的 ChatWindow 组件，
 * 保持一致的交互体验。
 */
import ChatWindow from '../components/ChatWindow.vue'
</script>

<style scoped>
.chat-test-page {
  padding: 24px;
  height: calc(100vh - 60px);
}

.page-header h2 {
  color: #1f2937;
  margin-bottom: 8px;
}

.page-header p {
  color: #6b7280;
  margin-bottom: 20px;
}

.chat-wrapper {
  height: calc(100% - 80px);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.1);
}
</style>