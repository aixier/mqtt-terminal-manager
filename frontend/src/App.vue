<template>
  <div class="app-container">
    <router-view />
  </div>
</template>

<script>
import { onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'

export default {
  setup() {
    const router = useRouter()
    const route = useRoute()
    
    // 处理可能的导航错误
    const handleNavigation = () => {
      // 获取URL参数
      const urlParams = new URLSearchParams(window.location.search)
      const toolId = urlParams.get('toolId')
      
      // 如果是MQTT监控工具且不在正确的路径
      if (toolId === 'mqtt-monitor' && !window.location.pathname.includes('/tools/mqtt-monitor')) {
        console.log('🔄 检测到MQTT工具但不在正确的路径，正在重定向...')
        router.push('/tools/mqtt-monitor' + window.location.search)
      }
    }
    
    // 监听路由变化
    watch(() => route.fullPath, () => {
      console.log('📍 路由变化:', route.fullPath)
    })
    
    onMounted(() => {
      console.log('🚀 App已挂载，当前路径:', window.location.pathname)
      handleNavigation()
    })
  }
}
</script>

<style>
html, body {
  margin: 0;
  padding: 0;
  height: 100%;
  font-family: "Helvetica Neue", Helvetica, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", Arial, sans-serif;
}

#app, .app-container {
  height: 100vh;
  width: 100vw;
}

* {
  box-sizing: border-box;
}
</style> 