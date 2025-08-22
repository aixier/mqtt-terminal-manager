<template>
  <div class="mqtt-dashboard-container">
    <!-- 任务状态仪表板 -->
    <div class="task-dashboard">
      <!-- 添加仪表板头部和MQTT连接状态 -->
      <div class="dashboard-header">
        <!-- <div class="status-group">
          <span class="status-label">MQTT状态:</span>
          <span class="status-badge" :class="{ 'status-connected': mqttConnected, 'status-disconnected': !mqttConnected }">
            {{ mqttConnected ? '已连接' : '未连接' }}
          </span>
        </div> -->
      </div>
      
      <!-- 使用TaskStatusBlock组件显示任务状态 -->
      <TaskStatusBlock 
        :terminal-status="formattedTerminalStatus"
        :credentials="credentials"
        title="抖音发布任务状态"
      />
      
      <!-- 发布任务列表 -->
      <div v-if="publishTasks.length > 0" class="publish-tasks-section">
        <div class="section-header">
          <h3>抖音发布任务</h3>
          <div v-if="summary" class="summary-stats">
            <span class="stat-item">总任务: {{ summary.total || 0 }}</span>
            <span class="stat-item">完成: {{ summary.completed || 0 }}</span>
            <span class="stat-item">运行中: {{ summary.running || 0 }}</span>
            <span class="stat-item">队列中: {{ summary.queued || 0 }}</span>
          </div>
        </div>
        <div class="publish-tasks-list">
          <div v-for="task in publishTasks" :key="task.task_id" class="publish-task-card">
            <div class="task-header">
              <div class="task-id">
                <strong>任务ID:</strong> {{ task.task_id }}
                <span class="task-status-badge" :class="getStatusTagType(task.status)">{{ task.statusText }}</span>
              </div>
              <div class="task-times">
                <div class="task-time">
                  <i class="fa fa-clock-o"></i>
                  <span>开始: {{ task.formattedStartTime }}</span>
                </div>
                <div class="task-time" v-if="task.completed_time">
                  <i class="fa fa-check-circle"></i>
                  <span>完成: {{ task.formattedCompletedTime }}</span>
                </div>
              </div>
            </div>
            
            <div class="task-content">
              <div class="task-meta">
                <div class="meta-item" v-if="task.title">
                  <strong>标题:</strong> {{ task.title }}
                </div>
                <div class="meta-item" v-if="task.description">
                  <strong>描述:</strong> {{ task.description }}
                </div>
                <div class="meta-item" v-if="task.task_config && task.task_config.data">
                  <strong>任务配置:</strong> {{ JSON.stringify(task.task_config.data) }}
                </div>
                <div class="meta-item" v-if="hasVideoLink(task.task_id)">
                  <strong>视频链接:</strong>
                  <a :href="getVideoLink(task.task_id)" target="_blank" class="video-link">
                    {{ getVideoLink(task.task_id) }}
                  </a>
                </div>
              </div>
              
              <div class="task-actions">
                <button class="default-btn" @click="toggleTerminalTasks(task.task_id)">
                  {{ isTerminalTasksVisible(task.task_id) ? '隐藏终端任务' : '显示终端任务' }}
                </button>
                <button class="default-btn" v-if="hasVideoLink(task.task_id)" @click="openVideoLink(getVideoLink(task.task_id))">
                  打开视频
                </button>
              </div>
            </div>
            
            <!-- 终端任务列表 -->
            <div class="terminal-tasks-container" v-if="isTerminalTasksVisible(task.task_id)">
              <div v-for="terminalTask in getTaskTerminalTasks(task.task_id)" :key="terminalTask.execute_id" class="terminal-task-card">
                <div class="terminal-task-header">
                  <div class="terminal-name">{{ terminalTask.terminal_id?.substring(0, 8) }}</div>
                  <div class="terminal-status">
                    <span class="terminal-status-badge" :class="getStatusTagType(terminalTask.status)">
                      {{ terminalTask.statusText }}
                    </span>
                  </div>
                </div>
                
                <div class="terminal-task-content">
                  <div class="terminal-task-meta">
                    <div v-for="(value, key) in terminalTask.parsedMeta" :key="key" class="meta-item" v-if="shouldShowMetadata(key)">
                      <strong>{{ formatMetadataKey(key) }}:</strong>
                      <span>{{ formatMetadataValue(key, value) }}</span>
                    </div>
                  </div>
                  
                  <div class="terminal-task-message">
                    <strong>消息:</strong>
                    <pre>{{ terminalTask.parsedMessage }}</pre>
                  </div>
                  
                  <div class="terminal-task-times">
                    <div>开始: {{ terminalTask.formattedStartTime }}</div>
                    <div v-if="terminalTask.completed_time">完成: {{ terminalTask.formattedCompletedTime }}</div>
                  </div>
                </div>
              </div>
              
              <div v-if="getTaskTerminalTasks(task.task_id).length === 0" class="no-terminal-tasks">
                暂无终端任务记录
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <!-- 加载状态 -->
      <div v-if="isLoading" class="loading-container">
        <div class="loading-spinner"></div>
        <div class="loading-text">加载中...</div>
      </div>
      
      <!-- 无数据状态 -->
      <div v-if="!isLoading && publishTasks.length === 0" class="empty-data">
        <div class="empty-icon"></div>
        <div class="empty-text">暂无抖音发布任务数据</div>
      </div>

      <!-- 左下角的调试按钮 -->
      <button class="hidden-debug-btn" @click="toggleOriginalContent">
        <span class="debug-icon"></span>
      </button>
    </div>
    
    <!-- 引入详细MQTT监控组件 -->
    <MqttDetailMonitor 
      v-if="showOriginalContent"
      :mqtt-connected="mqttConnected"
      :is-subscribed="isSubscribed"
      :subscribed-topics="subscribedTopics"
      :messages="messages"
      :api-logs="apiLogs"
      :credentials="credentials"
      :current-url="currentUrl"
      :parsed-url-params="parsedUrlParams"
      :is-loading="isLoading"
      :subscribing="subscribing"
      :applying="applying"
      :messages-visible="true"
      @subscribe-topic="subscribeTopic"
      @unsubscribe-topic="unsubscribeTopic"
      @subscribe-all="subscribeAllTopics"
      @unsubscribe-all="unsubscribeAllTopics"
      @clear-messages="clearMessages"
      @clear-api-logs="clearApiLogs"
      @toggle-subscription="toggleSubscription"
      @copy-credentials="copyCredentials"
      @apply-settings="applySettings"
    />
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted, onUnmounted, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { ElMessage } from 'element-plus';
import MqttService from '@/services/mqtt';
import { addApiLog, formatTime, extractTerminalId, getTerminalName } from '@/services/mqtt-helpers';
import { getTopicStatus } from '@/services/topic-api';
import { getDouyinPublishTasks } from '@/services/douyin-publish-api';
import MqttDetailMonitor from './MqttDetailMonitor.vue';
import TaskStatusBlock from '@/components/TaskStatusBlock.vue';
import '@/assets/css/mqttMonitor.css';

