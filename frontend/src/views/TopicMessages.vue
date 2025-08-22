<template>
  <div class="topic-messages-container">
    <!-- 主题信息卡片 -->
    <el-card shadow="never" class="topic-info-card">
      <template #header>
        <div class="card-header">
          <div class="title-section">
            <h3>{{ topic ? topic.name : '加载中...' }}</h3>
            <el-tag size="small" v-if="topic">{{ topic.topic_path }}</el-tag>
          </div>
          <div class="actions-section">
            <el-button @click="goBackToTopics">返回主题列表</el-button>
          </div>
        </div>
      </template>
      
      <div class="topic-details" v-if="topic">
        <p v-if="topic.description">{{ topic.description }}</p>
        <div class="connection-status">
          <span>MQTT连接状态:</span>
          <el-tag :type="mqttConnected ? 'success' : 'danger'" size="small">
            {{ mqttConnected ? '已连接' : '未连接' }}
          </el-tag>
          <el-button 
            size="small" 
            :type="isSubscribed ? 'success' : 'primary'"
            :icon="isSubscribed ? 'el-icon-check' : 'el-icon-plus'"
            @click="toggleSubscription"
            :loading="subscribing"
          >
            {{ isSubscribed ? '已订阅' : '订阅主题' }}
          </el-button>
        </div>
      </div>
    </el-card>
    
    <!-- 消息发布卡片 -->
    <el-card shadow="never" class="publish-card">
      <template #header>
        <div class="card-header">
          <h3>发布消息</h3>
        </div>
      </template>
      
      <el-form ref="publishFormRef" :model="publishForm" label-width="80px">
        <el-form-item label="QoS">
          <el-radio-group v-model="publishForm.qos">
            <el-radio :label="0">QoS 0</el-radio>
            <el-radio :label="1">QoS 1</el-radio>
            <el-radio :label="2">QoS 2</el-radio>
          </el-radio-group>
        </el-form-item>
        
        <el-form-item label="保留">
          <el-switch v-model="publishForm.retain"></el-switch>
        </el-form-item>
        
        <el-form-item label="消息内容">
          <el-input
            v-model="publishForm.message"
            type="textarea"
            :rows="5"
            placeholder="输入要发布的消息内容，支持JSON格式"
          ></el-input>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="publishMessage" :loading="publishing" :disabled="!mqttConnected">
            发布消息
          </el-button>
          <el-button @click="formatJson" :disabled="!publishForm.message">格式化JSON</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 消息列表卡片 -->
    <el-card shadow="never" class="messages-card">
      <template #header>
        <div class="card-header">
          <h3>消息列表</h3>
          <div class="message-actions">
            <el-button size="small" @click="clearMessages" :disabled="messages.length === 0">
              清空
            </el-button>
            <el-button size="small" type="primary" plain @click="fetchHistoricalMessages" :loading="loadingHistory">
              加载历史
            </el-button>
          </div>
        </div>
      </template>
      
      <div class="messages-container" v-loading="isLoading">
        <template v-if="messages.length > 0">
          <div 
            v-for="(msg, index) in messages" 
            :key="index" 
            class="message-item"
            :class="{ 'message-historical': msg.historical }"
          >
            <div class="message-header">
              <span class="message-time">{{ formatTime(msg.timestamp) }}</span>
              <el-tag size="mini" v-if="msg.actualTopic && topic && topic.value && msg.actualTopic !== topic.value.topic_path" 
                      type="info" effect="plain">{{ msg.actualTopic }}</el-tag>
              <el-tag size="mini" v-if="msg.historical" type="info">历史</el-tag>
              <el-tag size="mini" v-if="msg.qos !== undefined">QoS {{ msg.qos }}</el-tag>
              <el-tag size="mini" v-if="msg.retain" type="warning">保留</el-tag>
            </div>
            <div class="message-content">
              <pre>{{ formatMessageContent(msg.content) }}</pre>
            </div>
          </div>
        </template>
        <el-empty v-else description="暂无消息" />
      </div>
    </el-card>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useTopicStore } from '../store'
