<template>
  <!--
    管理后台根组件

    只负责渲染路由视图，
    路由守卫处理登录验证
  -->
  <router-view />
</template>

<script setup>
/**
 * App 组件 - 管理后台入口
 */
</script>

<style>
/* 全局样式重置 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  background: #f3f4f6;
}

#app {
  min-height: 100vh;
}
</style>