export default {
  name: 'DouyinPublishMonitor',
  components: {
    MqttDetailMonitor,
    TaskStatusBlock
  },
  props: {
    userId: {
      type: String,
      default: ''
    }
  },
  setup(props) {
    // 显示控制
    const showOriginalContent = ref(false); // 控制是否显示原始内容
    const showDebugButton = ref(true); // 总是显示调试按钮
    
    // 状态变量
    const isLoading = ref(false);
    const mqttConnected = ref(false);
    const taskCompleted = ref(false);
    const credentials = ref(null);
    const parsedUrlParams = ref(null);
    const taskParams = ref(null);
    const apiConfig = ref(null);
    const taskId = ref(null);
    const messages = ref([]);
    const apiLogs = ref([]);
    const terminalStatus = ref([]);
    const publishTasks = ref([]);
    const terminalTasks = ref([]);
    const summary = ref(null);
    const currentUrl = ref(window.location.href);
    
    // 已订阅的终端任务列表 - 控制显示/隐藏
    const visibleTerminalTasks = ref([]);
    
    // MQTT相关状态
    const isSubscribed = ref(false);
    const subscribedTopics = ref([]);
    const subscribing = ref(false);
    const applying = ref(false);
    
    // 为调试按钮准备的点击计数器和时间戳
    const debugClickCount = ref(0);
    const debugLastClickTime = ref(0);
    
    // 任务状态格式化
    const translateStatus = (status) => {
      const statusMap = {
        'queued': '队列中',
        'started': '已开始',
        'running': '运行中',
        'completed': '已完成',
        'failed': '失败',
        'unknown': '未知'
      };
      
      return statusMap[status] || status;
    };
    
    // 获取抖音发布任务数据
    const fetchDouyinPublishData = async (userId, apiLogs, taskId = null) => {
      try {
        // 使用api服务中的getDouyinPublishTasks函数替代直接fetch
        console.log(`[DouyinPublishMonitor] 开始获取抖音发布任务数据, userId: ${userId}${taskId ? ', taskId: ' + taskId : ''}`);
        
        // 使用提取的apiConfig作为自定义配置
        const customApiConfig = apiConfig.value || null;
        console.log('[DouyinPublishMonitor] 使用API配置:', customApiConfig);
        
        // 构建实际请求URL (用于日志显示)
        const baseUrl = customApiConfig?.baseUrl || import.meta.env.VITE_PUBLISH_API_HOST || 'http://127.0.0.1:8009';
        const apiPath = customApiConfig?.maintenancePath || '/task/info';
        const requestUrl = `${baseUrl}${apiPath}`;
        
        // 构建请求参数
        const requestParams = {
          user_id: userId,
          agent_id: 'douyin-publish-chrome-extension'
        };
        
        // 如果提供了任务ID，则添加到请求参数中
        if (taskId) {
          requestParams.task_id = taskId;
        }
        
        // 添加API日志
        addApiLog({
          url: requestUrl,
          method: 'POST',
          request: requestParams,
          timestamp: new Date(),
          status: '请求中...'
        }, apiLogs);
        
        // 调用API服务函数，传入自定义配置和任务ID
        const data = await getDouyinPublishTasks(userId, 'douyin-publish-chrome-extension', customApiConfig, taskId);
        
        // 更新API日志
        addApiLog({
          url: requestUrl,
          method: 'POST',
          request: requestParams,
          response: data,
          timestamp: new Date(),
          status: '200 OK',
          isError: false
        }, apiLogs);
        
        console.log('获取抖音发布任务数据成功:', data);
        
        // 处理返回数据 - 从data.data中提取tasks和terminalTasks
        const tasks = data.data?.tasks || [];
        const terminalTasks = data.data?.terminal_tasks || [];
        const summary = data.data?.summary || {};
        
        // 自定义状态转换函数 - 避免引用外部函数
        const mapStatus = (status) => {
          const statusMap = {
            'queued': '队列中',
            'started': '已开始',
            'running': '运行中',
            'completed': '已完成',
            'failed': '失败',
            'unknown': '未知'
          };
          return statusMap[status] || status;
        };

        // 格式化数据
        const formattedTasks = tasks.map(task => ({
          ...task,
          statusText: mapStatus(task.status),
          formattedStartTime: task.start_time ? formatTime(new Date(task.start_time)) : '-',
          formattedCompletedTime: task.completed_time ? formatTime(new Date(task.completed_time)) : '-',
          // 从task_config中提取标题和描述
          title: task.task_config?.data?.title || task.name || '',
          description: task.task_config?.data?.description || task.description || ''
        }));
        
        const formattedTerminalTasks = terminalTasks.map(task => ({
          ...task,
          statusText: mapStatus(task.status),
          formattedStartTime: task.start_time ? formatTime(new Date(task.start_time)) : '-',
          formattedCompletedTime: task.completed_time ? formatTime(new Date(task.completed_time)) : '-',
          parsedMeta: task.meta ? (typeof task.meta === 'string' ? JSON.parse(task.meta) : task.meta) : {},
          parsedMessage: task.message ? (typeof task.message === 'string' ? task.message.startsWith('"') ? JSON.parse(task.message) : task.message : JSON.stringify(task.message, null, 2)) : ''
        }));
        
        // 格式化摘要数据
        const formattedSummary = {
          total: summary.task_count || 0,
          completed: 0,
          running: 0,
          queued: 0,
          ...summary
        };

        // 计算状态统计
        formattedTasks.forEach(task => {
          if (task.status === 'completed') formattedSummary.completed++;
          else if (task.status === 'running') formattedSummary.running++;
          else if (task.status === 'queued') formattedSummary.queued++;
        });

        return {
          tasks: formattedTasks,
          terminalTasks: formattedTerminalTasks,
          summary: formattedSummary
        };
      } catch (error) {
        console.error('获取抖音发布任务数据错误:', error);
        
        // 构建实际请求URL (用于错误日志)
        const baseUrl = apiConfig.value?.baseUrl || import.meta.env.VITE_PUBLISH_API_HOST || 'http://127.0.0.1:8009';
        const apiPath = apiConfig.value?.maintenancePath || '/task/info';
        const requestUrl = `${baseUrl}${apiPath}`;
        
        // 构建请求参数
        const requestParams = {
          user_id: userId,
          agent_id: 'douyin-publish-chrome-extension'
        };
        
        if (taskId) {
          requestParams.task_id = taskId;
        }
        
        // 添加错误日志
        addApiLog({
          url: requestUrl,
          method: 'POST',
          request: requestParams,
          response: null,
          error: error.message || error.toString(),
          timestamp: new Date(),
          isError: true,
          status: error.status || '请求失败'
        }, apiLogs);
        
        throw error;
      }
    };
    
    // 切换原始内容显示
    const toggleOriginalContent = () => {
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
        showOriginalContent.value = !showOriginalContent.value;
        console.log('调试面板显示状态:', showOriginalContent.value ? '已显示' : '已隐藏', 
                    '订阅的主题数量:', subscribedTopics.value.length);
        
        // 如果开启显示但没有凭证，尝试从URL再次提取
        if (showOriginalContent.value && (!credentials.value || !mqttConnected.value)) {
          console.log('尝试重新连接MQTT...');
          const urlParams = new URLSearchParams(window.location.search);
          const mqttUsername = urlParams.get('mqttUsername');
          const mqttPassword = urlParams.get('mqttPassword');
          
          if (mqttUsername && mqttPassword) {
            try {
              const mqttTopicGroupsStr = urlParams.get('mqttTopicGroups');
              const mqttTopicGroups = mqttTopicGroupsStr ? JSON.parse(decodeURIComponent(mqttTopicGroupsStr)) : null;
              
              if (mqttTopicGroups) {
                credentials.value = {
                  username: mqttUsername,
                  password: mqttPassword,
                  topicGroups: mqttTopicGroups
                };
                
                // 重新连接MQTT
                connectMqtt();
                console.log('MQTT重新连接已启动');
              }
            } catch (err) {
              console.error('重新连接MQTT失败:', err);
            }
          }
        }
        
        debugClickCount.value = 0; // 重置计数器
      }
    };
    
    // MQTT连接
    const connectMqtt = async () => {
      if (!credentials.value) {
        console.log('没有MQTT凭证，不连接');
        return;
      }
      
      try {
        await MqttService.connect(credentials.value);
        mqttConnected.value = true;
        
        // 订阅所有主题 - 移除这里的自动订阅，改为通过autoSubscribeReplyTopics参数控制
        // 避免这里的自动订阅和自动订阅逻辑重复订阅主题
        console.log('MQTT连接成功，状态:', mqttConnected.value ? '已连接' : '未连接');
      } catch (error) {
        console.error('MQTT连接失败:', error);
        mqttConnected.value = false;
      }
    };
    
    // 订阅主题
    const subscribeTopic = async (topic) => {
      try {
        if (mqttConnected.value) {
          // 检查主题是否已经订阅，避免重复订阅
          if (subscribedTopics.value.includes(topic)) {
            console.log(`主题 ${topic} 已经订阅过，跳过`);
            return;
          }
          
          await MqttService.subscribe(topic, handleIncomingMessage);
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
          MqttService.unsubscribe(topic);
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
    
    // 订阅所有主题
    const subscribeAllTopics = async () => {
      if (!credentials.value || !credentials.value.topicGroups) {
        console.log('没有可用的主题组');
        return;
      }
      
      try {
        subscribing.value = true;
        
        // 收集所有要订阅的主题
        const topicsToSubscribe = [];
        for (const group of credentials.value.topicGroups) {
          for (const [key, topic] of Object.entries(group.topics)) {
            if (!subscribedTopics.value.includes(topic)) {
              topicsToSubscribe.push(topic);
            }
          }
        }
        
        console.log(`准备订阅 ${topicsToSubscribe.length} 个主题:`, topicsToSubscribe);
        
        // 逐个订阅收集到的主题
        for (const topic of topicsToSubscribe) {
          await subscribeTopic(topic);
        }
      } catch (error) {
        console.error('订阅所有主题失败:', error);
      } finally {
        subscribing.value = false;
      }
    };
    
    // 取消订阅所有主题
    const unsubscribeAllTopics = () => {
      try {
        subscribing.value = true;
        for (const topic of subscribedTopics.value) {
          MqttService.unsubscribe(topic);
        }
        subscribedTopics.value = [];
        console.log('已取消订阅所有主题');
      } catch (error) {
        console.error('取消订阅所有主题失败:', error);
      } finally {
        subscribing.value = false;
      }
    };
    
    // 清空消息
    const clearMessages = () => {
      messages.value = [];
      console.log('消息已清空');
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
        applying.value = true;
        
        // 更新凭证
        credentials.value = {
          ...credentials.value,
          username: settings.username,
          password: settings.password
        };
        
        // 重新连接MQTT
        MqttService.disconnect();
        mqttConnected.value = false;
        connectMqtt();
        
        ElMessage.success('设置已应用');
      } catch (error) {
        console.error('应用设置失败:', error);
        ElMessage.error('应用设置失败');
      } finally {
        applying.value = false;
      }
    };
    
    // 获取终端名称方法
    const getDefaultTerminalName = (terminalId) => {
      if (!terminalId) return '未知终端';
      return `终端 ${terminalId.substring(0, 8)}`;
    };
    
    // 获取终端名称，从credentials中获取，如果不存在则使用默认值
    const getTerminalNameFromCredentials = (terminalId, mqttCredentials, topic) => {
      if (!mqttCredentials || !mqttCredentials.topicGroups || !terminalId) {
        return getDefaultTerminalName(terminalId);
      }
      
      // 尝试从topicGroups中找到匹配的终端名称
      const matchingGroup = mqttCredentials.topicGroups.find(group => {
        if (!group.topics || !group.topics.task_reply_topics) return false;
        const groupTerminalId = extractTerminalId(group.topics.task_reply_topics);
        return groupTerminalId === terminalId;
      });
      
      return matchingGroup?.terminalName || getDefaultTerminalName(terminalId);
    };

    // 异步获取初始状态
    const fetchTopicStatus = async (statusTaskId, apiLogs) => {
      try {
        console.log(`[DouyinPublishMonitor] 获取任务状态: ${statusTaskId}`);
        
        // 更新API URL使用查询参数而非路径参数
        const baseUrl = import.meta.env.VITE_TASK_STATUS_HOST || '';
        const apiUrl = `${baseUrl}/api/topic-statuses?task_id=${statusTaskId}`;
        
        addApiLog({
          url: apiUrl,
          method: 'GET',
          request: { taskId: statusTaskId },
          timestamp: new Date(),
          status: '请求中...'
        }, apiLogs);
        
        // 调用更新后的API获取状态列表
        const statusList = await getTopicStatus(statusTaskId);
        
        addApiLog({
          url: apiUrl,
          method: 'GET',
          request: { taskId: statusTaskId },
          response: { statuses: statusList },
          timestamp: new Date(),
          status: '200 OK',
          isError: false
        }, apiLogs);
        
        // 如果没有状态，返回空
        if (!statusList || statusList.length === 0) {
          console.log('[DouyinPublishMonitor] 没有找到任何终端状态');
          return null;
        }
        
        console.log(`[DouyinPublishMonitor] 成功获取到 ${statusList.length} 个终端状态`);
        
        // 过滤出主要状态（不包含特定子路径的topic）
        const mainStatusList = statusList.filter(status => {
          if (!status.topic_path) return false;
          
          return !status.topic_path.includes('/status') && 
                 !status.topic_path.includes('/run_logs') &&
                 !status.topic_path.includes('/heart_beat') &&
                 !status.topic_path.includes('/report');
        });
        
        // 如果有多个终端状态，按更新时间排序并返回最新的状态
        if (mainStatusList.length > 0) {
          mainStatusList.sort((a, b) => new Date(b.updated_at) - new Date(a.updated_at));
          console.log(`[DouyinPublishMonitor] 返回最新的终端状态，更新时间: ${mainStatusList[0].updated_at}`);
          return { 
            statuses: mainStatusList,
            // 兼容旧代码，也返回最新状态的属性
            ...mainStatusList[0]
          };
        }
        
        return null;
      } catch (error) {
        console.error('[DouyinPublishMonitor] 获取任务状态失败:', error);
        
        // 更新错误日志URL
        const baseUrl = import.meta.env.VITE_TASK_STATUS_HOST || '';
        const apiUrl = `${baseUrl}/api/topic-statuses?task_id=${statusTaskId}`;
        
        addApiLog({
          url: apiUrl,
          method: 'GET',
          request: { taskId: statusTaskId },
          response: null,
          error: error.message || error.toString(),
          timestamp: new Date(),
          isError: true,
          status: error.response?.status || '请求失败'
        }, apiLogs);
        return null;
      }
    };
    
    // 处理任务状态消息
    const handleTaskStatusMessage = async (message, topic) => {
      try {
        // 确保消息存在
        if (!message) {
          console.warn('[DouyinPublishMonitor] 收到空的任务状态消息');
          return;
        }
        
        console.log('[DouyinPublishMonitor] 处理任务状态消息:', typeof message === 'string' ? message : JSON.stringify(message));
        
        // 检查是否与任务状态相关的主题，而不是仅仅检查字符串
        const isTaskTopic = credentials.value?.topics?.task_reply_topics === topic ||
          topic.match(/\/msg\/reply\/terminal\/.*\/.*\/douyin-publish-chrome-extension\/.*(?!\/status|\/heart_beat|\/report)/);
        
        if (isTaskTopic) {
          // 尝试解析消息内容
          const statusData = typeof message === 'string' ? JSON.parse(message) : message;
          
          // 提取终端ID
          const terminalId = extractTerminalId(topic);
          
          if (!terminalId) {
            console.warn('[DouyinPublishMonitor] 无法从主题中提取终端ID:', topic);
            return;
          }
          
          // 查找对应的终端名称
          let terminalName = '';
          if (credentials.value && credentials.value.topicGroups) {
            const matchingGroup = credentials.value.topicGroups.find(group => {
              const groupTerminalId = extractTerminalId(group.topics.task_reply_topics);
              return groupTerminalId === terminalId;
            });
            
            if (matchingGroup && matchingGroup.terminalName) {
              terminalName = matchingGroup.terminalName;
            }
          }
          
          // 检查是否有任务ID
          if (statusData.taskId) {
            // 保存任务ID以供后续使用
            if (statusData.taskId !== taskId.value) {
              taskId.value = statusData.taskId;
              console.log(`[DouyinPublishMonitor] 更新全局任务ID: ${taskId.value}`);
            }
          }
          
          // 更新状态信息
          if (statusData.status) {
            // 记录详细日志
            console.log(`[DouyinPublishMonitor] MQTT消息状态更新 - 终端: ${terminalName}, 状态: ${statusData.status}, 消息: ${statusData.message || '无'}`);
            
            // 检查是否状态为completed
            const isCompleted = statusData.status === 'completed';
            
            // 查找此终端是否已经存在于状态列表中
            const existingTerminalIndex = terminalStatus.value.findIndex(t => t.terminalId === terminalId);
            
            // 记录之前的状态（如果存在）
            let wasCompletedBefore = false;
            if (existingTerminalIndex >= 0) {
              wasCompletedBefore = terminalStatus.value[existingTerminalIndex].completed;
              console.log(`[DouyinPublishMonitor] 终端 ${terminalName} 之前的完成状态: ${wasCompletedBefore ? '已完成' : '未完成'}`);
            }
            
            if (existingTerminalIndex >= 0) {
              // 更新现有终端状态
              terminalStatus.value[existingTerminalIndex] = {
                ...terminalStatus.value[existingTerminalIndex],
                status: statusData.status,
                message: statusData.message || '',
                lastUpdateTime: formatTime(new Date()),
                taskId: statusData.taskId || (taskParams.value ? taskParams.value.taskId : ''),
                completed: isCompleted
              };
            } else {
              // 不创建新终端状态，只记录警告日志
              console.warn(`[DouyinPublishMonitor] 无法更新终端状态：找不到对应的终端状态卡片，终端ID: ${terminalId}, 来自主题: ${topic}`);
              console.warn('[DouyinPublishMonitor] 任务窗体卡只能由topicGroups创建，忽略此状态更新');
              // 返回，不继续处理
              return;
            }
            
            // 如果状态为completed，获取抖音发布任务数据
            if (statusData.status === 'completed' && !terminalStatus.value[existingTerminalIndex].dataLoaded) {
              console.log(`[DouyinPublishMonitor] 终端 ${terminalName || terminalId} 状态为已完成，准备获取抖音发布任务数据`);
              
              // 获取用户ID
              const userId = props.userId || 
                            parsedUrlParams.value?.userId || 
                            (parsedUrlParams.value?.taskParams?.user_id);
              
              if (userId) {
                // 标记该终端已加载数据，避免重复加载
                terminalStatus.value[existingTerminalIndex].dataLoaded = true;
                // 加载抖音发布任务数据，传递任务ID
                console.log(`[DouyinPublishMonitor] 通过API状态获取抖音发布任务数据, userId: ${userId}, taskId: ${statusData.task_id || ''}`);
                loadData(userId, statusData.task_id);
              }
            }
          }
        }
      } catch (error) {
        console.error('[DouyinPublishMonitor] 处理任务状态消息失败:', error);
        ElMessage.error('处理状态消息失败');
        
        // 添加错误日志
        addApiLog({
          url: '任务状态处理',
          method: 'INTERNAL',
          request: { message, topic },
          response: null,
          error: error.message || error.toString(),
          timestamp: new Date(),
          isError: true
        }, apiLogs.value);
      }
    };
    
    // 处理接收到的消息
    const handleIncomingMessage = (message, topic) => {
      console.log('收到MQTT消息:', topic, message);
      
      // 处理特殊消息类型
      const isTaskTopic = topic.match(/\/msg\/reply\/terminal\/.*\/.*\/douyin-publish-chrome-extension\/.*(?!\/status|\/heart_beat|\/report)/);
      
      if (isTaskTopic) {
        handleTaskStatusMessage(message, topic);
      }
      
      // 添加消息到列表
      messages.value.unshift({
        content: message,
        topic: topic,
        timestamp: new Date(),
        qos: 0,
        retain: false
      });
    };
    
    // 加载数据
    const loadData = async (userId, specificTaskId = null) => {
      if (!userId) {
        ElMessage.warning('缺少用户ID');
        return;
      }
      
      // 使用全局任务ID或者指定的任务ID
      const useTaskId = specificTaskId || taskId.value;
      
      isLoading.value = true;
      try {
        console.log(`[DouyinPublishMonitor] 加载抖音发布任务数据, userId: ${userId}${useTaskId ? ', taskId: ' + useTaskId : ''}`);
        const result = await fetchDouyinPublishData(userId, apiLogs.value, useTaskId);
        publishTasks.value = result.tasks || [];
        terminalTasks.value = result.terminalTasks || [];
        summary.value = result.summary;
        
        if (useTaskId) {
          console.log(`[DouyinPublishMonitor] 成功获取任务ID为 ${useTaskId} 的数据`);
        }
      } catch (error) {
        console.error('加载抖音发布任务数据失败:', error);
        ElMessage.error('加载数据失败: ' + (error.message || '未知错误'));
      } finally {
        isLoading.value = false;
      }
    };
    
    // 清空API日志
    const clearApiLogs = () => {
      apiLogs.value = [];
      ElMessage.success('已清空API日志');
    };
    
    // 格式化JSON参数
    const formatJsonParam = (param) => {
      if (!param) return '';
      try {
        return JSON.stringify(param, null, 2);
      } catch (e) {
        return String(param);
      }
    };
    
    // 判断是否为JSON值
    const isJsonValue = (value) => {
      return typeof value === 'object' && value !== null;
    };
    
    // 在组件挂载时解析URL参数和连接MQTT
    onMounted(() => {
      try {
        console.log('[DouyinPublishMonitor] 组件已挂载, 路径:', window.location.pathname);
        
        // 解析URL参数
        const urlParams = new URLSearchParams(window.location.search);
        const params = {};
        
        for (const [key, value] of urlParams.entries()) {
          try {
            params[key] = JSON.parse(decodeURIComponent(value));
          } catch (e) {
            params[key] = decodeURIComponent(value);
          }
        }
        
        parsedUrlParams.value = params;
        console.log('[DouyinPublishMonitor] 解析URL参数:', params);
        
        // 检查是否自动订阅回复主题
        const autoSubscribe = params.autoSubscribeReplyTopics === true || params.autoSubscribeReplyTopics === 'true';
        console.log('[DouyinPublishMonitor] 自动订阅回复主题:', autoSubscribe ? '是' : '否');
        
        // 提取任务参数和API配置
        if (params.taskParams) {
          taskParams.value = params.taskParams;
          console.log('[DouyinPublishMonitor] 提取到任务参数:', taskParams.value);
        }
        
        if (params.apiConfig) {
          apiConfig.value = params.apiConfig;
          console.log('[DouyinPublishMonitor] 提取到API配置:', apiConfig.value);
        }
        
        // 提取用户ID
        const userIdFromUrl = params.userId || 
                              (params.taskParams && params.taskParams.user_id);
        
        // 提取taskId参数
        if (params.taskId) {
          taskId.value = params.taskId;
          console.log(`[DouyinPublishMonitor] 提取到taskId: ${taskId.value}`);
        }
        
        // 初始化MQTT - 先进行MQTT初始化
        initMqtt(autoSubscribe);
        
        // 延迟执行API状态获取，确保在MQTT初始化完成后
        setTimeout(() => {
          // 如果有taskId，则调用API获取状态
          if (taskId.value) {
            console.log(`[DouyinPublishMonitor] 开始从API获取所有终端状态，taskId: ${taskId.value}`);
            
            // 使用新的函数获取并处理所有终端状态
            fetchTopicStatus(taskId.value, apiLogs.value)
              .then(statusData => {
                if (statusData && statusData.statuses && statusData.statuses.length > 0) {
                  console.log(`[DouyinPublishMonitor] 初始化时成功获取 ${statusData.statuses.length} 个终端状态`);
                  
                  // 处理所有终端状态
                  handleApiStatusData(statusData);
                  
                  // 检查是否有完成状态的终端，如果有则设置全局完成标志
                  for (const status of statusData.statuses) {
                    if (status.status === 'completed') {
                      taskCompleted.value = true;
                      console.log('[DouyinPublishMonitor] 发现已完成的终端，设置任务完成标志');
                      break;
                    }
                  }
                }
              })
              .catch(error => {
                console.error('[DouyinPublishMonitor] 初始化获取终端状态失败:', error);
              });
          }
        }, 2000); // 延迟2秒，确保MQTT初始化和terminalStatus.value数组创建完成
        
        // 加载抖音发布任务数据
        if (userIdFromUrl) {
          console.log(`[DouyinPublishMonitor] 开始获取抖音发布任务数据, userId: ${userIdFromUrl}${taskId.value ? ', taskId: ' + taskId.value : ''}`);
          loadData(userIdFromUrl, taskId.value);
        } else {
          console.warn('[DouyinPublishMonitor] 缺少用户ID，无法获取抖音发布任务数据');
        }
      } catch (error) {
        console.error('[DouyinPublishMonitor] 初始化失败:', error);
      }
    });
    
    // 添加新的MQTT初始化函数，与MqttMonitor.vue保持一致
    const initMqtt = async (autoSubscribe = false) => {
      try {
        isLoading.value = true;
        
        // 解析URL参数中的MQTT凭证
        const urlParams = new URLSearchParams(window.location.search);
        const mqttUsername = urlParams.get('mqttUsername');
        const mqttPassword = urlParams.get('mqttPassword');
        
        // 提取MQTT凭证
        if (mqttUsername && mqttPassword) {
          try {
            const mqttTopicGroupsStr = urlParams.get('mqttTopicGroups');
            const mqttTopicGroups = mqttTopicGroupsStr ? JSON.parse(decodeURIComponent(mqttTopicGroupsStr)) : null;
            
            if (mqttTopicGroups) {
              credentials.value = {
                username: mqttUsername,
                password: mqttPassword,
                topicGroups: mqttTopicGroups
              };
              
              console.log('[DouyinPublishMonitor] 提取到MQTT凭证:', {
                username: credentials.value.username,
                password: '******',
                topicGroupsCount: credentials.value.topicGroups?.length || 0
              });
              
              // 首次调用不清空终端状态，而是保留并更新
              if (credentials.value.topicGroups && credentials.value.topicGroups.length > 0) {
                console.log(`[DouyinPublishMonitor] 处理 ${credentials.value.topicGroups.length} 个终端的状态和订阅`);
                
                // 创建一个Set来跟踪处理过的终端ID
                const processedTerminalIds = new Set();
                
                // 遍历所有topicGroup，创建或更新状态卡
                credentials.value.topicGroups.forEach(group => {
                  if (group.terminalName && group.topics && group.topics.task_reply_topics) {
                    const topic = group.topics.task_reply_topics;
                    const terminalId = extractTerminalId(topic);
                    
                    // 将此终端ID标记为已处理
                    processedTerminalIds.add(terminalId);
                    
                    // 检查是否已存在此终端的状态卡
                    const existingCardIndex = terminalStatus.value.findIndex(
                      t => t.terminalId === terminalId || t.topic === topic
                    );
                    
                    if (existingCardIndex >= 0) {
                      // 更新现有状态卡的基本信息，但保留状态
                      console.log(`[DouyinPublishMonitor] 更新终端状态卡基本信息: ${group.terminalName}, ID: ${terminalId}`);
                      const existingCard = terminalStatus.value[existingCardIndex];
                      terminalStatus.value[existingCardIndex] = {
                        ...existingCard,
                        terminalName: group.terminalName,
                        topic: topic,
                        taskId: existingCard.taskId || (taskParams.value ? taskParams.value.taskId : '')
                      };
                    } else {
                      // 添加新状态卡
                      console.log(`[DouyinPublishMonitor] 创建新终端状态卡: ${group.terminalName}, ID: ${terminalId}`);
                      terminalStatus.value.push({
                        terminalId: terminalId,
                        terminalName: group.terminalName,
                        topic: topic,
                        status: '',
                        message: '等待任务开始',
                        lastUpdateTime: formatTime(new Date()),
                        taskId: taskParams.value ? taskParams.value.taskId : '',
                        completed: false
                      });
                    }
                  }
                });
              }
              
              // 连接MQTT
              await connectMqtt();

              // 如果指定了自动订阅
              if (autoSubscribe) {
                console.log('[DouyinPublishMonitor] 自动订阅回复主题...');
                
                // 为每个topicGroup中的task_reply_topics进行订阅
                for (const group of credentials.value.topicGroups) {
                  if (group.topics && group.topics.task_reply_topics) {
                    console.log(`[DouyinPublishMonitor] 自动订阅终端 ${group.terminalName} 的task_reply_topics`);
                    await subscribeTopic(group.topics.task_reply_topics);
                  }
                }
              }
            }
          } catch (err) {
            console.error('[DouyinPublishMonitor] 解析MQTT凭证失败:', err);
          }
        } else {
          console.warn('[DouyinPublishMonitor] 未找到MQTT凭证，无法连接');
        }
      } catch (error) {
        console.error('[DouyinPublishMonitor] 初始化MQTT失败:', error);
      } finally {
        isLoading.value = false;
      }
    };

    // 添加处理API状态数据的函数
    const handleApiStatusData = (statusData) => {
      try {
        if (!statusData || !statusData.statuses || statusData.statuses.length === 0) {
          console.log('[DouyinPublishMonitor] API返回的状态列表为空');
          return;
        }
        
        console.log(`[DouyinPublishMonitor] 收到 ${statusData.statuses.length} 个终端状态，开始处理...`);
        
        // 获取已存在的终端ID列表，用于检查是否有重复创建
        const existingTerminalIds = terminalStatus.value.map(t => t.terminalId);
        console.log('[DouyinPublishMonitor] 现有终端ID列表:', existingTerminalIds);
        
        // 按terminal_id对状态进行分组，只取每个终端的最新状态
        const terminalStatusMap = new Map();
        
        // 首先过滤出主要状态
        statusData.statuses.forEach(status => {
          if (!status.topic_path) return;
          
          // 检查是否为主要状态 topic
          const isMainTopic = !status.topic_path.includes('/status') && 
                              !status.topic_path.includes('/run_logs') &&
                              !status.topic_path.includes('/heart_beat') &&
                              !status.topic_path.includes('/report');
          
          if (isMainTopic && status.terminal_id) {
            // 如果Map中不存在此终端ID，或者现有状态的更新时间早于当前状态
            if (!terminalStatusMap.has(status.terminal_id) || 
                new Date(terminalStatusMap.get(status.terminal_id).updated_at) < new Date(status.updated_at)) {
              terminalStatusMap.set(status.terminal_id, status);
            }
          }
        });
        
        console.log(`[DouyinPublishMonitor] 筛选出 ${terminalStatusMap.size} 个有效终端状态`);
        
        // 遍历终端状态Map，更新现有终端或创建新终端卡片
        for (const [terminalId, status] of terminalStatusMap.entries()) {
          // 查找对应的终端名称
          let terminalName = '';
          let matchingGroup = null;
          
          if (credentials.value && credentials.value.topicGroups) {
            // 尝试通过终端ID匹配
            matchingGroup = credentials.value.topicGroups.find(group => {
              const groupTerminalId = extractTerminalId(group.topics.task_reply_topics);
              return groupTerminalId === terminalId;
            });
            
            // 如果终端ID匹配失败，尝试通过完整的topic_path匹配
            if (!matchingGroup) {
              matchingGroup = credentials.value.topicGroups.find(group => 
                group.topics.task_reply_topics === status.topic_path
              );
              
              if (matchingGroup) {
                console.log(`[DouyinPublishMonitor] 通过完整topic_path找到匹配的终端：${matchingGroup.terminalName}`);
              }
            }
            
            if (matchingGroup && matchingGroup.terminalName) {
              terminalName = matchingGroup.terminalName;
            }
          }
          
          // 通过终端ID查找现有状态卡片
          let existingTerminalIndex = terminalStatus.value.findIndex(t => t.terminalId === terminalId);
          
          // 如果通过ID没找到，尝试通过topic匹配
          if (existingTerminalIndex < 0 && status.topic_path) {
            existingTerminalIndex = terminalStatus.value.findIndex(t => t.topic === status.topic_path);
            
            if (existingTerminalIndex >= 0) {
              console.log(`[DouyinPublishMonitor] 通过topic_path找到匹配的终端卡片：${terminalStatus.value[existingTerminalIndex].terminalName}`);
            }
          }
          
          if (existingTerminalIndex >= 0) {
            // 更新现有终端状态
            const oldStatus = terminalStatus.value[existingTerminalIndex].status;
            const newStatus = status.status || '';
            
            console.log(`[DouyinPublishMonitor] 更新终端状态: ${terminalId}, 名称: ${terminalName}`);
            console.log(`- 状态从 "${oldStatus}" 更改为 "${newStatus}"`);
            console.log(`- 消息: "${status.message || ''}"`);
            
            terminalStatus.value[existingTerminalIndex] = {
              ...terminalStatus.value[existingTerminalIndex],
              status: newStatus,
              message: status.message || '',
              lastUpdateTime: formatTime(new Date(status.updated_at)),
              taskId: status.task_id || '',
              completed: status.status === 'completed'
            };
            
            // 如果状态为completed，获取抖音发布任务数据
            if (status.status === 'completed' && !terminalStatus.value[existingTerminalIndex].dataLoaded) {
              console.log(`[DouyinPublishMonitor] 终端 ${terminalName || terminalId} 状态为已完成，准备获取抖音发布任务数据`);
              
              // 获取用户ID
              const userId = props.userId || 
                            parsedUrlParams.value?.userId || 
                            (parsedUrlParams.value?.taskParams?.user_id);
              
              if (userId) {
                // 标记该终端已加载数据，避免重复加载
                terminalStatus.value[existingTerminalIndex].dataLoaded = true;
                // 加载抖音发布任务数据，传递任务ID
                console.log(`[DouyinPublishMonitor] 通过API状态获取抖音发布任务数据, userId: ${userId}, taskId: ${status.task_id || ''}`);
                loadData(userId, status.task_id);
              }
            }
          } else {
            // 不创建新终端状态，只记录警告日志
            console.warn(`[DouyinPublishMonitor] 无法更新终端状态：找不到对应的终端状态卡片`);
            console.warn(`- 终端ID: ${terminalId}`);
            console.warn(`- 主题: ${status.topic_path}`);
            console.warn(`- mqttTopicGroups中的task_reply_topics: ${matchingGroup?.topics?.task_reply_topics || '未找到'}`);
            console.warn('[DouyinPublishMonitor] 任务窗体卡只能由topicGroups创建，忽略此状态更新');
          }
        }
      } catch (error) {
        console.error('[DouyinPublishMonitor] 处理API状态数据失败:', error);
      }
    };
    
    // 切换终端任务显示状态
    const toggleTerminalTasks = (taskId) => {
      const index = visibleTerminalTasks.value.indexOf(taskId);
      if (index === -1) {
        visibleTerminalTasks.value.push(taskId);
      } else {
        visibleTerminalTasks.value.splice(index, 1);
      }
    };
    
    // 检查任务的终端任务是否可见
    const isTerminalTasksVisible = (taskId) => {
      return visibleTerminalTasks.value.includes(taskId);
    };
    
    // 获取任务的终端任务
    const getTaskTerminalTasks = (taskId) => {
      return terminalTasks.value.filter(task => task.task_id === taskId);
    };
    
    // 获取任务最新状态
    const getTaskLatestStatus = (taskId) => {
      const tasks = getTaskTerminalTasks(taskId);
      if (tasks.length === 0) return null;
      
      // 按更新时间排序
      const sortedTasks = [...tasks].sort((a, b) => {
        return new Date(b.updated_at) - new Date(a.updated_at);
      });
      
      return sortedTasks[0];
    };
    
    // 通过名称获取对应的视频链接
    const getVideoLink = (taskId) => {
      // 检查终端任务元数据
      for (const task of terminalTasks.value) {
        if (task.task_id === taskId) {
          // 检查parsedMeta中的视频链接
          if (task.parsedMeta && task.parsedMeta.videoLink) {
            return `https://www.douyin.com/video/${task.parsedMeta.videoLink}`;
          }
          if (task.parsedMeta && task.parsedMeta.video_url) {
            return task.parsedMeta.video_url;
          }
        }
      }
      
      // 检查主任务配置
      for (const task of publishTasks.value) {
        if (task.task_id === taskId && task.task_config && task.task_config.data) {
          if (task.task_config.data.mediaUrl) {
            return task.task_config.data.mediaUrl;
          }
        }
      }
      
      return '';
    };
    
    // 判断任务是否有视频链接
    const hasVideoLink = (taskId) => {
      return Boolean(getVideoLink(taskId));
    };
    
    // 判断是否应该显示元数据项
    const shouldShowMetadata = (key) => {
      // 排除一些不必要显示的元数据
      const excludedKeys = ['content', 'response', 'video_url'];
      return !excludedKeys.includes(key);
    };
    
    // 格式化元数据键名
    const formatMetadataKey = (key) => {
      const keyMap = {
        'task_id': '任务ID',
        'user_id': '用户ID',
        'video_url': '视频链接',
        'douyin_id': '抖音ID',
        'start_time': '开始时间',
        'end_time': '结束时间',
        'status': '状态'
      };
      
      return keyMap[key] || key;
    };
    
    // 格式化元数据值
    const formatMetadataValue = (key, value) => {
      if (key === 'video_url') {
        return `<a href="${value}" target="_blank">${value}</a>`;
      }
      
      if (typeof value === 'object') {
        return JSON.stringify(value, null, 2);
      }
      
      return value;
    };
    
    // 检查视频URL
    const isVideoUrl = (url) => {
      return typeof url === 'string' && url.match(/\.(mp4|avi|mov|flv|wmv)$/) !== null;
    };
    
    // 打开视频链接
    const openVideoLink = (url) => {
      if (!url) return;
      window.open(url, '_blank');
    };
    
    // 打开媒体URL
    const openMediaUrl = (url) => {
      if (!url) return;
      window.open(url, '_blank');
    };
    
    // 格式化视频链接
    const formatVideoLink = (url) => {
      if (!url) return '';
      if (url.length > 50) {
        return url.substring(0, 47) + '...';
      }
      return url;
    };
    
    // 显示所有终端任务
    const showAllTerminalTasks = () => {
      publishTasks.value.forEach(task => {
        if (!visibleTerminalTasks.value.includes(task.task_id)) {
          visibleTerminalTasks.value.push(task.task_id);
        }
      });
    };
    
    // 获取状态标签类型
    const getStatusTagType = (status) => {
      const typeMap = {
        'queued': 'warning',
        'started': 'info',
        'running': 'info',
        'completed': 'success',
        'failed': 'danger',
        'unknown': 'info'
      };
      
      return typeMap[status] || 'info';
    };
    
    // 获取状态类
    const getStatusClass = (status) => {
      const classMap = {
        'queued': 'status-queued',
        'started': 'status-started',
        'running': 'status-running',
        'completed': 'status-completed',
        'failed': 'status-error',
        'unknown': 'status-unknown'
      };
      
      return classMap[status] || 'status-unknown';
    };
    
    // 获取状态图标类
    const getStatusIconClass = (status) => {
      const iconMap = {
        'queued': 'icon-queued',
        'started': 'icon-started',
        'running': 'icon-running',
        'completed': 'icon-completed',
        'failed': 'icon-error',
        'unknown': 'icon-unknown'
      };
      
      return iconMap[status] || 'icon-unknown';
    };
    
    // 判断状态是否激活
    const isStatusActive = (type, status) => {
      return status === type;
    };
    
    // 判断状态是否已完成
    const isStatusCompleted = (type, status) => {
      const statusOrder = ['queued', 'started', 'running', 'completed'];
      const typeIndex = statusOrder.indexOf(type);
      const statusIndex = statusOrder.indexOf(status);
      
      // 如果当前状态在类型之后，说明该类型已经完成
      return statusIndex > typeIndex;
    };
    
    // 检查任务状态是否已完成
    const isTaskStatusCompleted = (status) => {
      return status === 'completed';
    };
    
    // 将terminalStatus转换为TaskStatusBlock组件所需的格式
    const formattedTerminalStatus = computed(() => {
      return terminalStatus.value.map(terminal => {
        // 从终端主题提取terminalId，优先使用已有的terminalId
        const terminalId = terminal.terminalId || extractTerminalId(terminal.topic) || '';
        
        // 使用直接的终端名称，如果存在的话
        const name = terminal.terminalName || getTerminalNameFromCredentials(terminalId, credentials.value, terminal.topic);
        
        return {
          id: terminalId,
          name: name, // 优先使用终端状态中的名称
          currentStatus: terminal.status || '',
          latestMessage: terminal.message || '',
          lastUpdateTime: terminal.lastUpdateTime || '',
          taskCompleted: terminal.status === 'completed',
          taskId: terminal.taskId || '',
          // 用户数据也使用从credentials中获取的名称
          userData: {
            name: name, // 确保用户数据中的名称与主名称一致
            uniqueId: terminal.taskId ? `任务ID：${terminal.taskId.substring(0, 8)}` : terminalId.substring(0, 12)
          }
        };
      });
    });
    
    return {
      // 状态
      isLoading,
      apiLogs,
      currentUrl,
      parsedUrlParams,
      publishTasks,
      terminalTasks,
      summary,
      terminalStatus,
      mqttConnected,
      showOriginalContent,
      showDebugButton,
      isSubscribed,
      subscribedTopics,
      subscribing,
      applying,
      
      // 方法
      loadData,
      clearApiLogs,
      formatTime,
      formatJsonParam,
      isJsonValue,
      translateStatus,
      getStatusTagType,
      isVideoUrl,
      toggleOriginalContent,
      getTerminalNameFromCredentials,
      
      // MQTT方法
      subscribeTopic,
      unsubscribeTopic,
      subscribeAllTopics,
      unsubscribeAllTopics,
      clearMessages,
      toggleSubscription,
      copyCredentials,
      applySettings,
      
      // 终端任务
      visibleTerminalTasks,
      toggleTerminalTasks,
      isTerminalTasksVisible,
      getTaskTerminalTasks,
      getTaskLatestStatus,
      isTaskStatusCompleted,
      
      // 元数据相关
      formatMetadataKey,
      formatMetadataValue,
      formatVideoLink,
      openMediaUrl,
      openVideoLink,
      shouldShowMetadata,
      hasVideoLink,
      getVideoLink,
      showAllTerminalTasks,
      
      // 状态类
      getStatusClass,
      getStatusIconClass,
      isStatusActive,
      isStatusCompleted,
      formattedTerminalStatus
    };
  }
};
</script>

<style scoped>
/* 复用MqttDetailMonitor.vue的基础样式 */
.douyin-publish-monitor {
  padding: 20px;
  background-color: #f8f9fa;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
  margin-top: 20px;
}

/* 左下角红色调试按钮 */
.hidden-debug-btn {
  position: fixed;
  left: 20px;
  bottom: 20px;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: none;
  border: none;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  z-index: 1000;
}

.hidden-debug-btn:hover {
  transform: scale(1.1);
}

.hidden-debug-btn .debug-icon {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  display: inline-block;
  border: 2px solid rgba(245, 108, 108, 0.6);
  background-color: transparent;
  position: relative;
}

/* 增加红书的样式 - 使用伪元素创建空心红书轮廓 */
.hidden-debug-btn .debug-icon:before {
  content: "";
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 12px;
  height: 12px;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 20' fill='none' stroke='rgba(245, 108, 108, 0.8)' stroke-width='1.5'%3E%3Cpath d='M15.5,4.5c-1.5-1.5-4-1.5-5.5,0c-1.5-1.5-4-1.5-5.5,0s-1.5,4,0,5.5l5.5,5.5l5.5-5.5C17,8.5,17,6,15.5,4.5z'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: center;
  opacity: 0.8;
}

/* 仪表板头部样式 */
.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 15px;
  background-color: #f5f7fa;
  border-radius: 6px 6px 0 0;
  margin-bottom: 20px;
  border-bottom: 1px solid #ebeef5;
}

