<template>
  <div class="mqtt-dashboard-container">
    <!-- 任务状态仪表板 -->
    <div class="task-dashboard">
      <div class="dashboard-header">
        <div class="header-actions">
          <button class="hidden-debug-btn" @click="toggleDetailView">
            <span class="debug-icon"></span>
          </button>
          <!-- MQTT状态指示器 -->
          <!-- <div class="mqtt-status">
            <div :class="['status-dot', mqttConnected ? 'connected' : 'disconnected']"></div>
            <!-- <span>MQTT {{ mqttConnected ? '已连接' : '未连接' }}</span>
            <button @click="refreshTaskStatus" class="refresh-btn" :disabled="isLoading">
              <i class="el-icon-refresh"></i>
              刷新
            </button> -->
          <!-- </div> --> 
        </div>
      </div>
      
      <!-- 使用TaskStatusBlock组件替换原有的状态卡片 -->
      <TaskStatusBlock 
        :terminal-status="formattedTerminalStatus"
        :credentials="credentials"
        title="养号任务状态"
      />
      
      <!-- 养号结果数据 -->
      <div v-if="maintenanceData" class="maintenance-data-section">
        <div class="section-header">
          <h3>养号结果数据</h3>
        </div>
        
        <!-- 养号操作统计 - 简洁扁平化设计 -->
        <div class="maintenance-stats">
          <div class="stats-header">操作统计</div>
          <div class="stats-cards">
            <div class="stat-card">
              <div class="stat-circle view-circle">
                <div class="stat-value">{{ calculateTotalStats('view') }}</div>
          </div>
              <div class="stat-label">浏览</div>
            </div>
            <div class="stat-card">
              <div class="stat-circle like-circle">
                <div class="stat-value">{{ calculateTotalStats('like') }}</div>
              </div>
              <div class="stat-label">点赞</div>
            </div>
            <div class="stat-card">
              <div class="stat-circle comment-circle">
                <div class="stat-value">{{ calculateTotalStats('comment') }}</div>
              </div>
              <div class="stat-label">评论</div>
            </div>
            <div class="stat-card">
              <div class="stat-circle follow-circle">
                <div class="stat-value">{{ calculateTotalStats('follow') }}</div>
              </div>
              <div class="stat-label">关注</div>
            </div>
            <div class="stat-card">
              <div class="stat-circle favorite-circle">
                <div class="stat-value">{{ calculateTotalStats('favorite') }}</div>
              </div>
              <div class="stat-label">收藏</div>
            </div>
          </div>
        </div>
        
        <!-- 养号操作明细表格 - 简化设计 -->
        <div class="maintenance-details">
          <div class="details-header">操作明细</div>
          <div class="details-table">
            <table>
              <thead>
                <tr>
                  <th>时间</th>
                  <th>操作类型</th>
                  <th>视频作者</th>
                  <th>视频标题</th>
                  <th>标签</th>
                  <th>评论内容</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(result, index) in paginatedMaintenanceResults" :key="index">
                  <td>{{ formatTimeString(result.created_at) }}</td>
                  <td>
                    <div class="operation-types">
                      <span v-if="result.data.view" class="operation-badge view">浏览</span>
                      <span v-if="result.data.like" class="operation-badge like">点赞</span>
                      <span v-if="result.data.comment" class="operation-badge comment">评论</span>
                      <span v-if="result.data.follow" class="operation-badge follow">关注</span>
                      <span v-if="result.data.favorite" class="operation-badge favorite">收藏</span>
                    </div>
                  </td>
                  <td>{{ result.data.video_creator || '-' }}</td>
                  <td class="title-cell">{{ result.data.video_title || '-' }}</td>
                  <td>
                    <div class="tag-container">
                      <span v-for="(tag, tagIndex) in result.data.video_tags" :key="tagIndex" class="video-tag">{{ tag }}</span>
                    </div>
                  </td>
                  <td>{{ result.comment || '-' }}</td>
                </tr>
              </tbody>
            </table>
            
            <!-- 分页控制 -->
            <div class="pagination" v-if="maintenanceData && maintenanceData.maintenance_results && maintenanceData.maintenance_results.length > 0">
              <button @click="prevPage" :disabled="currentPage <= 1">上一页</button>
              <span>{{ currentPage }} / {{ totalPages }}</span>
              <button @click="nextPage" :disabled="currentPage >= totalPages">下一页</button>
            </div>
          </div>
        </div>
      </div>
      
      <!-- API日志记录 -->
      <div v-if="showDetailView" class="api-logs-card">
        <div class="card-header">
          <h3>API请求日志</h3>
          <div class="header-actions">
            <button class="default-btn small-btn" @click="clearApiLogs" :disabled="apiLogs.length === 0">
              清空日志
            </button>
          </div>
        </div>
        <div class="api-logs-content">
          <div v-if="apiLogs.length === 0" class="empty-logs">
            暂无API请求日志
          </div>
          <div v-else class="api-logs-list">
            <div v-for="(log, index) in apiLogs" :key="index" class="api-log-item" :class="{ 'api-log-error': log.isError }">
              <div class="api-log-header">
                <span class="api-log-time">{{ formatTime(log.timestamp) }}</span>
                <span class="api-log-url">{{ log.url }}</span>
                <span class="api-log-method">{{ log.method }}</span>
                <span v-if="log.status" class="api-log-status" :class="{ 'status-error': log.isError }">
                  {{ log.status }}
                </span>
              </div>
              <div class="api-log-body">
                <div class="api-log-section">
                  <div class="api-log-label">请求:</div>
                  <pre class="api-log-content">{{ formatJsonParam(log.request) }}</pre>
                </div>
                <div class="api-log-section">
                  <div class="api-log-label">响应:</div>
                  <pre class="api-log-content">{{ formatJsonParam(log.response) }}</pre>
                </div>
                <div v-if="log.isError" class="api-log-section api-log-error-details">
                  <div class="api-log-label">错误:</div>
                  <pre class="api-log-content">{{ log.error }}</pre>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <!-- 将 MqttDetailMonitor 组件移动到这里 -->
    <MqttDetailMonitor
      v-if="showDetailView"
      :mqtt-connected="mqttConnected"
      :is-subscribed="isSubscribed"
      :subscribed-topics="subscribedTopics"
      :messages="mqttMessages"
      :api-logs="apiLogs"
      :credentials="credentials"
      :current-url="getCurrentUrl()"
      :parsed-url-params="parsedUrlParams"
      :is-loading="isLoading"
      :subscribing="subscribing"
      :applying="applying"
      @subscribe-topic="subscribeTopic"
      @unsubscribe-topic="unsubscribeTopic"
      @clear-messages="clearMqttMessages"
      @clear-api-logs="clearApiLogs"
      @toggle-subscription="toggleSubscription"
      @copy-credentials="copyCredentials"
      @apply-settings="applySettings"
      @subscribe-all="subscribeAllTopics"
      @unsubscribe-all="unsubscribeAllTopics"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue';
