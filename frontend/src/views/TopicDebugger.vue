<template>
  <div class="topic-debugger">
    <div class="content-wrapper">
      <div class="title-area">
        <h2>主题调试器</h2>
        <p>查看所有主题并进行消息发布或订阅</p>
      </div>

      <!-- 筛选和搜索 -->
      <div class="filter-area">
        <div class="search-box">
          <el-input
            v-model="searchQuery"
            placeholder="搜索主题"
            prefix-icon="el-icon-search"
            clearable
            @input="handleSearch"
          />
        </div>
        <div class="filter-box">
          <el-row :gutter="10">
            <el-col :span="4">
              <el-select
                v-model="filters.topic_type"
                placeholder="主题类型"
                clearable
                style="width: 100%"
                @change="handleFilterChange"
              >
                <el-option
                  v-for="type in availableFilters.topic_types"
                  :key="type"
                  :label="type"
                  :value="type"
                />
              </el-select>
            </el-col>
            <el-col :span="5">
              <el-select
                v-model="filters.tenant_id"
                placeholder="租户ID"
                clearable
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                @change="handleFilterChange"
              >
                <el-option
                  v-for="id in availableFilters.tenant_ids"
                  :key="id"
                  :label="id"
                  :value="id"
                />
              </el-select>
            </el-col>
            <el-col :span="5">
              <el-select
                v-model="filters.user_id"
                placeholder="用户ID"
                clearable
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                @change="handleFilterChange"
              >
                <el-option
                  v-for="id in availableFilters.user_ids"
                  :key="id"
                  :label="id"
                  :value="id"
                />
              </el-select>
            </el-col>
            <el-col :span="5">
              <el-select
                v-model="filters.agent_id"
                placeholder="代理ID"
                clearable
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                @change="handleFilterChange"
              >
                <el-option
                  v-for="id in availableFilters.agent_ids"
                  :key="id"
                  :label="id"
                  :value="id"
                />
              </el-select>
            </el-col>
            <el-col :span="5">
              <el-select
                v-model="filters.terminal_id"
                placeholder="终端ID"
                clearable
                filterable
                allow-create
                default-first-option
                style="width: 100%"
                @change="handleFilterChange"
              >
                <el-option
                  v-for="id in availableFilters.terminal_ids"
                  :key="id"
                  :label="id"
                  :value="id"
                />
              </el-select>
            </el-col>
          </el-row>
        </div>
      </div>

      <!-- 主题列表 -->
      <div class="table-container">
        <el-table
          v-loading="loading"
          :data="topics"
          border
          stripe
          style="width: 100%"
          @row-click="handleTopicSelect"
        >
          <el-table-column prop="topic_path" label="主题路径" min-width="300" show-overflow-tooltip />
          <el-table-column prop="topic_type" label="主题类型" width="120" show-overflow-tooltip />
          <el-table-column prop="tenant_id" label="租户ID" width="150" show-overflow-tooltip />
          <el-table-column prop="user_id" label="用户ID" width="150" show-overflow-tooltip />
          <el-table-column prop="agent_id" label="代理ID" width="150" show-overflow-tooltip />
          <el-table-column prop="terminal_id" label="终端ID" width="150" show-overflow-tooltip />
          <el-table-column fixed="right" label="操作" width="120">
            <template #default="scope">
              <el-button
                type="primary"
                size="small"
                @click.stop="handleViewTopic(scope.row)"
              >
                查看
              </el-button>
            </template>
          </el-table-column>
        </el-table>
        
        <!-- 分页控件 -->
        <div class="pagination-container">
          <el-pagination
            v-model:current-page="pagination.currentPage"
            v-model:page-size="pagination.pageSize"
            :page-sizes="[10, 20, 50, 100]"
            layout="total, sizes, prev, pager, next, jumper"
            :total="pagination.total"
            @size-change="handleSizeChange"
            @current-change="handleCurrentChange"
          />
        </div>
      </div>
    </div>

    <!-- 主题操作对话框 -->
    <el-dialog
      v-model="dialogVisible"
      title="主题调试"
      width="800px"
      :close-on-click-modal="false"
    >
      <div class="topic-dialog">
        <el-form :model="topicForm" label-width="100px">
          <el-form-item label="主题路径">
            <el-input v-model="topicForm.topic" disabled />
          </el-form-item>
        </el-form>

        <el-tabs v-model="activeTab">
          <!-- 订阅消息标签页 -->
          <el-tab-pane label="订阅消息" name="subscribe">
            <div class="subscribe-panel">
              <div class="subscribe-controls">
                <el-button 
                  type="primary" 
                  :disabled="isSubscribed" 
                  @click="handleSubscribe"
                >
                  订阅
                </el-button>
                <el-button 
                  type="danger" 
                  :disabled="!isSubscribed" 
                  @click="handleUnsubscribe"
                >
                  取消订阅
                </el-button>
                <el-button 
                  type="warning" 
                  @click="clearMessages"
                >
                  清空消息
                </el-button>
              </div>
              
              <div class="message-list">
                <div class="message-count">
                  <span>共接收到 {{ receivedMessages.length }} 条消息</span>
                </div>
                <el-timeline>
                  <el-timeline-item
                    v-for="(msg, index) in receivedMessages"
                    :key="index"
                    :timestamp="msg.timestamp"
                    placement="top"
                  >
                    <el-card>
                      <pre class="message-content">{{ msg.payload }}</pre>
                    </el-card>
                  </el-timeline-item>
                </el-timeline>
                <div v-if="receivedMessages.length === 0" class="no-messages">
                  <p>暂无消息</p>
                </div>
              </div>
            </div>
          </el-tab-pane>
          
          <!-- 发布消息标签页 -->
          <el-tab-pane label="发布消息" name="publish">
            <div class="publish-panel">
              <el-form :model="publishForm" label-width="100px">
                <el-form-item label="消息内容">
                  <el-input
                    v-model="publishForm.payload"
                    type="textarea"
                    :autosize="{ minRows: 6, maxRows: 12 }"
                    placeholder="输入JSON或文本消息内容"
                  />
                </el-form-item>
                <el-form-item label="QoS">
                  <el-select v-model="publishForm.qos">
                    <el-option :value="0" label="0 - 最多发送一次" />
                    <el-option :value="1" label="1 - 至少发送一次" />
                    <el-option :value="2" label="2 - 精确一次" />
                  </el-select>
                </el-form-item>
                <el-form-item label="保留消息">
                  <el-switch v-model="publishForm.retain" />
                </el-form-item>
              </el-form>

              <div class="format-tools">
                <el-button @click="formatJson">格式化JSON</el-button>
                <el-button @click="generateTaskPayload">生成任务模板</el-button>
                <el-button type="primary" @click="submitPublish">发布消息</el-button>
              </div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-dialog>
  </div>