import mqttService from '../services/mqtt'

export default {
  name: 'TopicMessagesView',
  setup() {
    const route = useRoute()
    const router = useRouter()
    const topicStore = useTopicStore()
    
    const topicId = route.params.id
    const topic = ref(null)
    const isLoading = ref(false)
    const loadingHistory = ref(false)
    const publishing = ref(false)
    const subscribing = ref(false)
    
    // MQTT状态
    const mqttConnected = computed(() => mqttService.connected.value)
    const isSubscribed = ref(false)
    
    // 消息发布表单
    const publishFormRef = ref(null)
    const publishForm = ref({
      qos: 0,
      retain: false,
      message: ''
    })
    
    // 消息列表
    const messages = ref([])
    
    // 获取主题信息
    const fetchTopic = async () => {
      if (!topicId) {
        ElMessage.error('主题ID不能为空')
        return
      }
      
      try {
        isLoading.value = true
        const result = await topicStore.getTopic(topicId)
        topic.value = result
      } catch (error) {
        console.error('获取主题信息失败:', error)
        ElMessage.error('获取主题信息失败')
      } finally {
        isLoading.value = false
      }
    }
    
    // 获取历史消息
    const fetchHistoricalMessages = async () => {
      if (!topic.value) return
      
      try {
        loadingHistory.value = true
        
        // 注意：前端直接通过MQTT获取消息，没有历史记录API
        // 如果需要历史记录，可以考虑在本地存储中保存一部分消息
        ElMessage.info('消息历史功能在直连模式下不可用')
        
      } catch (error) {
        console.error('获取历史消息失败:', error)
        ElMessage.error('获取历史消息失败')
      } finally {
        loadingHistory.value = false
      }
    }
    
    // 连接MQTT
    const connectMQTT = async () => {
      try {
        await mqttService.connect()
      } catch (error) {
        console.error('MQTT连接失败:', error)
        ElMessage.error('MQTT连接失败，请稍后再试')
      }
    }
    
    // 切换订阅状态
    const toggleSubscription = async () => {
      if (!topic.value) {
        ElMessage.warning('主题信息尚未加载完成，请稍后再试')
        return
      }
      
      try {
        subscribing.value = true
        
        if (!isSubscribed.value) {
          // 订阅主题
          await mqttService.subscribe(topic.value.topic_path, handleIncomingMessage)
          isSubscribed.value = true
          ElMessage.success(`已订阅主题: ${topic.value.topic_path}`)
        } else {
          // 取消订阅
          mqttService.unsubscribe(topic.value.topic_path, handleIncomingMessage)
          isSubscribed.value = false
          ElMessage.info(`已取消订阅主题: ${topic.value.topic_path}`)
        }
      } catch (error) {
        console.error('订阅操作失败:', error)
        ElMessage.error('订阅操作失败')
      } finally {
        subscribing.value = false
      }
    }
    
    // 处理接收到的消息
    const handleIncomingMessage = (message, topicPath) => {
      console.log('收到消息:', topicPath, message)
      
      // 添加消息到列表，不需要访问topic.value
      messages.value.unshift({
        content: message,
        actualTopic: topicPath,
        timestamp: new Date(),
        qos: publishForm.value.qos,
        retain: publishForm.value.retain,
        historical: false
      })
    }
    
    // 发布消息
    const publishMessage = async () => {
      if (!topic.value) {
        ElMessage.warning('主题信息尚未加载完成，请稍后再试')
        return
      }
      
      try {
        publishing.value = true
        
        let messageContent = publishForm.value.message
        // 尝试解析JSON
        try {
          if (messageContent.trim()[0] === '{' || messageContent.trim()[0] === '[') {
            messageContent = JSON.parse(messageContent)
          }
        } catch (e) {
          // 不是有效的JSON，保持字符串格式
        }
        
        // 发布消息 - 直接使用MQTT服务
        await mqttService.publish(
          topic.value.topic_path, 
          messageContent, 
          { 
            qos: publishForm.value.qos, 
            retain: publishForm.value.retain 
          }
        )
        
        ElMessage.success('消息已发布')
        
        // 添加到消息列表
        messages.value.unshift({
          content: messageContent,
          actualTopic: topic.value.topic_path,
          timestamp: new Date(),
          qos: publishForm.value.qos,
          retain: publishForm.value.retain,
          historical: false
        })
      } catch (error) {
        console.error('发布消息失败:', error)
        ElMessage.error('发布消息失败')
      } finally {
        publishing.value = false
      }
    }
    
    // 格式化JSON
    const formatJson = () => {
      try {
        const jsonObj = JSON.parse(publishForm.value.message)
        publishForm.value.message = JSON.stringify(jsonObj, null, 2)
      } catch (e) {
        ElMessage.warning('当前消息不是有效的JSON格式')
      }
    }
    
    // 清空消息列表
    const clearMessages = () => {
      messages.value = []
      ElMessage.info('消息列表已清空')
    }
    
    // 格式化消息内容
    const formatMessageContent = (content) => {
      if (typeof content === 'string') {
        // 尝试解析为JSON以美化显示
        try {
          const jsonObj = JSON.parse(content)
          return JSON.stringify(jsonObj, null, 2)
        } catch (e) {
          return content
        }
      } else if (typeof content === 'object') {
        return JSON.stringify(content, null, 2)
      }
      return String(content)
    }
    
    // 格式化时间
    const formatTime = (timestamp) => {
      const date = new Date(timestamp)
      return date.toLocaleTimeString() + '.' + date.getMilliseconds().toString().padStart(3, '0')
    }
    
    // 返回主题列表
    const goBackToTopics = () => {
      router.push({ name: 'Topics' })
    }
    
    // 组件挂载时
    onMounted(async () => {
      try {
        // 先连接MQTT，确保连接可用
        await connectMQTT()
        // 再获取主题信息
        await fetchTopic()
      } catch (error) {
        console.error('初始化失败:', error)
      }
    })
    
    // 组件销毁前
    onBeforeUnmount(() => {
      // 取消订阅并断开MQTT连接
      try {
        if (isSubscribed.value && topic.value) {
          mqttService.unsubscribe(topic.value.topic_path, handleIncomingMessage)
          isSubscribed.value = false
        }
      } catch (error) {
        console.error('取消订阅失败:', error)
      }
    })
    
    return {
      topic,
      isLoading,
      loadingHistory,
      publishing,
      subscribing,
      mqttConnected,
      isSubscribed,
      publishForm,
      publishFormRef,
      messages,
      fetchTopic,
      fetchHistoricalMessages,
      publishMessage,
      toggleSubscription,
      formatJson,
      clearMessages,
      formatMessageContent,
      formatTime,
      goBackToTopics
    }
  }
}
</script>

<style scoped>
.topic-messages-container {
  padding: 20px 0;
}

.topic-info-card,
.publish-card,
.messages-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 500;
}

.title-section {
  display: flex;
  align-items: center;
  gap: 10px;
}

.connection-status {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
}

.messages-container {
  max-height: 400px;
  overflow-y: auto;
}

.message-item {
  padding: 10px;
  margin-bottom: 10px;
  border-radius: 4px;
  background-color: #f9f9f9;
  border-left: 3px solid #409EFF;
}

.message-historical {
  border-left-color: #909399;
  background-color: #f4f4f5;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 5px;
}

.message-time {
  font-size: 12px;
  color: #909399;
}

.message-content {
  font-family: monospace;
  overflow-x: auto;
}

.message-content pre {
  margin: 0;
  white-space: pre-wrap;
}
</style> 