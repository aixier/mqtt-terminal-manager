<template>
  <div class="messages-container">
    <el-tabs v-model="activeTab" type="card">
      <el-tab-pane label="消息浏览" name="browse">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <h3>队列消息浏览</h3>
              <div class="header-actions">
                <el-select
                  v-model="selectedQueue"
                  filterable
                  placeholder="选择队列"
                  style="width: 220px; margin-right: 10px"
                  @change="handleQueueChange"
                >
                  <el-option
                    v-for="queue in queues"
                    :key="queue.name"
                    :label="queue.name"
                    :value="queue.name"
                  >
                    <span>{{ queue.name }}</span>
                    <span class="queue-info">(消息数: {{ queue.messages }})</span>
                  </el-option>
                </el-select>
                <el-input-number
                  v-model="messageCount"
                  :min="1"
                  :max="50"
                  size="small"
                  style="margin-right: 10px"
                  controls-position="right"
                />
                <el-switch
                  v-model="requeue"
                  active-text="重新入队"
                  inactive-text="移除消息"
                  style="margin-right: 10px"
                />
                <el-button type="primary" @click="fetchMessages" :loading="loading">获取消息</el-button>
              </div>
            </div>
          </template>
          
          <!-- 数据表格 -->
          <el-table
            v-loading="loading"
            :data="messages"
            border
            style="width: 100%"
          >
            <el-table-column label="消息体" min-width="300">
              <template #default="scope">
                <div v-if="isJson(scope.row.payload)" class="message-content">
                  <pre>{{ formatJson(scope.row.payload) }}</pre>
                </div>
                <div v-else class="message-content">
                  {{ scope.row.payload }}
                </div>
              </template>
            </el-table-column>
            <el-table-column prop="routing_key" label="路由键" width="150" />
            <el-table-column prop="exchange" label="交换机" width="150" />
            <el-table-column label="属性" width="100">
              <template #default="scope">
                <el-popover
                  placement="top"
                  width="300"
                  trigger="hover"
                  :content="formatJson(scope.row.properties)"
                >
                  <template #reference>
                    <el-tag type="info">查看属性</el-tag>
                  </template>
                </el-popover>
              </template>
            </el-table-column>
            <el-table-column label="重新入队" width="100">
              <template #default="scope">
                <el-tag :type="scope.row.redelivered ? 'warning' : 'success'">
                  {{ scope.row.redelivered ? '是' : '否' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
          
          <!-- 空数据展示 -->
          <template v-if="messages.length === 0 && !loading">
            <el-empty description="暂无消息数据" />
          </template>
        </el-card>
      </el-tab-pane>
      
      <el-tab-pane label="消息发送" name="publish">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <h3>发送消息</h3>
            </div>
          </template>
          
          <el-form
            :model="publishForm"
            :rules="publishRules"
            ref="publishFormRef"
            label-width="100px"
          >
            <el-form-item label="交换机" prop="exchange">
              <el-select
                v-model="publishForm.exchange"
                filterable
                placeholder="选择交换机"
                style="width: 100%"
              >
                <el-option
                  v-for="exchange in exchanges"
                  :key="exchange.name"
                  :label="exchange.name"
                  :value="exchange.name"
                />
              </el-select>
            </el-form-item>
            
            <el-form-item label="路由键" prop="routing_key">
              <el-input
                v-model="publishForm.routing_key"
                placeholder="请输入路由键"
                :prefix="isMqttFormat ? '将转换为AMQP格式:' : ''"
              />
              <div class="format-actions" style="margin-top: 5px;">
                <el-switch
                  v-model="isMqttFormat"
                  active-text="MQTT格式(/msg/topic/+)"
                  inactive-text="AMQP格式(msg.topic.*)"
                  style="margin-right: 10px;"
                />
                <el-button 
                  v-if="isMqttFormat" 
                  size="small" 
                  @click="previewConversion" 
                  type="primary"
                  plain
                >
                  预览转换结果
                </el-button>
              </div>
              <div v-if="isMqttFormat" class="format-tip" style="margin-top: 5px; color: #909399; font-size: 12px;">
                <p>MQTT格式将自动转换为AMQP路由键格式：</p>
                <ul style="margin: 5px 0; padding-left: 20px;">
                  <li>去除开头斜杠，例如: /msg → msg</li>
                  <li>将斜杠替换为点，例如: msg/topic → msg.topic</li>
                  <li>将+通配符替换为*，例如: topic/+ → topic.*</li>
                </ul>
              </div>
            </el-form-item>
            
            <el-form-item label="消息体" prop="message.payload">
              <el-input
                v-model="publishForm.message.payload"
                type="textarea"
                :rows="8"
                placeholder="请输入消息内容，支持JSON格式"
              />
              
              <div class="format-actions">
                <el-button
                  size="small"
                  @click="formatMessagePayload"
                  :disabled="!isJson(publishForm.message.payload)"
                >
                  格式化JSON
                </el-button>
                <el-switch
                  v-model="isJsonPayload"
                  active-text="JSON格式"
                  inactive-text="文本格式"
                />
              </div>
            </el-form-item>
            
            <el-form-item label="消息属性">
              <el-collapse>
                <el-collapse-item title="设置消息属性" name="properties">
                  <el-form-item label="内容类型">
                    <el-input v-model="publishForm.message.properties.content_type" placeholder="例如: application/json" />
                  </el-form-item>
                  <el-form-item label="内容编码">
                    <el-input v-model="publishForm.message.properties.content_encoding" placeholder="例如: utf-8" />
                  </el-form-item>
                  <el-form-item label="优先级">
                    <el-input-number v-model="publishForm.message.properties.priority" :min="0" :max="9" />
                  </el-form-item>
                  <el-form-item label="消息ID">
                    <el-input v-model="publishForm.message.properties.message_id" placeholder="自定义消息ID" />
                  </el-form-item>
                  <el-form-item label="相关ID">
                    <el-input v-model="publishForm.message.properties.correlation_id" placeholder="关联消息ID" />
                  </el-form-item>
                </el-collapse-item>
              </el-collapse>
            </el-form-item>
            
            <el-form-item>
              <el-button type="primary" @click="publishMessage" :loading="publishing">发送消息</el-button>
              <el-button @click="resetPublishForm">重置</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-tab-pane>
      
      <el-tab-pane label="MQTT接收设置" name="mqtt-setup">
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <h3>MQTT消息接收设置</h3>
            </div>
          </template>
          
          <el-alert
            type="info"
            show-icon
            :closable="false"
            style="margin-bottom: 20px;"
          >
            <p>通过AMQP接收MQTT消息需要两个步骤:</p>
            <ol>
              <li>创建一个队列用于接收消息</li>
              <li>将队列与amq.topic交换机绑定，使用正确格式的路由键</li>
            </ol>
          </el-alert>
          
          <el-form
            :model="mqttSetupForm"
            :rules="mqttSetupRules"
            ref="mqttSetupFormRef"
            label-width="140px"
          >
            <el-form-item label="步骤1: 创建队列" prop="queueName">
              <el-input v-model="mqttSetupForm.queueName" placeholder="输入队列名称，如 mqtt-receiver" style="width: 300px" />
              <el-button 
                type="primary" 
                @click="createQueue" 
                :loading="creatingQueue"
                style="margin-left: 10px"
              >
                创建队列
              </el-button>
            </el-form-item>
            
            <el-divider />
            
            <el-form-item label="步骤2: MQTT主题" prop="mqttTopic">
              <el-input v-model="mqttSetupForm.mqttTopic" placeholder="输入MQTT主题，如 /msg/task/id/+/app/device" style="width: 100%" />
              <div class="format-tip" style="margin-top: 5px; color: #909399; font-size: 12px;">
                例如: <code>/msg/task/0195a80d-cb29-7ab9-925b-45f328148a79/+/douyin-publish-chrome-extension/9d91e596-1845-48dd-b1cb-ae91bcf05662</code>
              </div>
            </el-form-item>
            
            <el-form-item label="转换后的路由键">
              <el-input v-model="convertedRoutingKey" disabled style="width: 100%" />
              <div class="format-tip" style="margin-top: 5px; color: #909399; font-size: 12px;">
                MQTT主题将自动转换为AMQP路由键格式
              </div>
            </el-form-item>
            
            <el-form-item>
              <el-button 
                type="primary" 
                @click="createBinding" 
                :loading="creatingBinding"
                :disabled="!mqttSetupForm.queueName || !mqttSetupForm.mqttTopic"
              >
                创建绑定关系
              </el-button>
              <el-button 
                type="success" 
                @click="testQueueMessages" 
                :disabled="!mqttSetupForm.queueName"
              >
                查看接收到的消息
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script>
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

export default {
  name: 'MessagesView',
  setup() {
    const route = useRoute()
    const activeTab = ref('browse')
    const queues = ref([])
    const exchanges = ref([])
    const messages = ref([])
    const loading = ref(false)
    const publishing = ref(false)
    
    // 消息浏览相关
    const selectedQueue = ref('')
    const messageCount = ref(5)
    const requeue = ref(true)
    
    // 消息发送相关
    const publishFormRef = ref(null)
    const isJsonPayload = ref(true)
    const isMqttFormat = ref(true) // 默认使用MQTT格式
    
    const publishForm = ref({
      exchange: '',
      routing_key: '',
      message: {
        payload: '',
        properties: {
          content_type: 'application/json',
          content_encoding: 'utf-8',
          priority: 0,
          message_id: '',
          correlation_id: ''
        }
      }
    })
    
    // MQTT接收设置相关
    const mqttSetupFormRef = ref(null)
    const creatingQueue = ref(false)
    const creatingBinding = ref(false)
    const mqttSetupForm = ref({
      queueName: '',
      mqttTopic: ''
    })
    
    const mqttSetupRules = {
      queueName: [
        { required: true, message: '请输入队列名称', trigger: 'blur' },
        { min: 3, max: 50, message: '队列名称长度在3到50个字符之间', trigger: 'blur' }
      ],
      mqttTopic: [
        { required: true, message: '请输入MQTT主题', trigger: 'blur' }
      ]
    }
    
    // 计算转换后的路由键
    const convertedRoutingKey = computed(() => {
      const mqttTopic = mqttSetupForm.value.mqttTopic
      if (!mqttTopic) return ''
      
      // 使用之前实现的转换函数
      return convertMqttToAmqp(mqttTopic)
    })
    
    // 创建队列
    const createQueue = async () => {
      if (!mqttSetupForm.value.queueName) {
        ElMessage.warning('请输入队列名称')
        return
      }
      
      try {
        creatingQueue.value = true
        const response = await api.createQueue({
          name: mqttSetupForm.value.queueName,
          vhost: '/',
          durable: true,
          auto_delete: false,
          arguments: {}
        })
        
        if (response.success) {
          ElMessage.success(`队列 ${mqttSetupForm.value.queueName} 创建成功`)
          // 刷新队列列表
          fetchQueues()
        } else {
          ElMessage.error(response.message || '创建队列失败')
        }
      } catch (error) {
        console.error('创建队列异常:', error)
        ElMessage.error(error.message || '创建队列失败，请稍后再试')
      } finally {
        creatingQueue.value = false
      }
    }
    
    // 创建绑定
    const createBinding = async () => {
      if (!mqttSetupForm.value.queueName || !mqttSetupForm.value.mqttTopic) {
        ElMessage.warning('请先创建队列并输入MQTT主题')
        return
      }
      
      try {
        creatingBinding.value = true
        const response = await api.createBinding({
          source: 'amq.topic',
          destination: mqttSetupForm.value.queueName,
          destination_type: 'queue',  // 明确指定是队列，不是交换机
          routing_key: convertedRoutingKey.value,
          vhost: '/',
          arguments: {}
        })
        
        if (response.success) {
          ElMessage.success(`绑定关系创建成功，现在可以接收 ${mqttSetupForm.value.mqttTopic} 主题的消息了`)
          // 自动切换到消息浏览页并选择该队列
          selectedQueue.value = mqttSetupForm.value.queueName
          activeTab.value = 'browse'
          // 延迟执行获取消息
          setTimeout(() => {
            fetchMessages()
          }, 500)
        } else {
          ElMessage.error(response.message || '创建绑定关系失败')
        }
      } catch (error) {
        console.error('创建绑定关系异常:', error)
        ElMessage.error(error.message || '创建绑定关系失败，请稍后再试')
      } finally {
        creatingBinding.value = false
      }
    }
    
    // 测试查看队列消息
    const testQueueMessages = () => {
      if (!mqttSetupForm.value.queueName) {
        ElMessage.warning('请先创建队列')
        return
      }
      
      // 切换到消息浏览页并选择该队列
      selectedQueue.value = mqttSetupForm.value.queueName
      activeTab.value = 'browse'
      // 延迟执行获取消息
      setTimeout(() => {
        fetchMessages()
      }, 100)
    }
    
    const publishRules = {
      exchange: [
        { required: true, message: '请选择交换机', trigger: 'change' }
      ],
      'message.payload': [
        { required: true, message: '请输入消息内容', trigger: 'blur' }
      ]
    }
    
    // 获取队列列表
    const fetchQueues = async () => {
      try {
        const response = await api.getQueues()
        if (response.success) {
          queues.value = response.data
          
          // 如果URL中有队列参数，则自动选择
          const queueFromRoute = route.query.queue
          if (queueFromRoute && !selectedQueue.value) {
            selectedQueue.value = queueFromRoute
            fetchMessages()
          }
        } else {
          ElMessage.warning(response.message || '获取队列列表失败')
        }
      } catch (error) {
        console.error('获取队列列表异常:', error)
        ElMessage.error('获取队列列表失败，请检查网络连接')
      }
    }
    
    // 获取交换机列表
    const fetchExchanges = async () => {
      try {
        const response = await api.getExchanges()
        if (response.success) {
          exchanges.value = response.data
        } else {
          ElMessage.warning(response.message || '获取交换机列表失败')
        }
      } catch (error) {
        console.error('获取交换机列表异常:', error)
        ElMessage.error('获取交换机列表失败，请检查网络连接')
      }
    }
    
    // 获取队列消息
    const fetchMessages = async () => {
      if (!selectedQueue.value) {
        ElMessage.warning('请先选择一个队列')
        return
      }
      
      // 检测是否为MQTT订阅队列
      const isMqttQueue = selectedQueue.value.startsWith('mqtt-subscription-')
      if (isMqttQueue) {
        // 显示提示信息，但仍然尝试获取(后端会返回提示消息)
        ElMessage.info('MQTT订阅队列是独占的，无法通过HTTP API直接获取其中的消息。请使用MQTT客户端订阅相关主题来查看消息流。')
      }
      
      try {
        loading.value = true
        const response = await api.getMessages(selectedQueue.value, messageCount.value, requeue.value)
        if (response.success) {
          messages.value = response.data
          if (messages.value.length === 0) {
            ElMessage.info('队列中没有可获取的消息')
          }
        } else {
          ElMessage.warning(response.message || '获取消息失败')
        }
      } catch (error) {
        console.error('获取消息异常:', error)
        ElMessage.error('获取消息失败，请检查网络连接')
      } finally {
        loading.value = false
      }
    }
    
    // 队列选择变更
    const handleQueueChange = () => {
      messages.value = [] // 清空消息列表
    }
    
    // 发送消息
    const publishMessage = async () => {
      if (!publishFormRef.value) return
      
      await publishFormRef.value.validate(async (valid) => {
        if (!valid) return
        
        // 处理JSON数据
        if (isJsonPayload.value && isJson(publishForm.value.message.payload)) {
          publishForm.value.message.properties.content_type = 'application/json'
        } else if (isJsonPayload.value) {
          ElMessage.warning('消息体不是有效的JSON格式')
          return
        }
        
        try {
          publishing.value = true
          
          // 如果是MQTT格式，需要转换为AMQP格式
          let routingKey = publishForm.value.routing_key
          if (isMqttFormat.value) {
            routingKey = convertMqttToAmqp(routingKey)
            console.log(`发送消息 - MQTT格式已转换为AMQP路由键: ${routingKey}`)
          }
          
          const response = await api.publishMessage({
            exchange: publishForm.value.exchange,
            routing_key: routingKey,
            message: {
              payload: publishForm.value.message.payload,
              properties: publishForm.value.message.properties
            }
          })
          
          if (response.success) {
            ElMessage.success('消息发送成功')
          } else {
            ElMessage.error(response.message || '消息发送失败')
          }
        } catch (error) {
          console.error('发送消息异常:', error)
          ElMessage.error(error.message || '发送消息失败，请稍后再试')
        } finally {
          publishing.value = false
        }
      })
    }
    
    // 重置发送表单
    const resetPublishForm = () => {
      publishForm.value = {
        exchange: '',
        routing_key: '',
        message: {
          payload: '',
          properties: {
            content_type: 'application/json',
            content_encoding: 'utf-8',
            priority: 0,
            message_id: '',
            correlation_id: ''
          }
        }
      }
      
      if (publishFormRef.value) {
        publishFormRef.value.resetFields()
      }
    }
    
    // 格式化JSON消息体
    const formatMessagePayload = () => {
      try {
        const payload = publishForm.value.message.payload
        if (isJson(payload)) {
          publishForm.value.message.payload = JSON.stringify(JSON.parse(payload), null, 2)
        }
      } catch (e) {
        ElMessage.error('无法格式化JSON，请检查语法')
      }
    }
    
    // 检查是否为JSON
    const isJson = (str) => {
      if (!str) return false
      try {
        JSON.parse(str)
        return true
      } catch (e) {
        return false
      }
    }
    
    // 格式化JSON
    const formatJson = (json) => {
      if (typeof json === 'string' && isJson(json)) {
        return JSON.stringify(JSON.parse(json), null, 2)
      } else if (typeof json === 'object') {
        return JSON.stringify(json, null, 2)
      }
      return json
    }
    
    // 预览MQTT转换为AMQP的结果
    const previewConversion = () => {
      const mqttTopic = publishForm.value.routing_key
      const amqpRoutingKey = convertMqttToAmqp(mqttTopic)
      
      ElMessage.info({
        message: `MQTT格式: ${mqttTopic}\nAMQP格式: ${amqpRoutingKey}`,
        duration: 5000
      })
    }
    
    // 监听路由参数变化
    watch(() => route.query, (query) => {
      if (query.queue) {
        selectedQueue.value = query.queue
        activeTab.value = 'browse'
      }
    }, { immediate: true })
    
    // 页面加载时获取数据
    onMounted(() => {
      Promise.all([
        fetchQueues(),
        fetchExchanges()
      ])
    })
    
    // MQTT主题转换为AMQP路由键
    const convertMqttToAmqp = (mqttTopic) => {
      if (!mqttTopic) return ''
        
      // 0. 去除所有空格
      let result = mqttTopic.trim().replace(/\s+/g, '')
        
      // 1. 去除开头的斜杠
      result = result.startsWith('/') ? result.substring(1) : result
        
      // 2. 将所有斜杠替换为点
      result = result.replace(/\//g, '.')
        
      // 3. 将MQTT的+通配符替换为AMQP的*通配符
      result = result.replace(/\+/g, '*')
        
      // 4. 确保开头有一个点
      result = result.startsWith('.') ? result : '.' + result
        
      return result
    }
    
    return {
      activeTab,
      queues,
      exchanges,
      messages,
      loading,
      publishing,
      selectedQueue,
      messageCount,
      requeue,
      publishFormRef,
      publishForm,
      publishRules,
      isJsonPayload,
      isMqttFormat,
      fetchMessages,
      handleQueueChange,
      publishMessage,
      resetPublishForm,
      formatMessagePayload,
      isJson,
      formatJson,
      previewConversion,
      mqttSetupFormRef,
      mqttSetupForm,
      mqttSetupRules,
      convertedRoutingKey,
      createQueue,
      createBinding,
      testQueueMessages
    }
  }
}
</script>

<style scoped>
.messages-container {
  padding: 20px 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
}

.card-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 500;
}

.header-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
}

.queue-info {
  color: #909399;
  margin-left: 5px;
  font-size: 12px;
}

.message-content {
  max-height: 200px;
  overflow-y: auto;
  word-break: break-word;
  background-color: #f8f8f8;
  padding: 8px;
  border-radius: 4px;
  font-family: monospace;
}

.format-actions {
  margin-top: 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

pre {
  margin: 0;
  white-space: pre-wrap;
}
</style> 