import axios from 'axios';
import { ElMessage } from 'element-plus';
import { getTopicStatus } from '@/services/topic-api';
import { initElectronCommunication, mqttCredentials } from '@/services/electron-bridge';
import mqtt from 'mqtt';
import mqttService from '../services/mqtt';
import MqttDetailMonitor from './MqttDetailMonitor.vue';
import TaskStatusBlock from '../components/TaskStatusBlock.vue';
import electronBridge from '../services/electron-bridge';
import '../assets/css/mqttMonitor.css';
import { useRoute } from "vue-router";
import { getMaintenanceResult } from "../services/yanghao-api";

export default {
  name: 'YangHaoMonitor',
  components: {
    MqttDetailMonitor,
    TaskStatusBlock
  },
  setup() {
    // 常量定义
    const AGENT_ID = 'douyin-yanghaozhushou-channel-chrome-extension';
    
    // 基础状态
    const isLoading = ref(false);
    const userId = ref('');
    const taskId = ref('');
    const apiLogs = ref([]);
    
    // MQTT状态
    const mqttClient = ref(null);
    const mqttConnected = ref(false);
    const isSubscribed = ref(false);
    const mqttMessages = ref([]);
    const credentials = ref(null);
    const subscribedTopics = ref([]);
    const subscribing = ref(false);
    const applying = ref(false);
    
    // API配置
    const apiConfig = ref(null);
    
    // 任务信息
    const taskInfo = ref(null);
    const terminalTasks = ref([]);
    const taskConfigData = ref(null);
    const taskCompleted = ref(false);
    
    // 养号结果数据
    const maintenanceData = ref(null);
    
    // 分页相关
    const pageSize = 10;
    const paginatedMaintenanceResults = ref([]);
    const currentPage = ref(1);
    const totalPages = ref(1);
    
    // 为调试按钮准备的点击计数器和时间戳
    const debugClickCount = ref(0);
    const debugLastClickTime = ref(0);
    
    // 展示详情面板的状态
    const showDetailView = ref(false);
    
    // 更新分页数据
    const updatePaginatedResults = () => {
      if (maintenanceData.value && maintenanceData.value.maintenance_results) {
        const start = (currentPage.value - 1) * pageSize;
        const end = start + pageSize;
        paginatedMaintenanceResults.value = maintenanceData.value.maintenance_results.slice(start, end);
      }
    };
    
    const prevPage = () => {
      if (currentPage.value > 1) {
        currentPage.value--;
        updatePaginatedResults();
      }
    };
    
    const nextPage = () => {
      if (currentPage.value < totalPages.value) {
        currentPage.value++;
        updatePaginatedResults();
      }
    };
    
    // 状态处理辅助函数
    const statusOrder = ['queued', 'started', 'running', 'completed'];
    
    // 切换详情面板显示
    const toggleDetailView = () => {
      const now = Date.now();
      
      // 检查是否在3秒内
      if (now - debugLastClickTime.value > 3000) {
        // 超过3秒，重置计数器
        debugClickCount.value = 1;
      } else {
        // 3秒内，增加计数
        debugClickCount.value++;
      }
      
      // 更新最后点击时间
      debugLastClickTime.value = now;
      
      // 只有当点击次数大于5次时才切换显示
      if (debugClickCount.value > 5) {
        showDetailView.value = !showDetailView.value;
        console.log('切换详情面板显示:', showDetailView.value);
        ElMessage.info('调试面板' + (showDetailView.value ? '已显示' : '已隐藏'));
        debugClickCount.value = 0; // 重置计数器
      }
    };
    
    const isStatusActive = (status, currentTerminalStatus) => {
      return currentTerminalStatus === status;
    };
    
    const isStatusCompleted = (status, currentTerminalStatus) => {
      const currentIndex = statusOrder.indexOf(currentTerminalStatus);
      const statusIndex = statusOrder.indexOf(status);
      
      return currentIndex > statusIndex;
    };
    
    // 为多终端获取状态类和图标类的辅助函数
    const getStatusClass = (status) => {
      switch(status) {
        case 'queued': return 'status-queued';
        case 'started': return 'status-started';
        case 'running': return 'status-running';
        case 'completed': return 'status-completed';
        default: return 'status-unknown';
      }
    };
    
    const getStatusIconClass = (status) => {
      switch(status) {
        case 'queued': return 'icon-queued';
        case 'started': return 'icon-started';
        case 'running': return 'icon-running';
        case 'completed': return 'icon-completed';
        default: return 'icon-unknown';
      }
    };
    
    // 格式化消息内容
    const formatMessage = (message) => {
      if (!message) return '';
      
      try {
        // 尝试解析JSON字符串
        const parsed = JSON.parse(message);
        return typeof parsed === 'string' ? parsed : JSON.stringify(parsed);
      } catch (e) {
        // 不是JSON，直接返回
        return message;
      }
    };
    
    // 格式化时间戳
    const formatTime = (timestamp) => {
      const date = new Date(timestamp);
      return date.toLocaleTimeString() + '.' + date.getMilliseconds().toString().padStart(3, '0');
    };
    
    // 格式化时间字符串
    const formatTimeString = (timeStr) => {
      if (!timeStr) return '-';
      
      try {
        const date = new Date(timeStr);
        return date.toLocaleString();
      } catch (e) {
        return timeStr;
      }
    };
    
    // 添加API日志
    const addApiLog = (log) => {
      // 限制日志数量，最多保存50条
      if (apiLogs.value.length >= 50) {
        apiLogs.value.pop();
      }
      apiLogs.value.unshift(log);
    };
    
    // 清空API日志
    const clearApiLogs = () => {
      apiLogs.value = [];
      ElMessage.success('API日志已清空');
    };
    
    // 格式化JSON参数
    const formatJsonParam = (param) => {
      if (!param) return '';
      
      try {
        if (typeof param === 'string') {
          // 尝试解析JSON字符串
          const jsonObj = JSON.parse(param);
          return JSON.stringify(jsonObj, null, 2);
        } else {
          return JSON.stringify(param, null, 2);
        }
      } catch (e) {
        return String(param);
      }
    };
    
    // 格式化配置标签
    const formatConfigLabel = (key) => {
      const labelMap = {
        'like': '点赞',
        'style': '评论风格',
        'follow': '关注',
        'collect': '收藏',
        'category': '分类',
        'workType': '作品类型',
        'charLimit': '字符限制',
        'searchWord': '搜索词',
        'keywordInfo': '关键词信息',
        'commentSuffix': '评论后缀',
        'operationTime': '操作时间',
        'smartKeywords': '智能关键词',
        'commentBlocking': '评论屏蔽',
        'reviewProbability': '审核概率',
        'commentBlockingNum': '评论屏蔽数量',
        'workDouYinPlatform': '抖音平台',
        'customProbabilitiesNum': '自定义概率数',
        'workXiaoHongShuPlatform': '小红书平台'
      };
      
      return labelMap[key] || key;
    };
    
    // 格式化配置值
    const formatConfigValue = (key, value) => {
      if (key === 'like' || key === 'follow' || key === 'collect') {
        return value ? '是' : '否';
      }
      
      return value;
    };
    
    // 根据终端ID获取终端名称
    const getTerminalNameFromId = (terminalId) => {
      if (!terminalId || !credentials.value || !Array.isArray(credentials.value.topicGroups)) {
        return credentials.value?.topicGroups?.[0]?.terminalName || '未知终端';
      }
      
      // 查找匹配的主题组
      const matchingGroup = credentials.value.topicGroups.find(group => {
        const topics = Object.values(group.topics || {});
        return topics.some(topic => topic.includes(terminalId));
      });
      
      // 返回终端名称或默认名称
      return matchingGroup ? matchingGroup.terminalName : (credentials.value?.topicGroups?.[0]?.terminalName || '未知终端');
    };
    
    // 获取URL参数
    const getUrlParams = () => {
      const urlParams = new URLSearchParams(window.location.search);
      const userIdParam = urlParams.get('userId');
      
      if (userIdParam) {
        userId.value = userIdParam;
        console.log('从URL获取userId:', userId.value);
      }
      
      const taskIdParam = urlParams.get('taskId');
      
      if (taskIdParam) {
        taskId.value = taskIdParam;
        console.log('从URL获取taskId:', taskId.value);
      }

      // 获取API配置
      if (!apiConfig.value) {
        try {
          const apiConfigStr = urlParams.get('apiConfig');
          if (apiConfigStr) {
            apiConfig.value = JSON.parse(decodeURIComponent(apiConfigStr));
            console.log('从URL参数中提取到apiConfig:', apiConfig.value);
          }
        } catch (e) {
          console.error('解析URL中的apiConfig失败:', e);
        }
      }
      
      // 获取MQTT凭证
      try {
        const mqttUsername = urlParams.get('mqttUsername');
        const mqttPassword = urlParams.get('mqttPassword');
        const mqttTopicGroupsStr = urlParams.get('mqttTopicGroups');
        
        if (mqttUsername && mqttPassword && mqttTopicGroupsStr) {
          const mqttTopicGroups = JSON.parse(decodeURIComponent(mqttTopicGroupsStr));
          
          credentials.value = {
            username: mqttUsername,
            password: mqttPassword,
            topicGroups: mqttTopicGroups
          };
          
          console.log('从URL获取MQTT凭证:', credentials.value);
          
          // 根据mqttTopicGroups创建状态卡 - 需要在数据加载前初始化
          if (mqttTopicGroups && mqttTopicGroups.length > 0) {
            console.log(`初始化 ${mqttTopicGroups.length} 个终端状态卡`);
            
            // 清空现有状态卡，确保只基于mqttTopicGroups创建状态卡
            terminalTasks.value = [];
            
            // 存储现有终端ID，用于防止重复创建
            const existingTerminalIds = new Set();
            
            // 为每个topicGroup创建一个状态卡
            mqttTopicGroups.forEach(group => {
              if (group.terminalName && group.topics && group.topics.task_reply_topics) {
                const topic = group.topics.task_reply_topics;
                const parts = topic.split('/');
                const terminalId = parts[parts.length - 1];
                
                // 检查是否已存在此终端ID
                if (!existingTerminalIds.has(terminalId)) {
                  existingTerminalIds.add(terminalId);
                  
                  // 添加状态卡
                  terminalTasks.value.push({
                    terminal_id: terminalId,
                    name: group.terminalName, // 使用主题组中的终端名称
                    status: '',
                    message: '等待任务开始',
                    start_time: new Date().toISOString(),
                    update_time: new Date().toISOString(),
                    meta: {},
                    task_id: taskId.value || '',
                  });
                  
                  console.log(`创建终端状态卡: ${group.terminalName}, ID: ${terminalId}`);
                } else {
                  console.log(`终端ID ${terminalId} 已存在，跳过创建`);
                }
              }
            });
          }
        }
      } catch (e) {
        console.error('解析URL中的MQTT凭证失败:', e);
      }
      
      // 获取自动订阅标志
      const autoSubscribeReplyTopics = urlParams.get('autoSubscribeReplyTopics') === 'true';
      console.log('自动订阅回复主题:', autoSubscribeReplyTopics);
      
      return {
        userId: userIdParam,
        taskId: taskIdParam,
        autoSubscribeReplyTopics
      };
    };
    
    // MQTT初始化
    const initMqtt = (autoSubscribe = false) => {
      console.log('初始化MQTT, 自动订阅:', autoSubscribe);
      
      // 先创建终端状态卡片 - 基于MQTT凭证中的topicGroups
      if (credentials.value && credentials.value.topicGroups && credentials.value.topicGroups.length > 0) {
        console.log(`基于MQTT凭证初始化 ${credentials.value.topicGroups.length} 个终端状态卡`);
        
        // 注意：首次调用不清空状态卡片，而是保留并更新
        // 存储现有终端ID，用于防止重复创建
        const existingTerminalIds = new Set(terminalTasks.value.map(t => t.terminal_id));
        
        // 为每个topicGroup创建或更新一个状态卡
        credentials.value.topicGroups.forEach(group => {
          if (group.terminalName && group.topics && group.topics.task_reply_topics) {
            const topic = group.topics.task_reply_topics;
            const parts = topic.split('/');
            const terminalId = parts[parts.length - 1];
            
            // 检查是否已存在此终端ID
            const existingTerminal = terminalTasks.value.find(t => t.terminal_id === terminalId);
            
            if (existingTerminal) {
              // 更新现有卡片的基本信息但保留状态
              console.log(`更新现有终端状态卡: ${group.terminalName}, ID: ${terminalId}`);
              existingTerminal.name = group.terminalName;
              // 保留status、message等状态字段
            } else {
              // 创建新的状态卡
              console.log(`创建终端状态卡: ${group.terminalName}, ID: ${terminalId}`);
              terminalTasks.value.push({
                terminal_id: terminalId,
                name: group.terminalName,
                status: '',
                message: '等待任务开始',
                start_time: new Date().toISOString(),
                update_time: new Date().toISOString(),
                meta: {},
                task_id: taskId.value || '',
                topic: topic // 保存完整topic用于后续匹配
              });
            }
          }
        });
      }
      
      // 连接MQTT服务器
      connectMqtt();
      
      // 如果自动订阅，则订阅主题
      if (autoSubscribe && mqttConnected.value) {
        subscribeToTopics();
      }
    };
    
    // 连接MQTT服务器
    const connectMqtt = () => {
      if (!credentials.value || !credentials.value.username || !credentials.value.password) {
        console.error('缺少MQTT连接凭证');
        return;
      }
      
      // 断开之前的连接
      disconnectMqtt();
      
      try {
        console.log('正在连接MQTT服务器...');
        
        // 使用MQTT服务类连接，而不是直接使用mqtt.connect
        mqttService.connect(credentials.value)
          .then(() => {
            console.log('MQTT连接成功');
            mqttConnected.value = mqttService.connected.value;
            
            // 监听连接状态变化
            const unwatch = watch(() => mqttService.connected.value, (newValue) => {
              mqttConnected.value = newValue;
            });
            
            // 自动订阅主题
            if (mqttConnected.value) {
              subscribeToTopics();
            }
          })
          .catch(error => {
            console.error('MQTT连接失败:', error);
            ElMessage.error(`MQTT连接失败: ${error.message}`);
          });
      } catch (error) {
        console.error('MQTT连接初始化失败:', error);
        ElMessage.error(`MQTT连接初始化失败: ${error.message}`);
      }
    };
    
    // 断开MQTT连接
    const disconnectMqtt = () => {
      if (mqttConnected.value) {
        console.log('断开MQTT连接');
        mqttService.disconnect();
        mqttConnected.value = false;
        isSubscribed.value = false;
      }
    };
    
    // 订阅MQTT主题
    const subscribeToTopics = () => {
      if (!mqttConnected.value || !credentials.value || !credentials.value.topicGroups) {
        return;
      }
      
      console.log('正在订阅主题组...');
      
      // 获取所有主题组
      const topicGroups = credentials.value.topicGroups || [];
      
      // 为每个主题组订阅task_reply_topics
      topicGroups.forEach(group => {
        if (group.topics && group.topics.task_reply_topics) {
          const topic = group.topics.task_reply_topics;
          
          // 使用MQTT服务订阅主题
          mqttService.subscribe(topic, handleMqttMessage)
            .then(() => {
              console.log(`成功订阅主题: ${topic}`);
              isSubscribed.value = true;
              
              // 添加到已订阅主题列表
              if (!subscribedTopics.value.includes(topic)) {
                subscribedTopics.value.push(topic);
              }
            })
            .catch(error => {
              console.error(`订阅主题失败: ${topic}`, error);
              ElMessage.error(`订阅主题失败: ${error.message}`);
            });
        }
      });
    };
    
    // 处理MQTT消息
    const handleMqttMessage = (message, topic) => {
      console.log('收到MQTT消息:', topic, message);
      
      // 添加消息到列表
      mqttMessages.value.unshift({
        content: message,
        topic: topic,
        timestamp: new Date()
      });
      
      // 限制消息列表大小
      if (mqttMessages.value.length > 100) {
        mqttMessages.value.pop();
      }
      
      // 检查是否任务状态相关主题(task_reply_topics匹配)
      const isStatusTopic = topic.includes('reply');
      
      if (isStatusTopic) {
        // 处理任务状态消息
        handleTaskStatusMessage(message, topic);
      }
    };
    
    // 处理任务状态消息
    const handleTaskStatusMessage = (message, topic) => {
      console.log('处理任务状态消息:', topic, message);
      
      // 从topic提取终端ID
      const parts = topic.split('/');
      const terminalId = parts[parts.length - 1];
      
      if (!terminalId) {
        console.warn('无法从topic提取终端ID:', topic);
        return;
      }
      
      // 在terminalTasks中查找对应的卡片
      const terminal = terminalTasks.value.find(t => t.terminal_id === terminalId);
      
      if (terminal) {
        console.log(`找到对应的终端状态卡片: ${terminal.name} (${terminalId})`);
        
        // 记录之前的完成状态
        const wasCompletedBefore = terminal.status === 'completed';
        
        // 更新终端状态卡片
        if (message.status) {
          terminal.status = message.status;
        }
        if (message.message) {
          terminal.message = message.message;
        }
        terminal.update_time = message.updated_at || new Date().toISOString();
        terminal.meta = message.meta || terminal.meta;
        
        // 检查是否状态变为completed
        if (message.status === 'completed' && !wasCompletedBefore) {
          console.log('MQTT消息显示任务已完成，获取养号结果数据');
          taskCompleted.value = true;
          
          // 获取养号结果数据 - 替换fetchClientData为fetchMaintenanceInfo
          fetchMaintenanceInfo();
        }
      } else {
        console.warn(`无法找到对应的终端状态卡片: ${terminalId}`);
        // 不创建新卡片，只记录警告日志
      }
    };
    
    // 处理主题状态更新 (保留但修改为调用handleTaskStatusMessage)
    const processTopicStatusUpdate = (topic, message) => {
      console.log('处理主题状态更新:', topic, message);
      
      // 调用统一的任务状态处理方法
      handleTaskStatusMessage(message, topic);
    };
    
    // 获取任务状态 - 通过topic-api
    const fetchTaskStatus = async () => {
      if (!taskId.value) {
        ElMessage.warning('缺少任务ID参数');
        return;
      }
      
      isLoading.value = true;
      
      try {
        // 准备API日志
        addApiLog({
          url: `/api/topic-statuses?task_id=${taskId.value}`,
          method: 'GET',
          request: null,
          timestamp: new Date(),
          status: '请求中...'
        });
        
        // 使用topic-api获取任务状态 - 返回的是状态数组
        const statusList = await getTopicStatus(taskId.value);
        
        // 添加API响应日志
        addApiLog({
          url: `/api/topic-statuses?task_id=${taskId.value}`,
          method: 'GET',
          request: null,
          response: { statuses: statusList },
          timestamp: new Date(),
          status: 200,
          isError: false
        });
        
        console.log('从API获取到任务状态列表:', statusList);
        
        if (statusList && statusList.length > 0) {
          console.log(`处理 ${statusList.length} 个状态记录`);
          
          // 输出诊断信息，帮助问题排查
          console.log('现有终端状态卡详情:', JSON.stringify(terminalTasks.value));
          
          // 过滤出主要状态（不包含特定子路径的topic）并按终端ID进行分组
          const terminalStatusMap = new Map();
          
          // 遍历状态列表，为每个终端只保留最新的一条状态记录
          statusList.forEach(status => {
            if (!status.topic_path) return;
            
            // 检查是否是主要状态topic_path
            const isMainStatus = !status.topic_path.includes('/status') && 
                   !status.topic_path.includes('/run_logs') &&
                   !status.topic_path.includes('/heart_beat') &&
                   !status.topic_path.includes('/report');
            
            if (isMainStatus) {
              // 提取终端ID
              const parts = status.topic_path.split('/');
              const terminalId = parts[parts.length - 1];
              
              // 检查Map中是否已存在此终端ID的状态，或者当前状态是否更新
              const existingStatus = terminalStatusMap.get(terminalId);
              if (!existingStatus || (status.updated_at && new Date(status.updated_at) > new Date(existingStatus.updated_at))) {
                terminalStatusMap.set(terminalId, status);
              }
            }
          });
          
          console.log(`过滤后得到 ${terminalStatusMap.size} 个终端最新状态`);
          
          // 遍历终端状态Map，更新终端状态卡片
          for (const [terminalId, status] of terminalStatusMap.entries()) {
            console.log(`处理终端 ${terminalId} 的状态:`, status);
            
            // 查找终端状态卡片 - 双重匹配策略
            let terminal = terminalTasks.value.find(t => t.terminal_id === terminalId);
            
            // 如果通过ID未找到，尝试通过topic_path匹配
            if (!terminal) {
              console.log(`通过ID ${terminalId} 未找到终端卡片，尝试通过topic匹配`);
              terminal = terminalTasks.value.find(t => t.topic && status.topic_path.includes(t.topic));
              
              if (terminal) {
                console.log(`通过topic匹配到终端卡片: ${terminal.name}`);
              }
            }
            
            if (terminal) {
              // 记录旧状态，输出详细状态变更日志
              const oldStatus = terminal.status;
              console.log(`更新终端 ${terminal.name} (${terminalId}) 状态: ${oldStatus} -> ${status.status}`);
              
              // 更新终端状态卡片
              terminal.status = status.status || terminal.status;
              terminal.message = status.message || terminal.message;
              terminal.update_time = status.updated_at || terminal.update_time;
              terminal.meta = status.meta || terminal.meta;
              
              // 如果状态为completed且之前未完成，获取养号结果数据
              if (status.status === 'completed' && !taskCompleted.value) {
                console.log('API返回任务状态已完成，标记为completed并获取养号结果');
                taskCompleted.value = true;
                fetchMaintenanceInfo(); // 替换fetchClientData为fetchMaintenanceInfo
              }
            } else {
              // 输出详细的匹配失败信息
              console.warn(`未找到对应的终端状态卡片: ID=${terminalId}, topic_path=${status.topic_path}`);
              console.log('现有终端状态卡:', terminalTasks.value.map(t => ({id: t.terminal_id, name: t.name, topic: t.topic})));
              
              // 尝试从topic_groups中获取终端名称
              let terminalName = '未知终端';
              if (credentials.value && credentials.value.topicGroups) {
                const matchingGroup = credentials.value.topicGroups.find(group => {
                  if (!group.topics) return false;
                  return Object.values(group.topics).some(topic => 
                    typeof topic === 'string' && topic.includes(terminalId)
                  );
                });
                
                if (matchingGroup) {
                  terminalName = matchingGroup.terminalName;
                  console.log(`找到终端 ${terminalId} 对应的名称: ${terminalName}`);
                }
              }
              
              // 创建新的终端状态卡片
              console.log(`为API返回的终端创建新状态卡: ${terminalId}, 名称: ${terminalName}`);
              terminalTasks.value.push({
                terminal_id: terminalId,
                name: terminalName,
                status: status.status || '',
                message: status.message || '任务已开始',
                start_time: status.start_time || status.updated_at || new Date().toISOString(),
                update_time: status.updated_at || new Date().toISOString(),
                meta: status.meta || {},
                task_id: status.task_id || taskId.value || '',
                topic: status.topic_path
              });
            }
          }
          
          ElMessage.success('任务状态获取成功');
        } else {
          console.log('API未返回任何状态记录');
        }
      } catch (error) {
        console.error('获取任务状态失败:', error);
        
        // 改进错误处理，检查是否为404错误（状态不存在）
        const is404Error = error.status === 404 || 
                          (error.response && error.response.status === 404) ||
                          (error.data && error.data.detail && error.data.detail.includes('未找到'));
        
        if (is404Error) {
          console.log('未找到任务状态记录，使用现有终端状态');
          // 不显示错误信息，静默处理
          // 已经根据mqttTopicGroups创建了初始状态卡，所以可以继续使用
        } else {
          // 其他错误才显示提示
          ElMessage.error('获取任务状态失败');
        }
        
        // 添加错误日志
        addApiLog({
          url: `/api/topic-statuses?task_id=${taskId.value}`,
          method: 'GET',
          request: null,
          response: null,
          error: error.message || error.toString(),
          timestamp: new Date(),
          isError: true,
          status: error.response?.status || error.status || '请求失败'
        });
      } finally {
        isLoading.value = false;
      }
    };
    
    // 当任务完成时，获取养号任务结果数据
    const fetchMaintenanceInfo = async () => {
      if (!taskId.value || !apiConfig.value || !apiConfig.value.baseUrl || !apiConfig.value.maintenancePath) {
        console.log('缺少获取养号结果所需的参数:', {
          taskId: taskId.value,
          apiConfig: apiConfig.value
        });
        return;
      }
      
      try {
        const requestUrl = `${apiConfig.value.baseUrl}${apiConfig.value.maintenancePath}`;
        
        console.log('开始获取养号结果数据, taskId:', taskId.value);
        
        // 添加API请求日志
        addApiLog({
          url: requestUrl,
          method: 'POST',
          request: { task_id: taskId.value },
          timestamp: new Date(),
          status: '请求中...'
        });
        
        // 使用getMaintenanceResult函数获取结果数据
        const response = await getMaintenanceResult(taskId.value, apiConfig.value);
        
        // 添加API响应日志
        addApiLog({
          url: requestUrl,
          method: 'POST',
          request: { task_id: taskId.value },
          response: response,
          timestamp: new Date(),
          status: 200,
          isError: false
        });
        
        if (response && response.success) {
          console.log('获取到养号结果数据:', response.data);
          // 保存养号结果数据
          maintenanceData.value = response.data;
          ElMessage.success('养号结果数据获取成功');
          
          // 更新分页数据
          if (response.data.maintenance_results && response.data.maintenance_results.length > 0) {
            // 重置到第一页
            currentPage.value = 1;
            // 计算总页数
            totalPages.value = Math.ceil(response.data.maintenance_results.length / pageSize);
            // 更新当前页数据
            updatePaginatedResults();
          }
        } else {
          console.error('获取养号结果失败:', response.error);
          ElMessage.error(`获取养号结果失败: ${response.error || '未知错误'}`);
        }
      } catch (error) {
        console.error('获取养号结果失败:', error);
        ElMessage.error('获取养号结果失败');
        
        // 添加错误日志
        addApiLog({
          url: `${apiConfig.value.baseUrl}${apiConfig.value.maintenancePath}`,
          method: 'POST',
          request: { task_id: taskId.value },
          response: null,
          error: error.message || error.toString(),
          timestamp: new Date(),
          isError: true,
          status: error.response?.status || '请求失败'
        });
      }
    };
    
    // 计算养号操作统计
    const calculateTotalStats = (type) => {
      if (!maintenanceData.value || !maintenanceData.value.maintenance_results) {
        return 0;
      }
      
      return maintenanceData.value.maintenance_results.reduce((total, result) => {
        // 检查评论类型，如果有内容则加1
        if (type === 'comment' && result.comment) {
          return total + 1;
        }
        // 其他类型从data中获取
        return total + (result.data[type] || 0);
      }, 0);
    };
    
    // 刷新任务状态
    const refreshTaskStatus = () => {
      fetchTaskStatus();
    };
    
    // 获取当前URL（安全方法）
    const getCurrentUrl = () => {
      try {
        return window?.location?.href || '';
      } catch (e) {
        console.error('获取当前URL失败:', e);
        return '';
      }
    };
    
    // 解析URL参数
    const parsedUrlParams = computed(() => {
      try {
        const url = new URL(getCurrentUrl());
        const params = {};
        
        // 获取所有URL参数
        for (const [key, value] of url.searchParams.entries()) {
          // 尝试解析JSON格式的参数
          try {
            if (value.startsWith('{') || value.startsWith('[')) {
              params[key] = JSON.parse(decodeURIComponent(value));
            } else {
              params[key] = value;
            }
          } catch (e) {
            params[key] = value;
          }
        }
        
        return params;
      } catch (error) {
        console.error('解析URL参数失败:', error);
        return null;
      }
    });
    
    // 监听任务完成状态，当任务完成时获取养号结果
    watch(taskCompleted, (newValue, oldValue) => {
      if (newValue && !oldValue) {
        console.log('任务已完成，获取养号结果');
        fetchMaintenanceInfo();
      }
    });
    
    // 监听养号结果数据变化，更新分页数据
    watch(() => maintenanceData.value?.maintenance_results, (newResults) => {
      if (newResults && newResults.length > 0) {
        // 重置到第一页
        currentPage.value = 1;
        // 计算总页数
        totalPages.value = Math.ceil(newResults.length / pageSize);
        // 更新当前页数据
        updatePaginatedResults();
      } else {
        // 清空分页数据
        paginatedMaintenanceResults.value = [];
        totalPages.value = 1;
      }
    }, { immediate: true });
    
    // 监听当前页变化，更新分页数据
    watch(currentPage, () => {
      updatePaginatedResults();
    });
    
    // 当组件挂载时初始化
    onMounted(() => {
      console.log('YangHaoMonitor组件已挂载');
      
      // 初始化Electron通信
      initElectronCommunication();
      
      // 获取URL参数
      const params = getUrlParams();
      
      // 初始化MQTT连接和订阅 - 确保先初始化MQTT相关功能
      initMqtt(params.autoSubscribeReplyTopics);
      
      // 延迟2秒执行API状态获取，确保在MQTT初始化完成后
      setTimeout(() => {
      // 获取任务状态
        if (taskId.value) {
          console.log('延迟执行API状态获取, taskId:', taskId.value);
      fetchTaskStatus();
        }
      }, 2000);
      
      // 设置定时刷新，每30秒刷新一次
      const refreshInterval = setInterval(() => {
        console.log('定时刷新任务状态');
        fetchTaskStatus();
      }, 30000);
      
      // 在组件卸载时清除定时器和断开连接
      onBeforeUnmount(() => {
        clearInterval(refreshInterval);
        disconnectMqtt();
      });
    });
    
    // 监听任务ID变化，当任务ID变化时重新获取状态
    watch(taskId, (newTaskId, oldTaskId) => {
      if (newTaskId && newTaskId !== oldTaskId) {
        console.log('任务ID变化，重新获取状态:', newTaskId);
        fetchTaskStatus();
      }
    });
    
    // 监听MQTT凭证变化
    watch(mqttCredentials, (newCredentials) => {
      if (newCredentials && !credentials.value) {
        credentials.value = newCredentials;
        console.log('从Electron获取MQTT凭证:', credentials.value);
        
        // 重新连接MQTT
        connectMqtt();
      }
    });
    
    // 清空MQTT消息
    const clearMqttMessages = () => {
      mqttMessages.value = [];
      console.log('MQTT消息已清空');
    };
    
    // 订阅主题
    const subscribeTopic = async (topic) => {
      try {
        if (mqttConnected.value) {
          if (subscribedTopics.value.includes(topic)) {
            console.log(`主题 ${topic} 已订阅，跳过`);
            return;
          }
          
          await mqttService.subscribe(topic, handleMqttMessage);
          subscribedTopics.value.push(topic);
          console.log('已订阅主题:', topic);
        }
      } catch (error) {
        console.error('订阅主题失败:', error);
      }
    };
    
    // 取消订阅主题
    const unsubscribeTopic = (topic) => {
      try {
        if (mqttConnected.value) {
          mqttService.unsubscribe(topic);
          const index = subscribedTopics.value.indexOf(topic);
          if (index !== -1) {
            subscribedTopics.value.splice(index, 1);
          }
          console.log('已取消订阅主题:', topic);
        }
      } catch (error) {
        console.error('取消订阅主题失败:', error);
      }
    };
    
    // 切换订阅状态
    const toggleSubscription = () => {
      if (isSubscribed.value) {
        unsubscribeAllTopics();
      } else {
        subscribeAllTopics();
      }
      isSubscribed.value = !isSubscribed.value;
    };
    
    // 订阅所有主题
    const subscribeAllTopics = async () => {
      if (!credentials.value || !credentials.value.topicGroups) {
        console.log('没有可用的主题组');
        return;
      }
      
      try {
        const topicsToSubscribe = [];
        for (const group of credentials.value.topicGroups) {
          if (group.topics) {
            for (const [key, topic] of Object.entries(group.topics)) {
              if (!subscribedTopics.value.includes(topic)) {
                topicsToSubscribe.push(topic);
              }
            }
          }
        }
        
        console.log(`准备订阅 ${topicsToSubscribe.length} 个主题:`, topicsToSubscribe);
        
        for (const topic of topicsToSubscribe) {
          await subscribeTopic(topic);
        }
        
        isSubscribed.value = true;
      } catch (error) {
        console.error('订阅所有主题失败:', error);
      }
    };
    
    // 取消订阅所有主题
    const unsubscribeAllTopics = () => {
      try {
        for (const topic of subscribedTopics.value) {
          mqttService.unsubscribe(topic);
        }
        subscribedTopics.value = [];
        isSubscribed.value = false;
        console.log('已取消订阅所有主题');
      } catch (error) {
        console.error('取消订阅所有主题失败:', error);
      }
    };
    
    // 复制凭证
    const copyCredentials = () => {
      if (!credentials.value) return;
      
      const text = JSON.stringify(credentials.value, null, 2);
      navigator.clipboard.writeText(text)
        .then(() => {
          ElMessage.success('凭证已复制到剪贴板');
        })
        .catch(err => {
          console.error('复制凭证失败:', err);
          ElMessage.error('复制凭证失败');
        });
    };
    
    // 应用设置
    const applySettings = (settings) => {
      try {
        // 更新凭证
        credentials.value = {
          ...credentials.value,
          username: settings.username,
          password: settings.password
        };
        
        // 重新连接MQTT
        mqttService.disconnect();
        mqttConnected.value = false;
        
        // 连接MQTT
        mqttService.connect(credentials.value)
          .then(() => {
            mqttConnected.value = true;
            ElMessage.success('设置已应用并重新连接');
          })
          .catch(error => {
            console.error('MQTT重新连接失败:', error);
            ElMessage.error('MQTT重新连接失败');
          });
      } catch (error) {
        console.error('应用设置失败:', error);
        ElMessage.error('应用设置失败');
      }
    };
    
    // 将terminalTasks转换为TaskStatusBlock需要的格式
    const formattedTerminalStatus = computed(() => {
      if (!terminalTasks.value || terminalTasks.value.length === 0) {
        return [];
      }
      
      return terminalTasks.value.map(task => {
        // 确保有一个有效的terminal_id
        const terminalId = task.terminal_id || `unknown_${Date.now()}_${Math.random().toString(16).substr(2, 8)}`;
        
        return {
          id: terminalId, // 明确设置ID，用于data-terminal-id属性
          name: task.name || '未知终端',
          currentStatus: task.status || '',
          latestMessage: task.message || '暂无消息',
          lastUpdateTime: formatTimeString(task.update_time) || '-',
          taskCompleted: task.status === 'completed',
          executeId: task.meta?.executeId || '',
          taskId: task.task_id || taskId.value || '',
          userData: {
            name: task.name || '未知终端',
            uniqueId: `终端ID：${terminalId.substring(0, 8) || ''}`
          }
        };
      });
    });
    
    return {
      isLoading,
      mqttConnected,
      isSubscribed,
      taskInfo,
      terminalTasks,
      taskConfigData,
      taskCompleted,
      maintenanceData,
      apiLogs,
      subscribing,
      applying,
      isStatusActive,
      isStatusCompleted,
      getStatusClass,
      getStatusIconClass,
      formatMessage,
      formatTime,
      formatTimeString,
      formatJsonParam,
      formatConfigLabel,
      formatConfigValue,
      refreshTaskStatus,
      clearApiLogs,
      getCurrentUrl,
      calculateTotalStats,
      toggleDetailView,
      getTerminalNameFromId,
      paginatedMaintenanceResults,
      currentPage,
      totalPages,
      prevPage,
      nextPage,
      clearMqttMessages,
      subscribeTopic,
      unsubscribeTopic,
      toggleSubscription,
      subscribeAllTopics,
      unsubscribeAllTopics,
      copyCredentials,
      applySettings,
      handleMqttMessage,
      parsedUrlParams,
      mqttMessages,
      subscribedTopics,
      formattedTerminalStatus,
      initMqtt,
      handleTaskStatusMessage,
      showDetailView
    };
  }
};
</script>