</template>

<script>
import { ref, reactive, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage, ElNotification } from 'element-plus'
import api from '../api'
import mqttService from '../services/mqtt'

export default {
  name: 'TopicDebugger',
  
  setup() {
    const loading = ref(false)
    const topics = ref([])
    const searchQuery = ref('')
    const dialogVisible = ref(false)
    const selectedTopic = ref(null)
    const activeTab = ref('subscribe')
    const isSubscribed = ref(false)
    const receivedMessages = ref([])
    
    // 分页相关
    const pagination = reactive({
      currentPage: 1,
      pageSize: 20,
      total: 0
    })
    
    const availableFilters = reactive({
      tenant_ids: [],
      user_ids: [],
      agent_ids: [],
      terminal_ids: [],
      topic_types: []
    })
    
    const filters = reactive({
      tenant_id: '',
      user_id: '',
      agent_id: '',
      terminal_id: '',
      topic_type: ''
    })
    
    const topicForm = reactive({
      topic: ''
    })
    
    const publishForm = reactive({
      payload: '',
      qos: 0,
      retain: false
    })
    
    // 存储消息回调处理函数，便于后续取消订阅
    let messageCallback = null
    
    // 加载主题列表
    const fetchTopics = async () => {
      loading.value = true
      try {
        const params = {
          search: searchQuery.value || undefined,
          tenant_id: filters.tenant_id || undefined,
          user_id: filters.user_id || undefined,
          agent_id: filters.agent_id || undefined,
          terminal_id: filters.terminal_id || undefined,
          topic_type: filters.topic_type || undefined,
          page: pagination.currentPage,
          page_size: pagination.pageSize
        }
        
        const response = await api.getUniqueTopicPaths(params)
        
        if (response.success) {
          topics.value = response.data.topics
          pagination.total = response.data.total
          
          // 更新可用的筛选器选项
          const filterData = response.data.filters
          availableFilters.tenant_ids = filterData.tenant_ids
          availableFilters.user_ids = filterData.user_ids
          availableFilters.agent_ids = filterData.agent_ids
          availableFilters.terminal_ids = filterData.terminal_ids
          availableFilters.topic_types = filterData.topic_types
        } else {
          ElMessage.error('获取主题列表失败: ' + response.message)
        }
      } catch (error) {
        console.error('获取主题列表出错:', error)
        ElMessage.error('获取主题列表出错: ' + (error.message || '未知错误'))
      } finally {
        loading.value = false
      }
    }
    
    // 处理搜索
    const handleSearch = () => {
      pagination.currentPage = 1  // 重置到第一页
      fetchTopics()
    }
    
    // 处理筛选器变更
    const handleFilterChange = () => {
      // 确保手动输入的值被正确处理
      // 如果是新输入的值，将其添加到可用选项中
      if (filters.tenant_id && !availableFilters.tenant_ids.includes(filters.tenant_id)) {
        availableFilters.tenant_ids.push(filters.tenant_id);
      }
      
      if (filters.user_id && !availableFilters.user_ids.includes(filters.user_id)) {
        availableFilters.user_ids.push(filters.user_id);
      }
      
      if (filters.agent_id && !availableFilters.agent_ids.includes(filters.agent_id)) {
        availableFilters.agent_ids.push(filters.agent_id);
      }
      
      if (filters.terminal_id && !availableFilters.terminal_ids.includes(filters.terminal_id)) {
        availableFilters.terminal_ids.push(filters.terminal_id);
      }
      
      pagination.currentPage = 1;  // 重置到第一页
      fetchTopics();
    }
    
    // 处理页面大小变化
    const handleSizeChange = (size) => {
      pagination.pageSize = size;
      fetchTopics();
    }
    
    // 处理当前页变化
    const handleCurrentChange = (page) => {
      pagination.currentPage = page;
      fetchTopics();
    }
    
    // 选择主题
    const handleTopicSelect = (row) => {
      selectedTopic.value = row
    }
    
    // 查看主题 (打开对话框)
    const handleViewTopic = (row) => {
      selectedTopic.value = row
      topicForm.topic = row.topic_path
      publishForm.payload = ''
      publishForm.qos = 0
      publishForm.retain = false
      dialogVisible.value = true
    }
    
    // 处理接收到的消息
    const handleReceivedMessage = (message, topic) => {
      const now = new Date()
      let displayMessage = message
      
      // 如果接收到的消息是对象类型，格式化为JSON字符串
      if (typeof message === 'object') {
        displayMessage = JSON.stringify(message, null, 2)
      }
      
      receivedMessages.value.unshift({
        timestamp: now.toLocaleTimeString(),
        payload: displayMessage,
        topic: topic
      })
    }
    
    // 订阅主题
    const handleSubscribe = async () => {
      try {
        // 首先连接到 MQTT 服务器
        if (!mqttService.connected.value) {
          await mqttService.connect()
        }
        
        // 创建消息回调
        messageCallback = (message, topic) => {
          handleReceivedMessage(message, topic)
        }
        
        // 使用MQTT服务订阅主题
        await mqttService.subscribe(topicForm.topic, messageCallback, publishForm.qos)
        
        isSubscribed.value = true
        
        // 添加一条订阅成功的消息
        const now = new Date()
        receivedMessages.value.unshift({
          timestamp: now.toLocaleTimeString(),
          payload: JSON.stringify({ 
            message: "已成功订阅主题", 
            topic: topicForm.topic,
            time: now.toISOString()
          }, null, 2)
        })
        
        ElMessage.success(`已订阅主题: ${topicForm.topic}`)
      } catch (error) {
        console.error('订阅主题失败:', error)
        ElMessage.error(`订阅失败: ${error.message || '未知错误'}`)
      }
    }
    
    // 取消订阅
    const handleUnsubscribe = async () => {
      if (isSubscribed.value) {
        // 使用MQTT服务取消订阅
        mqttService.unsubscribe(topicForm.topic, messageCallback)
        
        isSubscribed.value = false
        ElMessage.success(`已取消订阅主题: ${topicForm.topic}`)
        
        // 可选择添加一条取消订阅的消息
        const now = new Date()
        receivedMessages.value.unshift({
          timestamp: now.toLocaleTimeString(),
          payload: JSON.stringify({ 
            message: "已取消订阅主题", 
            topic: topicForm.topic,
            time: now.toISOString()
          }, null, 2)
        })
      }
    }
    
    // 清空消息
    const clearMessages = () => {
      receivedMessages.value = []
    }
    
    // 格式化JSON
    const formatJson = () => {
      try {
        const jsonObj = JSON.parse(publishForm.payload.trim())
        publishForm.payload = JSON.stringify(jsonObj, null, 2)
      } catch (error) {
        ElMessage.warning('无法格式化，内容不是有效的JSON')
      }
    }
    
    // 生成任务模板
    const generateTaskPayload = () => {
      const template = {
        taskId: `task_${Date.now()}`,
        executeId: `exec_${Date.now()}`,
        status: "running",
        meta: {
          id: `meta_${Date.now()}`,
          running: true,
          paused: false,
          started: true,
          process: 0,
          total_num: 100,
          executed_num: 0
        },
        message: "任务已开始"
      }
      
      publishForm.payload = JSON.stringify(template, null, 2)
    }
    
    // 提交发布消息
    const submitPublish = async () => {
      try {
        // 首先连接到 MQTT 服务器
        if (!mqttService.connected.value) {
          await mqttService.connect()
        }
        
        let payload = publishForm.payload
        
        // 检查是否为JSON，尝试解析
        try {
          const jsonObj = JSON.parse(payload.trim())
          // 如果是JSON对象，使用对象发送
          payload = jsonObj 
        } catch (e) {
          // 如果不是JSON，保持原样作为字符串发送
        }
        
        // 设置发布选项
        const publishOptions = {
          qos: publishForm.qos,
          retain: publishForm.retain
        }
        
        // 发布消息
        await mqttService.publish(topicForm.topic, payload, publishOptions)
        
        ElNotification({
          title: '成功',
          message: `消息已成功发布到主题: ${topicForm.topic}`,
          type: 'success'
        })
        
        // 如果当前页面也在订阅该主题，那么会自动通过消息回调接收到，不需要额外处理
        
      } catch (error) {
        console.error('发布消息出错:', error)
        ElMessage.error(`发布失败: ${error.message || '未知错误'}`)
      }
    }
    
    // 监听对话框关闭事件
    watch(dialogVisible, (newVal) => {
      if (!newVal && isSubscribed.value) {
        // 对话框关闭时自动取消订阅
        handleUnsubscribe()
      }
    })
    
    onMounted(() => {
      // 页面加载时连接MQTT
      mqttService.connect().catch(error => {
        console.error('MQTT连接失败:', error)
        // 不需要在页面加载时显示错误，只记录日志
      })
      
      // 加载主题列表
      fetchTopics()
    })
    
    onUnmounted(() => {
      // 组件卸载时自动取消订阅
      if (isSubscribed.value) {
        handleUnsubscribe()
      }
      
      // 注意：不要在这里断开MQTT连接，因为可能其他组件还在使用
      // 如果确实需要断开连接，应该在应用级别的组件中管理
    })
    
    return {
      loading,
      topics,
      searchQuery,
      filters,
      availableFilters,
      pagination,
      dialogVisible,
      topicForm,
      publishForm,
      selectedTopic,
      activeTab,
      isSubscribed,
      receivedMessages,
      handleSearch,
      handleFilterChange,
      handleSizeChange,
      handleCurrentChange,
      handleTopicSelect,
      handleViewTopic,
      handleSubscribe,
      handleUnsubscribe,
      clearMessages,
      formatJson,
      generateTaskPayload,
      submitPublish
    }
  }
}
</script>

