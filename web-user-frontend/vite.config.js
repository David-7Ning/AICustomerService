import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],

  /**
   * 开发服务器配置
   *
   * proxy: 代理配置
   * 解决开发环境的跨域问题：
   * 前端运行在 http://localhost:5173
   * 后端运行在 http://localhost:8000
   * 浏览器同源策略阻止直接跨域请求
   *
   * 解决方案：Vite 开发服务器作为中间人
   * 前端 → Vite(/api/*) → 后端(http://localhost:8000/api/*)
   */
  server: {
    port: 5173,
    proxy: {
      // 将所有 /api 开头的请求代理到后端
      '/api': {
        target: 'http://localhost:8000',  // 后端地址
        changeOrigin: true,                // 修改请求头中的 Origin
        // 不重写路径，保持 /api/chat/ask 等
      },
    },
  },
})