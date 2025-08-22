<template>
  <div class="dashboard-container">
    <el-container>
      <!-- 侧边栏 -->
      <el-aside width="220px">
        <div class="logo">
          <h1>RabbitMQ管理</h1>
        </div>
        <el-menu
          router
          :default-active="activeMenu"
          background-color="#304156"
          text-color="#bfcbd9"
          active-text-color="#409EFF"
        >
          <el-menu-item index="/dashboard/overview">
            <span>系统概览</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/queues">
            <span>队列管理</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/exchanges">
            <span>交换机管理</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/bindings">
            <span>绑定关系</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/messages">
            <span>消息管理</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/topics">
            <span>主题管理</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/mqtt-monitor">
            <span>MQTT监控</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/topic-debugger">
            <span>主题调试器</span>
          </el-menu-item>
          
          <el-menu-item index="/dashboard/environment">
            <span>环境配置</span>
          </el-menu-item>
        </el-menu>
      </el-aside>
      
      <!-- 主要内容区 -->
      <el-container>
        <!-- 顶部导航 -->
        <el-header>
          <div class="header-container">
            <div class="environment-selector">
              <el-select v-model="currentEnv" placeholder="选择环境" @change="handleEnvChange">
                <el-option
                  v-for="env in environments"
                  :key="env.name"
                  :label="env.name"
                  :value="env.name"
                ></el-option>
              </el-select>
            </div>
            
            <div class="user-info">
              <span class="welcome-text">欢迎使用</span>
              <el-dropdown @command="handleCommand">
                <span class="el-dropdown-link">
                  用户操作
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="logout">退出登录</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </div>
        </el-header>
        
        <!-- 内容主体 -->
        <el-main>
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore, useEnvironmentStore } from '../store'
import { ElMessage } from 'element-plus'

export default {
  name: 'DashboardView',
  setup() {
    const route = useRoute()
    const router = useRouter()
    const authStore = useAuthStore()
    const environmentStore = useEnvironmentStore()
    
    // 当前激活菜单
    const activeMenu = computed(() => route.path)
    
    // 环境列表和当前环境
    const environments = computed(() => environmentStore.environments)
    const currentEnv = ref('')
    
    // 切换环境
    const handleEnvChange = (envName) => {
      const selectedEnv = environments.value.find(env => env.name === envName)
      if (selectedEnv) {
        environmentStore.setCurrentEnvironment(selectedEnv)
        ElMessage.success(`已切换到${envName}`)
      }
    }
    
    // 下拉菜单命令处理
    const handleCommand = (command) => {
      if (command === 'logout') {
        authStore.logout()
        router.push('/login')
        ElMessage.success('已退出登录')
      }
    }
    
    // 页面加载时获取环境列表
    onMounted(async () => {
      try {
        await environmentStore.loadEnvironments()
        // 默认选择第一个环境
        if (environments.value.length > 0) {
          currentEnv.value = environments.value[0].name
          environmentStore.setCurrentEnvironment(environments.value[0])
        }
      } catch (error) {
        console.error('加载环境列表失败:', error)
        ElMessage.error('加载环境列表失败，请重新登录')
      }
    })
    
    return {
      activeMenu,
      environments,
      currentEnv,
      handleEnvChange,
      handleCommand
    }
  }
}
</script>

<style scoped>
.dashboard-container {
  height: 100%;
}

.el-container {
  height: 100%;
}

.el-aside {
  background-color: #304156;
  color: #bfcbd9;
}

.logo {
  height: 60px;
  line-height: 60px;
  text-align: center;
  color: #fff;
  font-size: 18px;
  padding: 0 15px;
  white-space: nowrap;
  overflow: hidden;
}

.logo h1 {
  margin: 0;
  font-size: 18px;
}

.el-header {
  background-color: #fff;
  color: #333;
  line-height: 60px;
  border-bottom: 1px solid #e6e6e6;
}

.header-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
}

.environment-selector {
  width: 200px;
}

.user-info {
  display: flex;
  align-items: center;
}

.welcome-text {
  margin-right: 10px;
  font-size: 14px;
}

.el-dropdown-link {
  cursor: pointer;
  color: #409EFF;
}

.el-main {
  background-color: #f0f2f5;
  padding: 20px;
}
</style> 