<style scoped>
.topic-debugger {
  padding: 20px;
}

.content-wrapper {
  background: #fff;
  border-radius: 4px;
  padding: 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.title-area {
  margin-bottom: 20px;
}

.title-area h2 {
  margin: 0 0 5px 0;
  color: #333;
}

.title-area p {
  margin: 0;
  color: #666;
}

.filter-area {
  display: flex;
  flex-direction: column;
  gap: 15px;
  margin-bottom: 20px;
}

.search-box {
  width: 100%;
  margin-bottom: 10px;
}

.filter-box {
  width: 100%;
}

.table-container {
  margin-bottom: 20px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}

.topic-dialog {
  padding: 0 20px;
}

.publish-panel {
  padding: 10px 0;
}

.format-tools {
  display: flex;
  gap: 10px;
  margin-top: 15px;
}

.subscribe-controls {
  display: flex;
  gap: 10px;
  margin-bottom: 15px;
}

.message-list {
  border: 1px solid #e6e6e6;
  border-radius: 4px;
  padding: 15px;
  height: 400px;
  overflow-y: auto;
}

.message-count {
  margin-bottom: 10px;
  color: #666;
  font-size: 14px;
}

.message-content {
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 200px;
  overflow-y: auto;
  margin: 0;
  padding: 10px;
  background-color: #f9f9f9;
  border-radius: 4px;
  font-family: monospace;
}

.no-messages {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100px;
  color: #999;
}
</style>