.status-group {
  display: flex;
  align-items: center;
}

.status-label {
  font-weight: bold;
  color: #606266;
  margin-right: 10px;
}

.status-badge {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  display: inline-block;
}

.status-connected {
  background-color: #67c23a;
  color: white;
}

.status-disconnected {
  background-color: #f56c6c;
  color: white;
}

/* 发布任务列表样式 */
.publish-tasks-section {
  margin-top: 20px;
  padding: 15px;
  background-color: white;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  padding-bottom: 10px;
  border-bottom: 1px solid #ebeef5;
}

.section-header h3 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.summary-stats {
  display: flex;
  gap: 15px;
}

.stat-item {
  font-size: 14px;
  color: #606266;
}

.publish-tasks-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.publish-task-card {
  padding: 15px;
  border-radius: 4px;
  background-color: #f9f9fa;
  border: 1px solid #ebeef5;
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 10px;
}

.task-id {
  font-size: 14px;
}

.task-status-badge {
  display: inline-block;
  padding: 2px 8px;
  margin-left: 8px;
  border-radius: 4px;
  font-size: 12px;
  color: white;
  background-color: #909399;
}

/* 状态标签颜色 */
.warning {
  background-color: #e6a23c;
}

.info {
  background-color: #409eff;
}

.success {
  background-color: #67c23a;
}