<style>
@import '@/assets/css/mqttMonitor.css';

/* 特定于养号助手的样式 */
.refresh-btn {
  background-color: #409EFF;
  color: white;
  border: none;
  border-radius: 4px;
  padding: 6px 12px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 6px;
  transition: background-color 0.3s;
}

.refresh-btn:hover {
  background-color: #66b1ff;
}

.refresh-btn:disabled {
  background-color: #a0cfff;
  cursor: not-allowed;
}

.header-actions {
  display: flex;
  align-items: center;
}

/* 状态卡片更新样式 - 确保样式隔离，每个卡片独立 */
.status-card {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  transition: all 0.3s ease;
  border-left: 5px solid transparent;
}

/* 使用data-terminal-id属性选择器确保终端状态卡片样式独立 */
.status-card[data-terminal-id] {
  border-left: 5px solid transparent;
}

.status-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 6px 15px rgba(0, 0, 0, 0.1);
}

/* 应用特定状态样式到具体卡片，避免相互影响 */
.status-card.status-completed {
  border-left-color: #67c23a;
}

.status-card.status-running {
  border-left-color: #409eff;
}

.status-card.status-started {
  border-left-color: #e6a23c;
}

.status-card.status-queued {
  border-left-color: #909399;
}

/* 确保终端状态组件内的样式隔离 */
.task-status-block .status-card .progress-steps {
  position: relative;
  display: flex;
  justify-content: space-between;
  margin-top: 15px;
}

