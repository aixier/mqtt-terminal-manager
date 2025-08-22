<template>
  <div class="not-found">
    <el-result
      icon="warning"
      title="404"
      sub-title="抱歉，您访问的页面不存在"
    >
      <template #extra>
        <el-button type="primary" @click="goHome">返回首页</el-button>
      </template>
    </el-result>
  </div>
</template>

<script>
import { useRouter } from 'vue-router'
import { onMounted } from 'vue'

export default {
  name: 'NotFoundView',
  setup() {
    const router = useRouter()
    
    const goHome = () => {
      router.push('/dashboard')
    }
    
    // 自动重定向MQTT监控工具
    const redirectIfNeeded = () => {
      // 获取当前URL参数
      const urlParams = new URLSearchParams(window.location.search)
      const toolId = urlParams.get('toolId')
      
      // 如果是MQTT监控工具，自动重定向
      if (toolId === 'mqtt-monitor') {
        console.log('⚠️ 检测到MQTT监控工具404，自动重定向...')
        setTimeout(() => {
          router.push('/tools/mqtt-monitor' + window.location.search)
        }, 100)
      }
    }
    
    // 组件挂载时检查
    onMounted(() => {
      console.log('🔍 NotFound组件已挂载，路径:', window.location.pathname)
      redirectIfNeeded()
    })
    
    return {
      goHome
    }
  }
}
</script>

<style scoped>
.not-found {
  height: 100%;
  display: flex;
  justify-content: center;
  align-items: center;
}
</style> 