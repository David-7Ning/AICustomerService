/**
 * 应用入口文件
 *
 * 初始化 Vue 应用，注册路由插件
 */
import { createApp } from 'vue'
import App from './App.vue'
import router from './router/index.js'

// 创建并挂载应用
const app = createApp(App)

// 注册路由
app.use(router)

// 挂载到 DOM
app.mount('#app')