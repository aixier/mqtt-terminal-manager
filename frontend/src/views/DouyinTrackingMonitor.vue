<template>
  <div class="mqtt-dashboard-container">
    <!-- 任务状态仪表板 -->
    <div class="task-dashboard">
      <div class="dashboard-header">
        <!-- 移除标题 -->
        <!-- <h2>抖音运营号数据监测任务看板</h2> -->
        <div class="header-actions">
          <button class="hidden-debug-btn" @click="toggleDetailView">
            <span class="debug-icon"></span>
          </button>
          <!-- 移除按钮组 -->
          <!-- <el-button-group>
            <el-button 
              type="primary" 
              :disabled="!mqttConnected || subscribing" 
              @click="handleSubscribe">
              {{ isSubscribed ? '取消订阅' : '订阅主题' }}
            </el-button>
            <el-button 
              type="success" 
              :disabled="applying" 
              @click="fetchTrackingData">
              <i class="el-icon-refresh" v-if="isLoadingData"></i>
              {{ isLoadingData ? '获取中...' : '刷新数据' }}
            </el-button>
          </el-button-group> -->
        </div>
      </div>
      
      <!-- 任务状态 -->
      <div class="section">
        <task-status-block 
          :terminal-status="terminalStatus"
          :credentials="credentials"
          title="任务状态"
        />
      </div>
      
      <!-- 抖音数据监测结果 -->
      <div v-if="trackingData && trackingData.userData && trackingData.userData.length > 0" class="tracking-data-section">
        <div class="section-header main-header">
          <h3>抖音数据监测结果</h3>
        </div>
        
        <!-- 改进的布局：信息概览面板 -->
        <div class="dashboard-overview">
          <!-- 账号信息卡片 -->
          <div class="info-card">
            <div class="info-card-header">账号信息</div>
            <div class="info-card-content">
              <div class="info-grid">
                <div class="info-item">
                  <span class="info-label">昵称:</span>
                  <span class="info-value">{{ terminalName }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">抖音号:</span>
                  <span class="info-value">{{ douyinId }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">播放量:</span>
                  <span class="info-value">{{ playCount }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">获赞数:</span>
                  <span class="info-value">{{ likeCount }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">评论数:</span>
                  <span class="info-value">{{ commentCount }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">分享数:</span>
                  <span class="info-value">{{ shareCount }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">发布视频:</span>
                  <span class="info-value">{{ publishCount }}</span>
                </div>
              </div>
            </div>
          </div>
          
          <!-- 关键指标卡片 -->
          <div class="metrics-card">
            <div class="metrics-card-header">关键指标</div>
            <div class="metrics-card-content">
              <div class="metrics-list">
                <div class="metric-item">
                  <div class="metric-value primary-color">{{ totalOperationCount }}</div>
                  <div class="metric-label">总操作数</div>
                </div>
                <div class="metric-item">
                  <div class="metric-value secondary-color">{{ videoCount }}</div>
                  <div class="metric-label">视频数量</div>
                </div>
                <div class="metric-item">
                  <div class="metric-value accent-color">{{ totalPlayCount }}</div>
                  <div class="metric-label">总播放量</div>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 数据统计区域 - 改进的网格布局 -->
        <div class="data-stats-section">
          <!-- 左右两列布局 -->
          <div class="stats-row">
            <!-- 互动数据统计图表 -->
            <div v-if="statsData.interactionData.length > 0" class="stats-card interaction-card">
              <div class="stats-header">互动数据分布</div>
              <div class="chart-container">
                <canvas ref="interactionChart"></canvas>
              </div>
            </div>
            
            <!-- 视频完播率统计图表 -->
            <div v-if="statsData.videoStats && statsData.videoStats.length > 0" class="stats-card video-completion-card">
              <div class="stats-header">视频完播率统计</div>
              <div class="chart-container">
                <canvas id="video-completion-chart"></canvas>
              </div>
            </div>
          </div>
          
          <!-- 内容数据和其他数据 -->
          <div class="stats-row">
            <!-- 内容数据统计 -->
            <div v-if="statsData.contentData.length > 0" class="stats-card content-card">
              <div class="stats-header">内容数据统计</div>
              <div class="table-container">
                <el-table :data="statsData.contentData" stripe style="width: 100%">
                  <el-table-column prop="label" label="类型" width="120" />
                  <el-table-column label="数量" width="100">
                    <template #default="scope">
                      <span v-if="scope.row.isPercentage">{{ scope.row.value.toFixed(2) }}%</span>
                      <span v-else>{{ scope.row.value }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="占比">
                    <template #default="scope">
                      <el-progress 
                        :percentage="calculatePercentage(
                          scope.row.value, 
                          scope.row.isPercentage ? 100 : getMaxContentValue()
                        )" 
                        :color="getRandomColor(scope.row.label)" 
                        :show-text="false" 
                        :stroke-width="15" />
                    </template>
                  </el-table-column>
                </el-table>
              </div>
            </div>
            
            <!-- 其他数据表格 -->
            <div v-if="statsData.otherData.length > 0" class="stats-card other-data-card">
              <div class="stats-header">其他数据统计</div>
              <div class="table-container">
                <el-table :data="statsData.otherData" stripe style="width: 100%" max-height="300">
                  <el-table-column prop="label" label="项目" width="120" />
                  <el-table-column prop="value" label="数值" width="100" />
                  <el-table-column label="占比">
                    <template #default="scope">
                      <el-progress 
                        :percentage="calculatePercentage(scope.row.value, getMaxOtherValue())" 
                        :color="getRandomColor(scope.row.label)" 
                        :show-text="false" 
                        :stroke-width="15" />
                    </template>
                  </el-table-column>
                </el-table>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 操作数据详情按钮 -->
        <div v-if="hasRawData" class="raw-data-section">
          <div class="section-header">
            <h3>原始数据详情</h3>
            <el-button type="primary" size="small" @click="showRawDataDialog = true">
              查看详情
            </el-button>
          </div>
        </div>
      </div>
      
      <!-- 无数据提示 -->
      <div v-else-if="!isLoadingData" class="no-data-message">
        <div class="no-data-icon"></div>
        <p>暂无抖音数据，请点击下方按钮获取数据</p>
        <button @click="fetchTrackingData" :disabled="applying" class="primary-btn">
          {{ isLoadingData ? '获取中...' : '刷新数据' }}
        </button>
      </div>
      
      <!-- 详细监控组件 - 仅在调试模式显示 -->
      <div v-if="showDetailView">
        <mqtt-detail-monitor
          :mqtt-connected="mqttConnected"
          :subscribed-topics="subscribedTopics"
          :messages="mqttMessages"
          :api-logs="apiLogs"
          :task-params="taskParams"
          :api-config="apiConfig"
          :credentials="credentials"
          :current-url="getCurrentUrl()"
          :parsed-url-params="null"
          :is-loading="isLoading"
          :subscribing="subscribing"
          :applying="applying"
          @subscribe-topic="handleSubscribeTopic"
          @unsubscribe-topic="handleUnsubscribeTopic"
          @clear-messages="clearMessages"
          @clear-api-logs="clearLogs"
          @toggle-subscription="handleSubscribe"
          @apply-settings="handleApplySettings"
        />
      </div>
      
      <!-- 原始数据详情对话框 -->
      <el-dialog
        v-model="showRawDataDialog"
        title="抖音数据详情"
        width="80%"
        destroy-on-close
      >
        <div class="raw-data-container">
          <el-tabs>
            <el-tab-pane label="操作数据">
              <div class="data-table-container">
                <el-table
                  :data="formatRawDataForTable(rawData)"
                  style="width: 100%"
                  max-height="500"
                  border
                >
                  <el-table-column prop="key" label="数据名称" width="250" />
                  <el-table-column prop="value" label="数值" />
                </el-table>
              </div>
            </el-tab-pane>
            <el-tab-pane label="用户数据">
              <div class="data-table-container">
                <el-table
                  :data="trackingData.userData"
                  style="width: 100%"
                  border
                >
                  <el-table-column
                    v-for="(value, key) in getUserDataColumns()"
                    :key="key"
                    :prop="key"
                    :label="key"
                  />
                </el-table>
              </div>
            </el-tab-pane>
            <el-tab-pane label="视频数据">
              <div class="data-table-container">
                <el-table
                  :data="statsData.videoStats || []"
                  style="width: 100%"
                  max-height="500"
                  border
                >
                  <el-table-column prop="title" label="标题" min-width="150" :show-overflow-tooltip="true" />
                  <el-table-column prop="status" label="状态" width="80">
                    <template #default="scope">
                      <el-tag :type="scope.row.status === '通过' ? 'success' : 'info'">
                        {{ scope.row.status }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="plays" label="播放量" width="80" />
                  <el-table-column prop="likes" label="点赞量" width="80" />
                  <el-table-column prop="comments" label="评论量" width="80" />
                  <el-table-column prop="shares" label="分享量" width="80" />
                  <el-table-column prop="completionRate" label="完播率" width="80">
                    <template #default="scope">
                      {{ (scope.row.completionRate * 100).toFixed(2) }}%
                    </template>
                  </el-table-column>
                  <el-table-column prop="fiveSecCompletionRate" label="5秒完播率" width="100">
                    <template #default="scope">
                      {{ (scope.row.fiveSecCompletionRate * 100).toFixed(2) }}%
                    </template>
                  </el-table-column>
                  <el-table-column prop="profileVisits" label="主页访问" width="100" />
                  <el-table-column prop="publishTime" label="发布时间" width="150" />
                </el-table>
              </div>
            </el-tab-pane>
            <el-tab-pane label="终端任务">
              <div class="data-table-container">
                <el-table
                  :data="trackingData.terminalTasks"
                  style="width: 100%"
                  max-height="500"
                  border
                >
                  <el-table-column prop="terminal_id" label="终端ID" width="250" :show-overflow-tooltip="true" />
                  <el-table-column prop="status" label="状态" width="100">
                    <template #default="scope">
                      <el-tag :type="getStatusTagType(scope.row.status)">
                        {{ getStatusText(scope.row.status) }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="message" label="消息" width="150" />
                  <el-table-column prop="start_time" label="开始时间" width="180" />
                  <el-table-column prop="completed_time" label="完成时间" width="180" />
                </el-table>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </el-dialog>
    </div>
  </div>
</template>

<script>
import { ref, reactive, onMounted, watch, nextTick, computed } from 'vue'
import { ElMessage } from 'element-plus'
import Chart from 'chart.js/auto'
import mqttService from '../services/mqtt'
import MqttDetailMonitor from './MqttDetailMonitor.vue'
import TaskStatusBlock from '../components/TaskStatusBlock.vue'
import { extractParamsFromUrl } from '../services/mqtt-helpers'
import { 
  fetchDouyinTrackingData, 
  processTrackingData, 
  getOperationStats, 
  getChartData,
  formatTime, 
  formatDateTime,
  getUserDataDisplayItems,
  getOperationTypeText,
  getStatusText
} from '../services/douyin-tracking-helpers'

export default {
  name: 'DouyinTrackingMonitor',
  components: {
    MqttDetailMonitor,
    TaskStatusBlock
  },
  setup() {
    // MQTT连接状态
    const mqttConnected = ref(false)
    const isSubscribed = ref(false)
    const subscribedTopics = ref([])
    const credentials = ref(null)
    
    // UI状态
    const isLoading = ref(false)
    const isLoadingData = ref(false)
    const subscribing = ref(false)
    const applying = ref(false)
    const showDetailView = ref(false)
    
    // 为调试按钮准备的点击计数器和时间戳
    const debugClickCount = ref(0)
    const debugLastClickTime = ref(0)
    
    // 终端状态
    const terminalStatus = ref([])
    const currentStatus = ref('')
    const latestMessage = ref('')
    const lastUpdateTime = ref('')
    const taskCompleted = ref(false)
    const executeId = ref('')
    const taskId = ref('')
    
    // 数据相关
    const trackingData = ref({
      userData: [],
      contentData: [],
      operationData: [],
      terminalTasks: [],
      taskStatus: null
    })
    const statsData = ref({
      interactionData: [],
      contentData: [],
      otherData: [],
      videoStats: []
    })
    const taskParams = ref(null)
    const apiConfig = ref(null)
    
    // 消息和日志
    const mqttMessages = ref([])
    const apiLogs = ref([])
    
    // 图表
    const interactionChart = ref(null)
    let chart = null
    
    // 新增属性
    const userDisplayItems = ref([])
    const showRawDataDialog = ref(false)
    const rawData = ref({})
    const colorMap = {}
    
    // 计算属性
    const hasRawData = computed(() => {
      return statsData.value && statsData.value.rawData && Object.keys(statsData.value.rawData).length > 0
    })
    
    // 从URL获取参数
    const urlParams = new URLSearchParams(window.location.search)
    const terminalName = ref('')
    const douyinId = ref('')
    const playCount = ref(0)
    const likeCount = ref(0)
    const commentCount = ref(0)
    const shareCount = ref(0)
    const publishCount = ref(0)
    
    // 关键指标
    const totalOperationCount = ref(44)
    const videoCount = ref(2)
    const totalPlayCount = ref(4)
    
    // 新增属性
    const mqttTopicGroups = ref([])
    
    // 初始化方法
    onMounted(async () => {
      console.log('抖音数据监测任务看板已加载')
      
      // 解析URL参数
      const userId = urlParams.get('userId')
      const autoSubscribe = urlParams.get('autoSubscribeReplyTopics') !== 'false'
      const mqttUsername = urlParams.get('mqttUsername')
      const mqttPassword = urlParams.get('mqttPassword')
      const taskIdParam = urlParams.get('taskId') // 直接从URL获取taskId参数
      
      // 如果URL中有taskId参数，则直接设置
      if (taskIdParam) {
        taskId.value = taskIdParam
        console.log('[DouyinTrackingMonitor] 从URL获取到taskId:', taskId.value)
      }
      
      // 设置任务参数和API配置
      const { taskParams: params, apiConfig: config } = extractParamsFromUrl(taskParams.value, apiConfig.value)
      
      if (params) {
        taskParams.value = params
        if (params.taskId) {
          taskId.value = params.taskId
        }
        console.log('[DouyinTrackingMonitor] 任务参数:', taskParams.value)
      }
      
      if (config) {
        apiConfig.value = config
        console.log('[DouyinTrackingMonitor] API配置:', apiConfig.value)
      }
      
      // 设置MQTT凭证
      if (mqttUsername && mqttPassword) {
        credentials.value = {
          username: mqttUsername,
          password: mqttPassword,
          topicGroups: []
        }
        
        // 解析主题组
        try {
          const topicGroupsStr = urlParams.get('mqttTopicGroups')
          if (topicGroupsStr) {
            const topicGroups = JSON.parse(decodeURIComponent(topicGroupsStr))
            credentials.value.topicGroups = topicGroups
            mqttTopicGroups.value = topicGroups

            // 根据mqttTopicGroups创建状态卡 - 需要在数据加载前初始化
            console.log(`[DouyinTrackingMonitor] 初始化 ${topicGroups.length} 个终端状态卡`)
            
            // 清空现有状态卡，确保只基于mqttTopicGroups创建状态卡
            terminalStatus.value = []
            
            // 为每个topicGroup创建一个状态卡
            topicGroups.forEach(group => {
              if (group.terminalName && group.topics && group.topics.task_reply_topics) {
                const topic = group.topics.task_reply_topics
                const parts = topic.split('/')
                const terminalId = parts[parts.length - 1]
                
                // 添加状态卡
                terminalStatus.value.push({
                  id: terminalId,
                  name: group.terminalName, // 使用主题组中的终端名称
                  currentStatus: '',
                  latestMessage: '等待任务开始',
                  lastUpdateTime: formatTime(new Date()),
                  taskCompleted: false,
                  executeId: '',
                  taskId: params?.taskId || '',
                  userData: null
                })
                
                console.log(`[DouyinTrackingMonitor] 创建终端状态卡: ${group.terminalName}, ID: ${terminalId}`)
              }
            })
          }
        } catch (e) {
          console.error('解析主题组失败:', e)
        }
      }
      
      // 提取终端名称，用于显示
      extractTerminalName()
      
      // 连接MQTT服务
      try {
        if (credentials.value) {
          await connectMqtt()
        }
        
        // 获取数据
        console.log('[DouyinTrackingMonitor] 页面加载完成，准备获取数据')
        await fetchTrackingData()
        
        // 如果启用自动订阅，订阅主题
        if (autoSubscribe && credentials.value && credentials.value.topicGroups) {
          await handleSubscribe()
        }
      } catch (error) {
        console.error('初始化MQTT连接失败:', error)
        ElMessage.error('MQTT连接失败，请检查网络或凭证')
      }
    })
    
    // 连接到MQTT服务器
    const connectMqtt = async () => {
      try {
        isLoading.value = true
        await mqttService.connect(credentials.value)
        mqttConnected.value = mqttService.connected.value
        
        console.log('MQTT连接成功')
        ElMessage.success('MQTT连接成功')
        
        // 监听MQTT连接状态变化
        watch(() => mqttService.connected.value, (newValue) => {
          mqttConnected.value = newValue
        })
        
        return true
      } catch (error) {
        console.error('MQTT连接失败:', error)
        ElMessage.error('MQTT连接失败: ' + error.message)
        return false
      } finally {
        isLoading.value = false
      }
    }
    
    // 订阅主题
    const handleSubscribe = async () => {
      try {
        if (!mqttConnected.value) {
          ElMessage.warning('MQTT未连接，请先连接')
          return
        }
        
        subscribing.value = true
        
        if (isSubscribed.value) {
          // 取消订阅所有主题
          subscribedTopics.value.forEach(topic => {
            mqttService.unsubscribe(topic)
          })
          
          subscribedTopics.value = []
          isSubscribed.value = false
          ElMessage.success('已取消订阅所有主题')
          return
        }
        
        // 仅订阅mqttTopicGroups中的主题
        if (credentials.value && credentials.value.topicGroups) {
          const promises = []
          const topicsToSubscribe = []
          
          credentials.value.topicGroups.forEach(group => {
            if (group.topics && group.topics.task_reply_topics) {
              const topic = group.topics.task_reply_topics
              // 避免重复订阅
              if (!subscribedTopics.value.includes(topic)) {
                promises.push(
                  mqttService.subscribe(topic, handleMqttMessage)
                )
                topicsToSubscribe.push(topic)
              }
            }
          })
          
          if (promises.length > 0) {
            await Promise.all(promises)
            
            // 添加到已订阅主题列表
            topicsToSubscribe.forEach(topic => {
              if (!subscribedTopics.value.includes(topic)) {
                subscribedTopics.value.push(topic)
              }
            })
            
            isSubscribed.value = subscribedTopics.value.length > 0
            ElMessage.success(`已订阅 ${topicsToSubscribe.length} 个主题`)
          } else {
            ElMessage.info('所有主题已订阅')
          }
        } else {
          ElMessage.warning('没有配置主题信息')
        }
      } catch (error) {
        console.error('订阅主题失败:', error)
        ElMessage.error('订阅主题失败: ' + error.message)
      } finally {
        subscribing.value = false
      }
    }
    
    // 处理MQTT消息
    const handleMqttMessage = (message, topic) => {
      // 添加到消息列表
      mqttMessages.value.unshift({
        topic,
        message,
        timestamp: new Date(),
        content: message
      })
      
      // 限制消息列表长度
      if (mqttMessages.value.length > 100) {
        mqttMessages.value.pop()
      }
      
      // 处理状态消息
      try {
        // 获取终端ID
        const parts = topic.split('/')
        const terminalId = parts[parts.length - 1]
        
        // 检查是否为终端状态消息
        if (typeof message === 'object' && message !== null) {
          // 检查该终端ID是否存在于mqttTopicGroups中
          const isValidTerminal = credentials.value && credentials.value.topicGroups && 
            credentials.value.topicGroups.some(group => {
              if (!group.topics || !group.topics.task_reply_topics) return false
              const parts = group.topics.task_reply_topics.split('/')
              return parts[parts.length - 1] === terminalId
            })
          
          if (!isValidTerminal) {
            console.log(`[DouyinTrackingMonitor] 忽略非mqttTopicGroups中的终端消息: ${terminalId}`)
            return
          }
          
          // 查找或创建终端状态
          let terminal = terminalStatus.value.find(t => t.id === terminalId)
          
          if (!terminal) {
            // 查找终端名称
            let terminalName = `终端 ${terminalId.substring(0, 8)}...`
            if (credentials.value && credentials.value.topicGroups) {
              const group = credentials.value.topicGroups.find(g => {
                if (!g.topics || !g.topics.task_reply_topics) return false
                const parts = g.topics.task_reply_topics.split('/')
                return parts[parts.length - 1] === terminalId
              })
              
              if (group && group.terminalName) {
                terminalName = group.terminalName
              }
            }
            
            // 创建新的终端状态
            terminal = {
              id: terminalId,
              name: terminalName,
              currentStatus: '',
              latestMessage: '',
              lastUpdateTime: '',
              taskCompleted: false,
              executeId: '',
              taskId: '',
              userData: null
            }
            
            terminalStatus.value.push(terminal)
            console.log(`[DouyinTrackingMonitor] 创建新终端状态: ${terminalName}, ID: ${terminalId}`)
          }
          
          // 更新终端状态
          const now = new Date()
          
          // 更新状态
          if (message.status) {
            terminal.currentStatus = message.status
          }
          
          // 更新消息
          if (message.message) {
            terminal.latestMessage = message.message
          }
          
          // 更新执行ID
          if (message.execute_id) {
            terminal.executeId = message.execute_id
          }
          
          // 更新任务ID
          if (message.task_id) {
            terminal.taskId = message.task_id
            // 保留全局taskId更新，因为它用于API请求
            taskId.value = message.task_id
          }
          
          // 提取用户数据（如果有）
          if (message.meta && message.meta.data_tracking && message.meta.data_tracking.userData && message.meta.data_tracking.userData.length > 0) {
            terminal.userData = message.meta.data_tracking.userData[0]
            console.log('[DouyinTrackingMonitor] MQTT消息中提取用户数据:', terminal.userData)
          }
          
          // 更新时间
          terminal.lastUpdateTime = formatTime(now)
          // lastUpdateTime.value = terminal.lastUpdateTime
          
          // 检查是否完成
          if (terminal.currentStatus === 'completed' && !terminal.taskCompleted) {
            terminal.taskCompleted = true
            // 移除全局taskCompleted更新，防止交叉影响  
            // taskCompleted.value = true
            
            // 获取任务数据
            fetchTrackingData()
          }
        }
      } catch (error) {
        console.error('处理MQTT消息失败:', error)
      }
    }
    
    // 获取抖音数据监测任务数据
    const fetchTrackingData = async () => {
      // 检查任务参数中的user_id，不再检查taskId
      if (!taskParams.value || !taskParams.value.user_id) {
        console.warn('[DouyinTrackingMonitor] 缺少任务参数(user_id)，无法获取数据')
        ElMessage.warning('缺少任务参数，无法获取数据')
        return
      }
      
      // 检查API配置
      if (!apiConfig.value || !apiConfig.value.baseUrl) {
        console.warn('[DouyinTrackingMonitor] 缺少API配置，无法获取数据')
        ElMessage.warning('缺少API配置，无法获取数据')
        return
      }
      
      console.log('[DouyinTrackingMonitor] 开始获取数据:', { 
        userId: taskParams.value.user_id,
        deviceId: 'douyin-data-tracking-chrome-extension',
        taskId: taskId.value,
        baseUrl: apiConfig.value.baseUrl,
        path: apiConfig.value.maintenancePath
      })
      
      try {
        isLoadingData.value = true
        applying.value = true
        
        // 获取数据
        const response = await fetchDouyinTrackingData(
          taskParams.value.user_id,
          'douyin-data-tracking-chrome-extension',
          apiLogs.value,
          taskId.value
        )
        
        console.log('[DouyinTrackingMonitor] 成功获取数据响应:', response)
        
        if (response && response.success) {
          // 处理数据
          const newTrackingData = processTrackingData(response)
          console.log('[DouyinTrackingMonitor] 处理后的新数据:', newTrackingData)
          
          // 合并数据而不是替换
          // 1. 合并userData（如果存在）
          if (newTrackingData.userData && newTrackingData.userData.length > 0) {
            if (!trackingData.value.userData) {
              trackingData.value.userData = []
            }
            
            // 使用抖音号或其他唯一标识符进行合并
            newTrackingData.userData.forEach(newUser => {
              // 尝试查找可用的唯一标识符
              const uniqueId = newUser.抖音号 || newUser.douyin_id || newUser.id;
              
              if (uniqueId) {
                // 查找现有用户数据中是否有匹配项
                const existingUserIndex = trackingData.value.userData.findIndex(existingUser => 
                  (existingUser.抖音号 && existingUser.抖音号 === uniqueId) || 
                  (existingUser.douyin_id && existingUser.douyin_id === uniqueId) ||
                  (existingUser.id && existingUser.id === uniqueId)
                );
                
                if (existingUserIndex >= 0) {
                  // 如果找到匹配项，检查是否需要更新
                  const existingUser = trackingData.value.userData[existingUserIndex];
                  
                  if (newUser.updateTime && (!existingUser.updateTime || 
                      new Date(newUser.updateTime) > new Date(existingUser.updateTime))) {
                    // 合并对象，保留所有字段
                    trackingData.value.userData[existingUserIndex] = {
                      ...existingUser,
                      ...newUser
                    };
                    console.log(`[DouyinTrackingMonitor] 更新现有用户数据(ID: ${uniqueId}):`, 
                      trackingData.value.userData[existingUserIndex]);
                  }
                } else {
                  // 如果没有找到匹配项，添加新用户
                  trackingData.value.userData.push(newUser);
                  console.log(`[DouyinTrackingMonitor] 添加新用户数据(ID: ${uniqueId}):`, newUser);
                }
              } else {
                // 如果没有唯一标识符，暂时先添加
                trackingData.value.userData.push(newUser);
                console.log('[DouyinTrackingMonitor] 添加无唯一标识符的用户数据:', newUser);
              }
            });
            
            console.log('[DouyinTrackingMonitor] 合并后的用户数据列表:', trackingData.value.userData);
          }
          
          // 2. 合并内容数据（添加新的不重复项）
          if (newTrackingData.contentData && newTrackingData.contentData.length > 0) {
            if (!trackingData.value.contentData) {
              trackingData.value.contentData = []
            }
            
            // 创建一个标题到索引的映射
            const titleToIndexMap = {};
            trackingData.value.contentData.forEach((item, index) => {
              if (item.标题) {
                titleToIndexMap[item.标题] = index;
              }
            });
            
            // 处理新内容数据
            newTrackingData.contentData.forEach(newItem => {
              if (newItem.标题) {
                const existingIndex = titleToIndexMap[newItem.标题];
                
                if (existingIndex !== undefined) {
                  // 更新现有条目 - 合并数据
                  trackingData.value.contentData[existingIndex] = {
                    ...trackingData.value.contentData[existingIndex],
                    ...newItem
                  };
                  console.log(`[DouyinTrackingMonitor] 更新现有内容数据(标题: ${newItem.标题})`);
                } else {
                  // 添加新条目
                  trackingData.value.contentData.push(newItem);
                  console.log(`[DouyinTrackingMonitor] 添加新内容数据(标题: ${newItem.标题})`);
                }
              } else {
                // 没有标题的条目直接添加
                trackingData.value.contentData.push(newItem);
                console.log('[DouyinTrackingMonitor] 添加无标题的内容数据');
              }
            });
            
            console.log('[DouyinTrackingMonitor] 合并后的内容数据:', trackingData.value.contentData);
          }
          
          // 3. 合并操作数据（使用键名合并）
          if (newTrackingData.operationData && newTrackingData.operationData.length > 0) {
            if (!trackingData.value.operationData) {
              trackingData.value.operationData = []
            }
            
            // 将现有操作数据转换为映射
            const existingOperations = {}
            trackingData.value.operationData.forEach(item => {
              const key = Object.keys(item)[0]
              existingOperations[key] = item[key]
            })
            
            // 添加或更新操作数据
            newTrackingData.operationData.forEach(item => {
              const key = Object.keys(item)[0]
              existingOperations[key] = item[key]
            })
            
            // 转换回数组格式
            trackingData.value.operationData = Object.entries(existingOperations).map(([key, value]) => {
              const obj = {}
              obj[key] = value
              return obj
            })
            
            console.log('[DouyinTrackingMonitor] 合并后的操作数据:', trackingData.value.operationData)
          }
          
          // 4. 更新终端任务（保留状态记录）
          if (newTrackingData.terminalTasks && newTrackingData.terminalTasks.length > 0) {
            if (!trackingData.value.terminalTasks) {
              trackingData.value.terminalTasks = []
            }
            
            // 合并终端任务数据 - 以terminal_id和execute_id为键
            const taskMap = new Map()
            
            // 先添加现有任务
            trackingData.value.terminalTasks.forEach(task => {
              const key = `${task.terminal_id}-${task.execute_id || 'none'}`
              taskMap.set(key, task)
            })
            
            // 再添加/更新新任务
            newTrackingData.terminalTasks.forEach(task => {
              const key = `${task.terminal_id}-${task.execute_id || 'none'}`
              // 如果是相同的任务，但状态更新，则使用新任务
              if (!taskMap.has(key) || getStatusPriority(task.status) >= getStatusPriority(taskMap.get(key).status)) {
                taskMap.set(key, task)
              }
            })
            
            // 转换回数组
            trackingData.value.terminalTasks = Array.from(taskMap.values())
            
            console.log('[DouyinTrackingMonitor] 合并后的终端任务:', trackingData.value.terminalTasks)
          }
          
          // 5. 更新任务状态（如果有更新）
          if (newTrackingData.taskStatus) {
            trackingData.value.taskStatus = newTrackingData.taskStatus
          }
          
          // 计算统计数据 - 使用合并后的数据
          statsData.value = getOperationStats(
            trackingData.value.operationData, 
            trackingData.value.contentData
          )
          console.log('[DouyinTrackingMonitor] 更新后的统计数据:', statsData.value)
          
          // 存储原始数据映射，用于详情展示
          if (statsData.value.rawData) {
            rawData.value = statsData.value.rawData
          }
          
          // 生成用户信息展示项
          userDisplayItems.value = getUserDataDisplayItems(trackingData.value.userData, statsData.value)
          console.log('[DouyinTrackingMonitor] 用户展示项:', userDisplayItems.value)
          
          // 更新任务状态
          if (trackingData.value.taskStatus) {
            console.log('[DouyinTrackingMonitor] 任务状态:', trackingData.value.taskStatus)
            // 查找或创建终端状态
            const terminalIds = new Set()
            
            if (trackingData.value.terminalTasks && trackingData.value.terminalTasks.length > 0) {
              console.log('[DouyinTrackingMonitor] 终端任务数量:', trackingData.value.terminalTasks.length)
              
              // 只处理存在于mqttTopicGroups中的终端
              trackingData.value.terminalTasks.forEach(task => {
                // 验证终端ID是否存在于mqttTopicGroups中
                const isValidTerminal = credentials.value && credentials.value.topicGroups && 
                  credentials.value.topicGroups.some(group => {
                    if (!group.topics || !group.topics.task_reply_topics) return false;
                    const parts = group.topics.task_reply_topics.split('/');
                    return parts[parts.length - 1] === task.terminal_id;
                  });
                
                if (!isValidTerminal) {
                  console.log(`[DouyinTrackingMonitor] 忽略非mqttTopicGroups中的终端任务: ${task.terminal_id}`);
                  return;
                }
                
                terminalIds.add(task.terminal_id)
                
                // 提取用户数据（如果有）
                let userData = null
                if (task.meta && task.meta.data_tracking && task.meta.data_tracking.userData && task.meta.data_tracking.userData.length > 0) {
                  userData = task.meta.data_tracking.userData[0]
                  console.log('[DouyinTrackingMonitor] 从终端任务中提取用户数据:', userData)
                }
                
                // 查找或创建终端状态
                let terminal = terminalStatus.value.find(t => t.id === task.terminal_id)
                
                if (!terminal) {
                  // 获取终端名称
                  let terminalName = `终端 ${task.terminal_id.substring(0, 8)}...`;
                  if (credentials.value && credentials.value.topicGroups) {
                    const matchingGroup = credentials.value.topicGroups.find(group => {
                      if (!group.topics || !group.topics.task_reply_topics) return false;
                      const parts = group.topics.task_reply_topics.split('/');
                      return parts[parts.length - 1] === task.terminal_id;
                    });
                    
                    if (matchingGroup && matchingGroup.terminalName) {
                      terminalName = matchingGroup.terminalName;
                    }
                  }
                  
                  terminal = {
                    id: task.terminal_id,
                    name: terminalName,
                    currentStatus: task.status,
                    latestMessage: task.message?.replace(/"/g, '') || '',
                    lastUpdateTime: formatDateTime(task.completed_time || task.start_time),
                    taskCompleted: task.status === 'completed',
                    executeId: task.execute_id,
                    taskId: task.task_id,
                    userData: userData // 添加用户数据
                  }
                  
                  terminalStatus.value.push(terminal)
                  console.log('[DouyinTrackingMonitor] 创建新终端状态:', terminal)
                } else {
                  // 只在状态为空或更高级别时更新
                  if (!terminal.currentStatus || 
                      getStatusPriority(task.status) > getStatusPriority(terminal.currentStatus)) {
                    terminal.currentStatus = task.status
                    terminal.latestMessage = task.message?.replace(/"/g, '') || ''
                    terminal.lastUpdateTime = formatDateTime(task.completed_time || task.start_time)
                    terminal.taskCompleted = task.status === 'completed'
                    terminal.executeId = task.execute_id
                    terminal.taskId = task.task_id
                    
                    // 如果有用户数据，更新用户数据
                    if (userData) {
                      terminal.userData = userData
                    }
                    
                    console.log('[DouyinTrackingMonitor] 更新终端状态:', terminal)
                  }
                }
              })
              
              // 移除不在当前任务终端列表中的状态卡
              // 但只移除那些不在mqttTopicGroups中的终端
              if (terminalIds.size > 0) {
                const validMqttIds = new Set();
                
                // 收集所有有效的mqttTopicGroups终端ID
                if (credentials.value && credentials.value.topicGroups) {
                  credentials.value.topicGroups.forEach(group => {
                    if (group.topics && group.topics.task_reply_topics) {
                      const parts = group.topics.task_reply_topics.split('/');
                      const id = parts[parts.length - 1];
                      validMqttIds.add(id);
                    }
                  });
                }
                
                // 只保留当前任务中的终端或mqttTopicGroups中的终端
                terminalStatus.value = terminalStatus.value.filter(terminal => 
                  terminalIds.has(terminal.id) || validMqttIds.has(terminal.id)
                );
              }
            } else {
              console.log('[DouyinTrackingMonitor] 未发现终端任务')
            }
          } else {
            console.log('[DouyinTrackingMonitor] 未包含任务状态信息')
          }
          
          // 渲染图表
          await nextTick()
          renderCharts()
          
          ElMessage.success('数据获取并合并成功')
        } else {
          console.warn('[DouyinTrackingMonitor] 获取数据异常:', response)
          ElMessage.warning(response?.error || '未获取到数据或数据为空')
        }
      } catch (error) {
        console.error('[DouyinTrackingMonitor] 获取抖音数据监测任务数据失败:', error)
        
        // 提取更详细的错误信息
        let errorMessage = '获取数据失败'
        
        if (error.response) {
          // 如果有响应，记录响应信息
          errorMessage += `: ${error.response.status} ${error.response.statusText}`
          console.error('[DouyinTrackingMonitor] API错误响应:', {
            status: error.response.status,
            statusText: error.response.statusText,
            data: error.response.data
          })
        } else if (error.request) {
          // 请求已发送但没有收到响应
          errorMessage += ': 服务器无响应'
          console.error('[DouyinTrackingMonitor] 无响应:', error.request)
        } else {
          // 请求设置时出错
          errorMessage += `: ${error.message}`
          console.error('[DouyinTrackingMonitor] 请求错误:', error.message)
        }
        
        ElMessage.error(errorMessage)
      } finally {
        isLoadingData.value = false
        applying.value = false
      }
    }
    
    // 渲染图表
    const renderCharts = () => {
      if (statsData.value.interactionData.length === 0) {
        return;
      }
      
      // 获取图表数据
      const chartData = getChartData(
        trackingData.value.userData,
        statsData.value.interactionData,
        statsData.value.videoStats // 传递视频统计数据用于增强图表
      );
      
      const ctx = interactionChart.value?.getContext('2d');
      if (!ctx) return;
      
      // 销毁旧图表
      if (chart) {
        chart.destroy();
      }
      
      // 创建新图表
      chart = new Chart(ctx, {
        type: 'doughnut',
        data: chartData.interactionChartData,
        options: {
          responsive: true,
          plugins: {
            legend: {
              position: 'right'
            },
            title: {
              display: true,
              text: '互动数据分布'
            },
            tooltip: {
              callbacks: {
                label: function(context) {
                  const label = context.label || '';
                  const value = context.raw || 0;
                  const total = context.chart.data.datasets[0].data.reduce((a, b) => a + b, 0);
                  const percentage = Math.round((value / total) * 100);
                  return `${label}: ${value} (${percentage}%)`;
                }
              }
            }
          }
        }
      });
      
      // 如果有视频统计数据，添加额外的视频完播率图表
      if (statsData.value.videoStats && statsData.value.videoStats.length > 0) {
        // 查找有无额外的视频数据图表容器
        const videoCompletionContainer = document.getElementById('video-completion-chart');
        
        if (videoCompletionContainer) {
          // 获取视频完播率数据
          const videos = statsData.value.videoStats.slice(0, 10); // 取前10个视频
          const labels = videos.map(v => v.title.length > 10 ? v.title.substring(0, 10) + '...' : v.title);
          const completionData = videos.map(v => parseFloat((v.completionRate * 100).toFixed(2)));
          const fiveSecCompletionData = videos.map(v => parseFloat((v.fiveSecCompletionRate * 100).toFixed(2)));
          
          // 创建视频完播率图表
          const videoChart = new Chart(videoCompletionContainer, {
            type: 'bar',
            data: {
              labels: labels,
              datasets: [
                {
                  label: '完播率',
                  data: completionData,
                  backgroundColor: 'rgba(75, 192, 192, 0.6)',
                  borderColor: 'rgba(75, 192, 192, 1)',
                  borderWidth: 1
                },
                {
                  label: '5秒完播率',
                  data: fiveSecCompletionData,
                  backgroundColor: 'rgba(255, 159, 64, 0.6)',
                  borderColor: 'rgba(255, 159, 64, 1)',
                  borderWidth: 1
                }
              ]
            },
            options: {
              responsive: true,
              scales: {
                y: {
                  beginAtZero: true,
                  max: 100,
                  title: {
                    display: true,
                    text: '百分比 (%)'
                  }
                },
                x: {
                  ticks: {
                    maxRotation: 45,
                    minRotation: 45
                  }
                }
              },
              plugins: {
                legend: {
                  position: 'top'
                },
                title: {
                  display: true,
                  text: '视频完播率统计'
                }
              }
            }
          });
        }
      }
    }
    
    // 状态样式函数
    const getStatusClass = (status) => {
      switch (status) {
        case 'queued': return 'status-queued'
        case 'started': return 'status-started'
        case 'running': return 'status-running'
        case 'completed': return 'status-completed'
        default: return 'status-unknown'
      }
    }
    
    // 状态图标函数
    const getStatusIconClass = (status) => {
      switch (status) {
        case 'queued': return 'icon-queued'
        case 'started': return 'icon-started'
        case 'running': return 'icon-running'
        case 'completed': return 'icon-completed'
        default: return 'icon-unknown'
      }
    }
    
    // 获取状态标签类型
    const getStatusTagType = (status) => {
      switch (status) {
        case 'queued': return 'info'
        case 'started': return 'warning'
        case 'running': return 'primary'
        case 'completed': return 'success'
        default: return 'info'
      }
    }
    
    // 获取状态优先级
    const getStatusPriority = (status) => {
      switch (status) {
        case 'queued': return 1
        case 'started': return 2
        case 'running': return 3
        case 'completed': return 4
        default: return 0
      }
    }
    
    // 获取状态步骤索引
    const getStatusStepIndex = (status) => {
      switch (status) {
        case 'queued': return 1
        case 'started': return 2
        case 'running': return 3
        case 'completed': return 4
        default: return 0
      }
    }
    
    // 判断状态是否激活
    const isStatusActive = (checkStatus, currentStatus) => {
      return checkStatus === currentStatus;
    }
    
    // 判断状态是否已完成
    const isStatusCompleted = (checkStatus, currentStatus) => {
      const statusOrder = ['queued', 'started', 'running', 'completed'];
      const checkIndex = statusOrder.indexOf(checkStatus);
      const currentIndex = statusOrder.indexOf(currentStatus);
      
      return checkIndex < currentIndex;
    }
    
    // 清空消息
    const clearMessages = () => {
      mqttMessages.value = []
    }
    
    // 清空日志
    const clearLogs = () => {
      apiLogs.value = []
    }
    
    // 处理订阅单个主题
    const handleSubscribeTopic = async (topic) => {
      try {
        await mqttService.subscribe(topic, handleMqttMessage)
        subscribedTopics.value.push(topic)
        ElMessage.success(`已订阅主题: ${topic}`)
      } catch (error) {
        console.error('订阅主题失败:', error)
        ElMessage.error('订阅主题失败: ' + error.message)
      }
    }
    
    // 处理取消订阅单个主题
    const handleUnsubscribeTopic = (topic) => {
      mqttService.unsubscribe(topic)
      subscribedTopics.value = subscribedTopics.value.filter(t => t !== topic)
      ElMessage.success(`已取消订阅主题: ${topic}`)
    }
    
    // 应用设置
    const handleApplySettings = async (newSettings) => {
      try {
        applying.value = true
        
        // 断开当前连接
        mqttService.disconnect()
        mqttConnected.value = false
        isSubscribed.value = false
        subscribedTopics.value = []
        
        // 更新凭证
        credentials.value = {
          ...credentials.value,
          ...newSettings
        }
        
        // 重新连接
        await connectMqtt()
        
        ElMessage.success('设置已应用')
      } catch (error) {
        console.error('应用设置失败:', error)
        ElMessage.error('应用设置失败: ' + error.message)
      } finally {
        applying.value = false
      }
    }
    
    // 计算数据占比百分比
    const calculatePercentage = (value, maxValue) => {
      if (!maxValue || maxValue <= 0) return 0
      return Math.min(Math.round((value / maxValue) * 100), 100)
    }
    
    // 获取内容数据最大值
    const getMaxContentValue = () => {
      if (!statsData.value || !statsData.value.contentData) return 0
      const values = statsData.value.contentData.map(item => item.value)
      return Math.max(...values, 1)
    }
    
    // 获取其他数据最大值
    const getMaxOtherValue = () => {
      if (!statsData.value || !statsData.value.otherData) return 0
      const values = statsData.value.otherData.map(item => item.value)
      return Math.max(...values, 1)
    }
    
    // 获取随机颜色（确保相同标签使用相同颜色）
    const getRandomColor = (label) => {
      if (colorMap[label]) {
        return colorMap[label]
      }
      
      const colors = [
        '#409EFF', '#67C23A', '#E6A23C', '#F56C6C', '#909399',
        '#36B368', '#FF9900', '#FF2D55', '#9C27B0', '#03A9F4'
      ]
      
      const index = Object.keys(colorMap).length % colors.length
      colorMap[label] = colors[index]
      return colorMap[label]
    }
    
    // 获取当前URL（安全方法）
    const getCurrentUrl = () => {
      try {
        return window?.location?.href || '';
      } catch (e) {
        console.error('获取当前URL失败:', e);
        return '';
      }
    }
    
    // 格式化原始数据用于表格展示
    const formatRawDataForTable = (data) => {
      if (!data || typeof data !== 'object') return []
      
      return Object.entries(data).map(([key, value]) => {
        return {
          key,
          value: typeof value === 'object' ? JSON.stringify(value) : value.toString()
        }
      }).sort((a, b) => a.key.localeCompare(b.key))
    }
    
    // 切换详情视图显示
    const toggleDetailView = () => {
      const now = Date.now()
      
      // 检查是否在3秒内
      if (now - debugLastClickTime.value > 3000) {
        // 超过3秒，重置计数器
        debugClickCount.value = 1
      } else {
        // 3秒内，增加计数
        debugClickCount.value++
      }
      
      // 更新最后点击时间
      debugLastClickTime.value = now
      
      // 只有当点击次数大于5次时才切换显示
      if (debugClickCount.value > 5) {
        showDetailView.value = !showDetailView.value
        debugClickCount.value = 0 // 重置计数器
      }
    }
    
    // 从mqttTopicGroups提取终端名称
    const extractTerminalName = () => {
      try {
        const topicGroupsStr = urlParams.get('mqttTopicGroups');
        if (topicGroupsStr) {
          const topicGroups = JSON.parse(decodeURIComponent(topicGroupsStr));
          mqttTopicGroups.value = topicGroups;
          
          // 从第一个终端获取名称
          if (topicGroups && topicGroups.length > 0) {
            terminalName.value = topicGroups[0].terminalName || '未知终端';
            
            // 从主题路径提取终端ID作为抖音ID
            if (topicGroups[0].topics && topicGroups[0].topics.task_reply_topics) {
              const terminalId = extractTerminalId(topicGroups[0].topics.task_reply_topics);
              douyinId.value = terminalId ? terminalId.substring(0, 12) : '未知ID';
            }
            
            console.log('提取到的终端名称:', terminalName.value);
            console.log('提取到的抖音ID:', douyinId.value);
          }
        } else {
          console.warn('URL中没有找到mqttTopicGroups参数');
          terminalName.value = '未知终端';
          douyinId.value = '未知ID';
        }
      } catch (error) {
        console.error('解析mqttTopicGroups失败:', error);
        terminalName.value = '未知终端';
        douyinId.value = '未知ID';
      }
    };
    
    // 获取用户数据表格列
    const getUserDataColumns = () => {
      // 如果没有用户数据，返回空对象
      if (!trackingData.value.userData || trackingData.value.userData.length === 0) {
        return {};
      }
      
      // 从所有用户数据中收集所有可能的列
      const columns = {};
      trackingData.value.userData.forEach(user => {
        if (user && typeof user === 'object') {
          Object.keys(user).forEach(key => {
            columns[key] = true;
          });
        }
      });
      
      return columns;
    };
    
    return {
      // MQTT状态
      mqttConnected,
      isSubscribed,
      subscribedTopics,
      credentials,
      
      // UI状态
      isLoading,
      isLoadingData,
      subscribing,
      applying,
      showDetailView,
      
      // 终端状态
      terminalStatus,
      currentStatus,
      latestMessage,
      lastUpdateTime,
      taskCompleted,
      executeId,
      taskId,
      
      // 数据
      trackingData,
      statsData,
      taskParams,
      apiConfig,
      
      // 消息和日志
      mqttMessages,
      apiLogs,
      
      // 图表
      interactionChart,
      
      // 新增属性
      userDisplayItems,
      showRawDataDialog,
      rawData,
      hasRawData,
      
      // 终端信息
      terminalName,
      douyinId,
      playCount,
      likeCount,
      commentCount,
      shareCount,
      publishCount,
      
      // 关键指标
      totalOperationCount,
      videoCount,
      totalPlayCount,
      
      // 方法
      connectMqtt,
      handleSubscribe,
      fetchTrackingData,
      getStatusTagType,
      getStatusPriority,
      clearMessages,
      clearLogs,
      handleSubscribeTopic,
      handleUnsubscribeTopic,
      handleApplySettings,
      calculatePercentage,
      getMaxContentValue,
      getMaxOtherValue,
      getRandomColor,
      formatRawDataForTable,
      getOperationTypeText,
      getStatusText,
      getCurrentUrl,
      toggleDetailView,
      getUserDataColumns
    }
  }
}
</script>

<style scoped>
@import '../assets/css/mqttMonitor.css';

/* 主页面样式 */
.tracking-monitor {
  padding: 20px;
  background-color: #f5f7fa;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

/* 标题区域 */
.page-title {
  margin-bottom: 20px;
  font-size: 22px;
  font-weight: 600;
  color: #333;
  padding-bottom: 10px;
  border-bottom: 1px solid #ebeef5;
}

/* 信息概览面板 */
.dashboard-overview {
  display: flex;
  gap: 20px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

/* 通用卡片样式 */
.info-card, .metrics-card {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.05);
  flex: 1;
  min-width: 300px;
  display: flex;
  flex-direction: column;
}

.info-card-header, .metrics-card-header {
  padding: 15px;
  font-size: 16px;
  font-weight: 600;
  color: #333;
  border-bottom: 1px solid #ebeef5;
}

.info-card-content, .metrics-card-content {
  padding: 15px;
  flex: 1;
  display: flex;
  flex-direction: column;
}

/* 账号信息卡片 */
.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.info-item {
  display: flex;
  align-items: center;
}

.info-label {
  color: #606266;
  font-weight: 500;
  min-width: 70px;
}

.info-value {
  color: #333;
  font-weight: 500;
}

/* 关键指标卡片 */
.metrics-list {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex: 1;
}

.metric-item {
  text-align: center;
  padding: 15px;
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.metric-value {
  font-size: 32px;
  font-weight: 600;
  margin-bottom: 8px;
}

.metric-label {
  font-size: 14px;
  color: #606266;
}

.primary-color { color: #409EFF; }
.secondary-color { color: #67C23A; }
.accent-color { color: #E6A23C; }

/* 数据统计卡片 */
.data-stats-section {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.stats-row {
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
}

.stats-card {
  flex: 1;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.05);
  padding: 15px;
  min-width: 300px;
}

.stats-header {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 15px;
  color: #333;
  border-bottom: 1px solid #ebeef5;
  padding-bottom: 8px;
}

/* 图表容器 */
.chart-container {
  height: 280px;
  position: relative;
  margin-top: 10px;
}

/* 表格容器 */
.table-container {
  margin-top: 10px;
}

/* 状态卡片区域容器 */
.section {
  margin-bottom: 20px;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
  margin-top: 0;
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 1px solid #ebeef5;
}

@media (max-width: 1200px) {
  .stats-row {
    flex-direction: column;
  }
  
  .dashboard-overview {
    flex-direction: column;
  }

  .info-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .metrics-list {
    flex-direction: column;
  }
  
  .metric-item {
    width: 100%;
    padding: 10px 0;
  }
}
</style> 