.danger {
  background-color: #f56c6c;
}

.task-times {
  font-size: 13px;
  color: #606266;
}

.task-time {
  margin-bottom: 4px;
}

.task-content {
  margin-bottom: 15px;
}

.task-meta {
  margin-bottom: 10px;
}

.meta-item {
  margin-bottom: 5px;
  font-size: 14px;
}

.task-actions {
  display: flex;
  gap: 10px;
}

.default-btn {
  padding: 6px 12px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  background-color: white;
  color: #606266;
  cursor: pointer;
  transition: all 0.3s;
}

.default-btn:hover {
  background-color: #f5f7fa;
}

.terminal-tasks-container {
  margin-top: 15px;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
  border: 1px solid #ebeef5;
}

.terminal-task-card {
  background-color: white;
  border-radius: 4px;
  padding: 10px;
  margin-bottom: 10px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
}

.terminal-task-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
  padding-bottom: 5px;
  border-bottom: 1px solid #ebeef5;
}

.terminal-name {
  font-weight: bold;
  color: #303133;
}

.terminal-status-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  color: white;
  background-color: #909399;
}

.terminal-task-content {
  font-size: 13px;
}

.terminal-task-meta {
  margin-bottom: 10px;
}

.terminal-task-message {
  margin-bottom: 10px;
}

.terminal-task-message pre {
  background-color: #f8f8f8;
  padding: 8px;
  border-radius: 4px;
  max-height: 200px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-all;
  margin: 5px 0 0;
  font-size: 12px;
  color: #606266;
}

.terminal-task-times {
  color: #909399;
  font-size: 12px;
}

.no-terminal-tasks {
  text-align: center;
  padding: 20px;
  color: #909399;
  font-style: italic;
}

.video-link {
  color: #409eff;
  text-decoration: none;
}

.video-link:hover {
  text-decoration: underline;
}

/* 其他现有样式保持不变 */
</style>