.task-status-block .status-card .progress-steps::before {
  content: '';
  position: absolute;
  left: 24px;
  right: 24px;
  height: 2px;
  background-color: #e4e7ed;
  z-index: 1;
}

.task-status-block .status-card .progress-step {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
}

.task-status-block .status-card .step-indicator {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background-color: #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 8px;
  transition: background-color 0.3s;
}

.task-status-block .status-card .step-label {
  font-size: 12px;
  color: #909399;
  text-align: center;
  transition: color 0.3s;
}

.task-status-block .status-card .progress-step.active .step-indicator {
  background-color: #409eff;
  box-shadow: 0 0 0 4px rgba(64, 158, 255, 0.2);
}

.task-status-block .status-card .progress-step.active .step-label {
  color: #409eff;
  font-weight: 500;
}

.task-status-block .status-card .progress-step.completed .step-indicator {
  background-color: #67c23a;
}

.task-status-block .status-card .progress-step.completed .step-label {
  color: #67c23a;
}

/* 养号结果数据样式优化 */
.maintenance-data-section {
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  margin-bottom: 24px;
  padding: 0;
}

.section-header h3 {
  font-size: 16px;
  color: #303133;
  margin: 0;
  padding: 15px;
  border-bottom: 1px solid #f0f0f0;
  background-color: #f9f9f9;
  border-radius: 8px 8px 0 0;
}

.maintenance-stats, .maintenance-details {
  margin-bottom: 0;
  border-top: 1px solid #f0f0f0;
}

.stats-header, .details-header {
  font-weight: bold;
  font-size: 14px;
  margin: 0;
  padding: 12px 15px;
  border-bottom: 1px solid #f0f0f0;
  color: #333;
  background-color: #f9f9f9;
}

/* 统计卡片 - 扁平简洁设计 */
.stats-cards {
  display: flex;
  flex-wrap: wrap;
  padding: 15px;
  gap: 20px;
  justify-content: flex-start;
  background-color: #fff;
}

.stat-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 5px;
  min-width: 80px;
}

.stat-circle {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 22px;
  font-weight: bold;
  color: #fff;
}

.stat-label {
  font-size: 14px;
  color: #606266;
}

/* 统计圆圈颜色 */
.view-circle { background-color: #67c23a; }
.like-circle { background-color: #f56c6c; }
.comment-circle { background-color: #e6a23c; }
.follow-circle { background-color: #409eff; }
.favorite-circle { background-color: #909399; }

/* 表格样式优化 */
.details-table {
  overflow-x: auto;
  background-color: #fff;
}

.details-table table {
  width: 100%;
  border-collapse: collapse;
}

.details-table th, .details-table td {
  padding: 12px 8px;
  text-align: left;
  border-bottom: 1px solid #f0f0f0;
}

.details-table th {
  background-color: #f9f9f9;
  color: #606266;
  font-weight: 500;
  font-size: 14px;
}

.details-table tbody tr:hover {
  background-color: #f5f7fa;
}

.operation-types {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.operation-badge {
  padding: 2px 6px;
  border-radius: 2px;
  font-size: 12px;
  color: white;
}

.operation-badge.view { background-color: #67c23a; }
.operation-badge.like { background-color: #f56c6c; }
.operation-badge.comment { background-color: #e6a23c; }
.operation-badge.follow { background-color: #409eff; }
.operation-badge.favorite { background-color: #909399; }

.tag-container {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.video-tag {
  background-color: #f0f2f5;
  color: #909399;
  padding: 2px 6px;
  border-radius: 2px;
  font-size: 12px;
}

.title-cell {
  max-width: 300px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 12px;
  background-color: #fff;
  border-top: 1px solid #f0f0f0;
}

.pagination button {
  background-color: #f0f2f5;
  color: #606266;
  border: none;
  border-radius: 2px;
  padding: 6px 12px;
  cursor: pointer;
  margin: 0 8px;
  font-size: 13px;
  transition: background-color 0.3s;
}

.pagination button:hover:not(:disabled) {
  background-color: #e6e8eb;
}

.pagination button:disabled {
  background-color: #f7f8fa;
  color: #c0c4cc;
  cursor: not-allowed;
}

.pagination span {
  font-size: 13px;
  color: #606266;
}
/* 
/* 进度条样式优化 */
.progress-steps {
  display: flex;
  justify-content: space-between;
  margin-top: 15px;
  position: relative;
} */

.progress-steps::before {
  content: '';
  position: absolute;
  left: 24px;
  right: 24px;
  height: 2px;
  background-color: #e4e7ed;
  z-index: 1;
}

.progress-step {
  position: relative;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
}

.step-indicator {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background-color: #e4e7ed;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 8px;
  transition: background-color 0.3s;
}

.step-label {
  font-size: 12px;
  color: #909399;
  text-align: center;
  transition: color 0.3s;
}

.progress-step.active .step-indicator {
  background-color: #409eff;
  box-shadow: 0 0 0 4px rgba(64, 158, 255, 0.2);
}

.progress-step.active .step-label {
  color: #409eff;
  font-weight: 500;
}

.progress-step.completed .step-indicator {
  background-color: #67c23a;
}

.progress-step.completed .step-label {
  color: #67c23a;
}

/* 添加调试面板样式 */
.debug-panel-container {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 1000;
  background-color: rgba(255, 255, 255, 0.95);
  overflow: auto;
  padding: 20px;
  box-shadow: 0 0 10px rgba(0, 0, 0, 0.2);
}

/* 隐藏调试按钮样式 */
.hidden-debug-btn {
  width: 30px;
  height: 30px;
  background: transparent;
  border: none;
  cursor: pointer;
  opacity: 0.2;
  transition: opacity 0.3s;
  margin-left: auto;
}

.hidden-debug-btn:hover {
  opacity: 0.5;
}

.debug-icon {
  display: block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background-color: #ccc;
  margin: 0 auto;
}

/* MQTT状态指示器样式 */
.mqtt-status {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 10px;
}

.status-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  margin-right: 4px;
}

.status-dot.connected {
  background-color: #67C23A;
  box-shadow: 0 0 5px rgba(103, 194, 58, 0.6);
}

.status-dot.disconnected {
  background-color: #F56C6C;
  box-shadow: 0 0 5px rgba(245, 108, 108, 0.6);
}
</style> 