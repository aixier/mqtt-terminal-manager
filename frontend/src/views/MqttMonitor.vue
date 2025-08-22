<template>
  <div class="mqtt-dashboard-container">
    <!-- 任务状态仪表板 -->
    <div class="task-dashboard">
      <div class="dashboard-header">
        <div class="header-actions">
          <button class="hidden-debug-btn" @click="toggleOriginalContent">
            <span class="debug-icon"></span>
          </button>
        </div>
      </div>
      
      <!-- 任务状态卡片 -->
      <TaskStatusBlock 
        title="终端状态"
        :terminal-status="terminalStatusForComponent"
        :credentials="credentials"
      />
      
      <!-- 客资数据展示区 -->
      <div class="client-data-section" v-if="clientData.length > 0">
        <div class="section-header">
          <h3>获取到的客资数据</h3>
          <span class="data-count">共 {{ clientData.length }} 条</span>
        </div>
        
        <!-- 客资统计图表 -->
        <div class="dashboard-charts">
          <div class="chart-container">
            <h4>客资来源分布</h4>
            <div class="pie-chart-placeholder">
              <!-- 这里将来放图表 -->
              <div class="pie-segments">
                <div v-for="(segment, index) in sourceDistribution" 
                     :key="index"
                     class="pie-segment"
                     :style="{ 
                       backgroundColor: segment.color,
                       width: '40px',
                       height: '40px',
                       margin: '5px'
                     }">
                </div>
              </div>
              <div class="pie-legend">
                <div v-for="(segment, index) in sourceDistribution" 
                     :key="index"
                     class="legend-item">
                  <span class="legend-color" :style="{ backgroundColor: segment.color }"></span>
                  <span class="legend-label">{{ segment.name }}: {{ segment.value }}</span>
                </div>
              </div>
            </div>
          </div>
          
          <div class="chart-container">
            <h4>客资类型分布</h4>
            <div class="bar-chart-placeholder">
              <!-- 这里将来放图表 -->
              <div v-for="(item, index) in typeDistribution" 
                   :key="index"
                   class="bar-item">
                <div class="bar-label">{{ item.name }}</div>
                <div class="bar-value" 
                     :style="{ 
                       width: (item.percentage) + '%',
                       backgroundColor: item.color
                     }">
                  {{ item.value }}
                </div>
              </div>
            </div>
          </div>
        </div>
        
        <!-- 客资数据表格 -->
        <div class="client-data-table">
          <table>
            <thead>
              <tr>
                <th>用户名</th>
                <th>来源</th>
                <th>类型</th>
                <th>内容</th>
                <th>回复</th>
                <th>时间</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(item, index) in displayedClientData" :key="index">
                <td>
                  <div class="user-info">
                    <img :src="item.avatar" alt="用户头像" class="user-avatar" v-if="item.avatar">
                    <span>{{ item.userName }}</span>
                  </div>
                </td>
                <td>{{ item.source }}</td>
                <td>{{ item.clueType }}</td>
                <td class="content-cell">{{ item.content }}</td>
                <td class="reply-cell">{{ item.replyText }}</td>
                <td>{{ formatClientTime(item.addTime) }}</td>
                <td>
                  <button class="view-btn" @click="viewClientDetail(item)">查看</button>
                </td>
              </tr>
            </tbody>
          </table>
          
          <!-- 分页控制 -->
          <div class="pagination">
            <button @click="prevPage" :disabled="currentPage <= 1">上一页</button>
            <span>{{ currentPage }} / {{ totalPages }}</span>
            <button @click="nextPage" :disabled="currentPage >= totalPages">下一页</button>
          </div>
        </div>
      </div>
      
      <!-- 无数据提示 -->
      <div class="no-data-message" v-else-if="taskCompleted">
        <div class="message-icon">
          <i class="no-data-icon"></i>
        </div>
        <div class="message-text">
          <h3>任务已完成</h3>
          <p>暂无客资数据，请检查任务配置或稍后再试。</p>
        </div>
      </div>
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
    
    <!-- 客资详情对话框 -->
    <div v-if="clientDetailVisible" class="dialog-overlay">
      <div class="dialog-container">
        <div class="dialog-header">
          <h3>客资详情</h3>
          <button class="close-btn" @click="clientDetailVisible = false">×</button>
        </div>
        <div class="dialog-body">
          <div class="client-detail" v-if="selectedClient">
            <div class="client-header">
              <div class="client-avatar">
                <img :src="selectedClient.avatar" alt="用户头像" v-if="selectedClient.avatar">
                <div class="avatar-placeholder" v-else></div>
              </div>
              <div class="client-info">
                <h4>{{ selectedClient.userName }}</h4>
                <div class="client-meta">
                  <span class="source-badge">{{ selectedClient.source }}</span>
                  <span class="type-badge">{{ selectedClient.clueType }}</span>
                  <span class="time-badge">{{ formatClientTime(selectedClient.addTime) }}</span>
                </div>
              </div>
            </div>
            <div class="client-body">
              <div class="detail-item">
                <div class="detail-label">消息内容:</div>
                <div class="detail-value">{{ selectedClient.content }}</div>
              </div>
              <div class="detail-item">
                <div class="detail-label">回复内容:</div>
                <div class="detail-value">{{ selectedClient.replyText }}</div>
              </div>
            </div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="default-btn" @click="clientDetailVisible = false">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, watch, computed, reactive } from 'vue';
import electronBridge, { mqttCredentials } from '../services/electron-bridge';
import mqttService from '../services/mqtt';
import { ElMessage } from 'element-plus';
import axios from 'axios';
import { getTopicStatus } from '../services/topic-api';
import MqttDetailMonitor from './MqttDetailMonitor.vue';
import TaskStatusBlock from '../components/TaskStatusBlock.vue';

export default {
  name: 'MqttMonitorView',
  components: {
    MqttDetailMonitor,
    TaskStatusBlock
  },
  setup() {
    const credentials = ref(null);
    const isLoading = ref(false);
    const subscribing = ref(false);
    const applying = ref(false);
    const messages = ref([]);
    const mqttConnected = ref(false);
    const isSubscribed = ref(false);
    const subscribedTopics = ref([]);
    const clientDetailVisible = ref(false);
    const selectedClient = ref(null);
    const showOriginalContent = ref(false);
    
    // 添加API日志记录
    const apiLogs = ref([]);
    
    // 多终端状态管理
    const terminalStatus = ref([]);
    
    // 任务状态相关 (保留兼容旧版)
    const currentStatus = ref('');
    const latestMessage = ref('');
    const lastUpdateTime = ref('');
    const taskCompleted = ref(false);
    const executeId = ref('');
    const taskId = ref('');
    
    // 客资数据相关
    const clientData = ref([]);
    const isLoadingClientData = ref(false);
    const taskParams = ref(null);
    const apiConfig = ref(null);
    
    // 分页相关
    const currentPage = ref(1);
    const pageSize = ref(10);
    const totalPages = computed(() => {
      return Math.ceil(clientData.value.length / pageSize.value);
    });
    
    const displayedClientData = computed(() => {
      const start = (currentPage.value - 1) * pageSize.value;
      const end = start + pageSize.value;
      return clientData.value.slice(start, end);
    });
    
    // 计算任务状态样式
    const statusClass = computed(() => {
      switch(currentStatus.value) {
        case 'queued': return 'status-queued';
        case 'started': return 'status-started';
        case 'running': return 'status-running';
        case 'completed': return 'status-completed';
        default: return 'status-unknown';
      }
    });
    
    // 计算状态图标
    const statusIconClass = computed(() => {
      switch(currentStatus.value) {
        case 'queued': return 'icon-queued';
        case 'started': return 'icon-started';
        case 'running': return 'icon-running';
        case 'completed': return 'icon-completed';
        default: return 'icon-unknown';
      }
    });
    
    // 状态处理辅助函数
    const statusOrder = ['queued', 'started', 'running', 'completed'];
    
    const isStatusActive = (status, currentTerminalStatus) => {
      // 如果提供了特定终端状态，使用它，否则使用全局状态（兼容旧版）
      const statusToCheck = currentTerminalStatus || currentStatus.value;
      return statusToCheck === status;
    };
    
    const isStatusCompleted = (status, currentTerminalStatus) => {
      // 如果提供了特定终端状态，使用它，否则使用全局状态（兼容旧版）
      const statusToCheck = currentTerminalStatus || currentStatus.value;
      const currentIndex = statusOrder.indexOf(statusToCheck);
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
    
    // 从主题中提取终端ID
    const extractTerminalId = (topic) => {
      if (!topic) return null;
      
      // 从主题字符串中提取最后一段作为终端ID
      const parts = topic.split('/');
      return parts[parts.length - 1];
    };
    
    // 处理任务状态消息
    const handleTaskStatusMessage = async (message, topic) => {
      try {
        console.log('处理任务状态消息:', message, topic);
        
        // 确保有消息
        if (!message) {
          return;
        }
        
        // 检查是否与任务状态相关的主题
        const isTaskTopic = topic.match(/\/msg\/reply\/terminal\/.*\/.*\/douyin-channel-chrome-extension\/.*(?!\/status|\/heart_beat|\/report)/);
        
        if (!isTaskTopic) {
          return;
        }
        
        // 解析消息内容
        const statusData = typeof message === 'string' ? JSON.parse(message) : message;
        
        // 提取终端ID
        const terminalId = extractTerminalId(topic);
        
        if (!terminalId) {
          console.warn('无法从主题中提取终端ID:', topic);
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
        
        // 检查是否有任务ID和执行ID
        if (statusData.taskId) {
          // 保存任务ID以供后续使用，但不影响终端状态
          if (statusData.taskId !== taskId.value) {
            taskId.value = statusData.taskId;
            console.log(`更新全局任务ID: ${taskId.value}`);
            
            // 当收到任务ID时，从API获取所有相关终端的状态
            console.log(`收到任务ID: ${taskId.value}，从API获取所有终端状态`);
            await handleApiStatusData(taskId.value);
          }
        }
        
        if (statusData.executeId) {
          executeId.value = statusData.executeId;
        }
        
        // 更新状态信息
        if (statusData.status) {
          // 记录详细日志
          console.log(`MQTT消息状态更新 - 终端: ${terminalName}, 状态: ${statusData.status}, 消息: ${statusData.message || '无'}`);
          
          // 检查是否状态为completed
          const isCompleted = statusData.status === 'completed';
          
          // 查找此终端是否已经存在于状态列表中
          const existingTerminalIndex = terminalStatus.value.findIndex(t => t.id === terminalId);
          
          // 记录之前的状态（如果存在）
          let wasCompletedBefore = false;
          if (existingTerminalIndex >= 0) {
            wasCompletedBefore = terminalStatus.value[existingTerminalIndex].completed;
            console.log(`终端 ${terminalName} 之前的完成状态: ${wasCompletedBefore ? '已完成' : '未完成'}`);
          }
          
          if (existingTerminalIndex >= 0) {
            // 更新现有终端状态
            console.log(`MQTT消息状态更新 - 终端: ${terminalName}, 状态: ${statusData.status}, 消息: ${statusData.message || '无'}`);
            terminalStatus.value[existingTerminalIndex] = {
              ...terminalStatus.value[existingTerminalIndex],
              status: statusData.status,
              message: statusData.message || '',
              lastUpdateTime: formatTime(new Date()),
              executeId: statusData.executeId,
              taskId: statusData.taskId || (taskParams.value ? taskParams.value.taskId : ''),
              completed: isCompleted
            };
          } else {
            // 不创建新终端状态，只记录警告日志
            console.warn(`无法更新终端状态：找不到对应的终端状态卡片，终端ID: ${terminalId}, 来自主题: ${topic}`);
            console.warn('任务窗体卡只能由topicGroups创建，忽略此状态更新');
            // 返回，不继续处理客资数据
            return;
          }
          
          // 当任务完成时获取客资数据
          if (isCompleted) {
            // 更新全局标志以表明至少有一个任务已完成
            if (!taskCompleted.value) {
              taskCompleted.value = true;
              console.log(`全局任务完成状态已更新: ${taskCompleted.value}`);
            }
            
            console.log(`终端 ${terminalName} 任务已完成，准备获取客资数据...`);
            console.log(`任务参数状态: ${taskParams.value ? '存在' : '不存在'}`);
            
            // 检查是否需要获取数据 (之前不是completed现在变为completed)
            if (!wasCompletedBefore) {
              console.log(`符合获取数据条件: wasCompletedBefore=${wasCompletedBefore}`);
              
              // 清空之前的数据，确保每次都获取最新数据
              if (clientData.value.length > 0) {
                console.log('清空之前的客资数据...');
                clientData.value = [];
              }
              
              // 检查是否有任务参数
              if (!taskParams.value) {
                console.warn('没有任务参数，尝试从statusData中提取');
                
                // 尝试从状态消息中提取任务ID
                if (statusData.taskId) {
                  if (!taskParams.value) {
                    taskParams.value = {};
                  }
                  taskParams.value.taskId = statusData.taskId;
                  console.log(`从状态消息中提取taskId: ${taskParams.value.taskId}`);
                  
                  // 尝试从URL参数中提取用户ID和时间
                  const urlParams = new URLSearchParams(window.location.search);
                  const taskParamsStr = urlParams.get('taskParams');
                  if (taskParamsStr) {
                    try {
                      const urlTaskParams = JSON.parse(decodeURIComponent(taskParamsStr));
                      taskParams.value = {
                        ...urlTaskParams,
                        taskId: statusData.taskId // 使用状态消息中的taskId
                      };
                      console.log('从URL参数中提取到完整的taskParams:', taskParams.value);
                    } catch (e) {
                      console.error('解析URL中的taskParams失败:', e);
                    }
                  } else {
                    console.warn('URL中没有taskParams参数');
                  }
                }
              }
              
              // 检查是否有API配置
              if (!apiConfig.value) {
                console.warn('没有API配置，尝试从URL参数中提取');
                
                const urlParams = new URLSearchParams(window.location.search);
                const apiConfigStr = urlParams.get('apiConfig');
                if (apiConfigStr) {
                  try {
                    apiConfig.value = JSON.parse(decodeURIComponent(apiConfigStr));
                    console.log('从URL参数中提取到apiConfig:', apiConfig.value);
                  } catch (e) {
                    console.error('解析URL中的apiConfig失败:', e);
                  }
                }
              }
              
              // 再次检查是否有任务参数和API配置
              if (taskParams.value && taskParams.value.taskId) {
                console.log('任务状态已完成，准备获取客资数据');
                // 添加日志记录请求开始
                addApiLog({
                  url: apiConfig.value ? `${apiConfig.value.baseUrl}${apiConfig.value.clientPath}` : '未知URL',
                  method: 'POST',
                  request: {
                    user_id: taskParams.value.user_id || '未知用户ID',
                    start_time: taskParams.value.start_time || Date.now(),
                    end_time: taskParams.value.end_time || Date.now(),
                    request_id: `req_${Date.now()}`,
                    taskId: taskParams.value.taskId,
                    terminalId: terminalId
                  },
                  timestamp: new Date(),
                  status: '请求中...'
                });
                
                // 使用任务ID获取客资数据
                console.log(`任务已完成，执行fetchClientData, taskId: ${taskParams.value.taskId}, terminalId: ${terminalId}`);
                fetchClientData(taskParams.value.taskId, terminalId);
              } else {
                console.error('任务参数不完整，无法获取客资数据');
                addApiLog({
                  url: '客资数据获取',
                  method: 'ERROR',
                  request: { statusData },
                  response: null,
                  error: '任务参数不完整，无法获取客资数据',
                  timestamp: new Date(),
                  isError: true
                });
              }
            } else {
              console.log(`不符合获取数据条件: 终端状态已经是completed`);
            }
          }
        }
      } catch (error) {
        console.error('处理任务状态消息失败:', error);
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
        });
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
    
    // 获取客资数据，带有可选的特定任务ID和终端ID
    const fetchClientData = async (specificTaskId, terminalId) => {
      if (!taskParams.value || !apiConfig.value) {
        console.warn('没有任务参数或API配置，无法获取客资数据');
        
        // 添加错误日志
        addApiLog({
          url: '客资数据获取',
          method: 'ERROR',
          request: { specificTaskId, terminalId },
          response: null,
          error: '没有任务参数或API配置，无法获取客资数据',
          timestamp: new Date(),
          isError: true
        });
        
        return;
      }
      
      // 构建请求参数，使用特定任务ID或默认任务ID
      const requestParams = {
        user_id: taskParams.value.user_id,
        start_time: taskParams.value.start_time,
        end_time: taskParams.value.end_time,
        request_id: `req_${Date.now()}`,
        taskId: specificTaskId || taskParams.value.taskId
      };
      
      // 请求URL
      const requestUrl = `${apiConfig.value.baseUrl}${apiConfig.value.clientPath}`;
      
      try {
        isLoadingClientData.value = true;
        
        // 开始获取数据前，先清空现有数据
        clientData.value = [];
        
        if (terminalId) {
          console.log(`获取终端 ${terminalId} 的客资数据，参数:`, requestParams);
        } else {
          console.log('获取客资数据，参数:', requestParams);
        }
        
        // 发送请求
        const response = await axios.post(requestUrl, requestParams);
        
        console.log('客资数据获取结果:', response.data);
        
        // 更新API日志
        addApiLog({
          url: requestUrl,
          method: 'POST',
          request: requestParams,
          response: response.data,
          status: response.status,
          timestamp: new Date(),
          isError: false
        });
        
        // 处理响应
        if (response.data && response.data.success && response.data.data && response.data.data.data) {
          // 不累积数据，直接赋值
          clientData.value = response.data.data.data;
          
          ElMessage.success(`成功获取 ${clientData.value.length} 条客资数据`);
          console.log(`已获取最新客资数据: ${clientData.value.length} 条`);
        } else {
          ElMessage.warning(`未获取到${terminalId ? ('终端 ' + terminalId + ' 的') : ''}客资数据或数据为空`);
          // 确保数据为空数组
          clientData.value = [];
        }
      } catch (error) {
        console.error('获取客资数据失败:', error);
        ElMessage.error('获取客资数据失败');
        // 出错时也确保数据为空
        clientData.value = [];
        
        // 添加错误日志
        addApiLog({
          url: requestUrl,
          method: 'POST',
          request: requestParams,
          response: error.response?.data || null,
          status: error.response?.status || '请求失败',
          error: error.message || error.toString(),
          timestamp: new Date(),
          isError: true
        });
      } finally {
        isLoadingClientData.value = false;
      }
    };
    
    // 刷新仪表板
    const refreshDashboard = () => {
      // 检查是否有已完成的终端
      const completedTerminals = terminalStatus.value.filter(terminal => terminal.completed);
      
      if (completedTerminals.length > 0) {
        // 只请求最后一个已完成终端的数据
        const lastTerminal = completedTerminals[completedTerminals.length - 1];
        const terminalId = extractTerminalId(lastTerminal.topic);
        
        console.log(`刷新数据，使用最后完成的终端 ${lastTerminal.terminalName}...`);
        
        // 清空现有数据，确保显示最新结果
        clientData.value = [];
        
        // 请求最新数据
        if (terminalId && taskParams.value) {
          // 添加日志记录请求开始
          addApiLog({
            url: apiConfig.value ? `${apiConfig.value.baseUrl}${apiConfig.value.clientPath}` : '未知URL',
            method: 'POST',
            request: {
              user_id: taskParams.value.user_id,
              start_time: taskParams.value.start_time,
              end_time: taskParams.value.end_time,
              request_id: `req_refresh_${Date.now()}`,
              taskId: taskParams.value.taskId,
              terminalId: terminalId,
              source: '手动刷新'
            },
            timestamp: new Date(),
            status: '请求中...'
          });
          
          fetchClientData(taskParams.value.taskId, terminalId);
        }
      } else {
        ElMessage.info('尚无已完成的任务，无法刷新数据');
        
        // 添加信息日志
        addApiLog({
          url: '刷新仪表板',
          method: 'INFO',
          request: { action: '刷新仪表板' },
          response: '尚无已完成的任务，无法刷新数据',
          timestamp: new Date(),
          isError: false
        });
      }
    };
    
    // 为调试按钮准备的点击计数器和时间戳
    const debugClickCount = ref(0);
    const debugLastClickTime = ref(0);
    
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
        debugClickCount.value = 0; // 重置计数器
      }
    };
    
    // 初始化MQTT
    const initMqtt = async (autoSubscribe = false) => {
      try {
        isLoading.value = true;
        
        electronBridge.initElectronCommunication();
        
        // 只在首次调用时清空终端状态
        if (terminalStatus.value.length === 0) {
          console.log('首次初始化，创建空的终端状态数组');
        } else {
          console.log(`保留现有的 ${terminalStatus.value.length} 个终端状态卡片`);
        }
        
        setTimeout(async () => {
          if (mqttCredentials.value) {
            credentials.value = mqttCredentials.value;
            console.log('MQTT凭证已加载:', credentials.value);
            
            // 提取任务参数和API配置
            if (credentials.value.taskParams) {
              taskParams.value = credentials.value.taskParams;
              console.log('任务参数已加载:', taskParams.value);
            }
            
            if (credentials.value.apiConfig) {
              apiConfig.value = credentials.value.apiConfig;
              console.log('API配置已加载:', apiConfig.value);
            }
            
            // 保存用户名和密码到本地存储
            localStorage.setItem('mqtt.username', credentials.value.username || '');
            localStorage.setItem('mqtt.password', credentials.value.password || '');
            
            await connectMqtt();
            
            // 为每个topicGroup创建或更新状态卡
            if (mqttConnected.value && credentials.value.topicGroups && credentials.value.topicGroups.length > 0) {
              console.log(`处理 ${credentials.value.topicGroups.length} 个终端的状态和订阅`);
              
              // 创建一个Set来跟踪处理过的终端ID
              const processedTerminalIds = new Set();
              
              // 遍历所有topicGroup，创建或更新状态卡
              credentials.value.topicGroups.forEach(group => {
                if (group.terminalName && group.topics && group.topics.task_reply_topics) {
                  const topic = group.topics.task_reply_topics;
                  const terminalId = extractTerminalId(topic);
                  
                  // 将此终端ID标记为已处理
                  processedTerminalIds.add(terminalId);
                  
                  // 如果指定了自动订阅
                  if (autoSubscribe) {
                    console.log(`自动订阅终端 ${group.terminalName} 的task_reply_topics`);
                    subscribeTopic(topic);
                  }
                  
                  // 检查是否已存在此终端的状态卡
                  const existingCardIndex = terminalStatus.value.findIndex(
                    t => t.id === terminalId || t.topic === topic
                  );
                  
                  if (existingCardIndex >= 0) {
                    // 更新现有状态卡的基本信息，但保留状态
                    console.log(`更新终端状态卡基本信息: ${group.terminalName}, ID: ${terminalId}`);
                    const existingCard = terminalStatus.value[existingCardIndex];
                    terminalStatus.value[existingCardIndex] = {
                      ...existingCard,
                      terminalName: group.terminalName,
                      topic: topic,
                      taskId: existingCard.taskId || (taskParams.value ? taskParams.value.taskId : '')
                    };
                  } else {
                    // 添加新状态卡
                    console.log(`创建新终端状态卡: ${group.terminalName}, ID: ${terminalId}`);
                    terminalStatus.value.push({
                      id: terminalId,
                      terminalName: group.terminalName,
                      topic: topic,
                      status: '',
                      message: '等待任务开始',
                      lastUpdateTime: formatTime(new Date()),
                      executeId: '',
                      taskId: taskParams.value ? taskParams.value.taskId : '',
                      completed: false
                    });
                  }
                }
              });
              
              // 可选：移除不在topicGroups中的终端状态卡
              // terminalStatus.value = terminalStatus.value.filter(card => 
              //   processedTerminalIds.has(card.id)
              // );
            }

            // MQTT连接建立后，如果有taskId，则从API获取状态
            if (mqttConnected.value && taskId.value) {
              console.log(`MQTT连接已建立，从API获取所有终端状态，taskId: ${taskId.value}`);
              
              try {
                // 使用新的函数获取并处理所有终端状态
                const statusMap = await handleApiStatusData(taskId.value);
                
                if (statusMap && statusMap.size > 0) {
                  console.log(`成功获取 ${statusMap.size} 个终端状态`);
                  
                  // 检查是否有完成状态的终端，如果有则设置全局完成标志
                  for (const status of statusMap.values()) {
                    if (status.status === 'completed') {
                      taskCompleted.value = true;
                      console.log('发现已完成的终端，设置任务完成标志');
                      break;
                    }
                  }
                }
              } catch (error) {
                console.error('获取终端状态失败:', error);
              }
            }
          } else {
            console.warn('未找到MQTT凭证，无法连接');
            ElMessage.warning('未找到MQTT凭证，无法连接');
          }
        }, 1000);
        
      } catch (error) {
        console.error('初始化MQTT失败:', error);
        ElMessage.error('初始化MQTT失败');
      } finally {
        isLoading.value = false;
      }
    };
    
    // 使用Promise封装的connectMqtt方法
    const connectMqtt = async () => {
      return new Promise((resolve, reject) => {
        try {
          if (!credentials.value) {
            const error = new Error('MQTT凭证不可用');
            console.error(error);
            reject(error);
            return;
          }
          
          console.log('开始连接MQTT服务器...');
          mqttService.connect(credentials.value)
            .then(() => {
              mqttConnected.value = mqttService.connected.value;
              
              const unwatch = mqttService.watchConnection((connected) => {
                console.log(`MQTT连接状态变更: ${connected ? '已连接' : '已断开'}`);
                mqttConnected.value = connected;
              });
              
              if (mqttConnected.value) {
                console.log('MQTT连接成功');
                resolve(true);
              } else {
                console.warn('MQTT尚未连接，等待连接...');
                // 连接尚未建立，等待watchConnection回调
              }
            })
            .catch(error => {
              console.error('MQTT连接失败:', error);
              reject(error);
            });
        } catch (error) {
          console.error('MQTT连接初始化失败:', error);
          reject(error);
        }
      });
    };
    
    // 处理接收到的消息
    const handleIncomingMessage = (message, topic) => {
      console.log('收到MQTT消息:', topic, message);
      
      // 处理特殊消息类型
      // 检查是否与任务状态相关的主题，而不是仅仅检查字符串
      const isTaskTopic = credentials.value?.topics?.task_reply_topics === topic ||
        topic.match(/\/msg\/reply\/terminal\/.*\/.*\/douyin-channel-chrome-extension\/.*(?!\/status|\/heart_beat|\/report)/);
      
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
    
    // 格式化客资时间
    const formatClientTime = (timestamp) => {
      if (!timestamp) return '';
      
      const date = new Date(timestamp);
      const year = date.getFullYear();
      const month = String(date.getMonth() + 1).padStart(2, '0');
      const day = String(date.getDate()).padStart(2, '0');
      const hours = String(date.getHours()).padStart(2, '0');
      const minutes = String(date.getMinutes()).padStart(2, '0');
      
      return `${year}-${month}-${day} ${hours}:${minutes}`;
    };
    
    // 查看客资详情
    const viewClientDetail = (client) => {
      selectedClient.value = client;
      clientDetailVisible.value = true;
    };
    
    const toggleSubscription = async () => {
      if (!credentials.value || !credentials.value.topic) {
        alert('MQTT主题不可用');
        return;
      }
      
      try {
        subscribing.value = true;
        
        if (!isSubscribed.value) {
          await mqttService.subscribe(credentials.value.topic, handleIncomingMessage);
          isSubscribed.value = true;
          subscribedTopics.value.push(credentials.value.topic);
          ElMessage.success('已成功订阅主题');
        } else {
          mqttService.unsubscribe(credentials.value.topic, handleIncomingMessage);
          isSubscribed.value = false;
          subscribedTopics.value = subscribedTopics.value.filter(topic => topic !== credentials.value.topic);
          ElMessage.success('已取消订阅主题');
        }
      } catch (error) {
        console.error('订阅操作失败:', error);
        ElMessage.error('订阅状态切换失败');
      } finally {
        subscribing.value = false;
      }
    };
    
    const applySettings = async (settings) => {
      if (!settings || !settings.username || !settings.password || !settings.topic) {
        ElMessage.warning('请填写完整的MQTT参数');
        return;
      }
      
      try {
        applying.value = true;
        
        console.log('应用新的MQTT参数:', settings);
        
        // 先取消当前的订阅
        if (isSubscribed.value) {
          await mqttService.unsubscribe(credentials.value?.topic);
          isSubscribed.value = false;
          subscribedTopics.value = [];
        }
        
        // 断开当前连接
        if (mqttConnected.value) {
          await mqttService.disconnect();
          mqttConnected.value = false;
        }
        
        // 更新凭证
        credentials.value = {
          username: settings.username,
          password: settings.password,
          topic: settings.topic
        };
        
        // 保存到本地存储
        localStorage.setItem('mqtt.username', settings.username);
        localStorage.setItem('mqtt.password', settings.password);
        localStorage.setItem('mqtt.topic', settings.topic);
        
        // 重新连接
        await connectMqtt();
        
        ElMessage.success('MQTT参数已更新');
      } catch (error) {
        console.error('应用MQTT参数失败:', error);
        ElMessage.error(`应用MQTT参数失败: ${error.message}`);
      } finally {
        applying.value = false;
      }
    };
    
    const clearMessages = () => {
      messages.value = [];
      alert('消息列表已清空');
    };
    
    const formatMessageContent = (content) => {
      if (typeof content === 'string') {
        try {
          const jsonObj = JSON.parse(content);
          return JSON.stringify(jsonObj, null, 2);
        } catch (e) {
          return content;
        }
      } else if (typeof content === 'object') {
        return JSON.stringify(content, null, 2);
      }
      return String(content);
    };
    
    const formatTime = (timestamp) => {
      const date = new Date(timestamp);
      return date.toLocaleTimeString() + '.' + date.getMilliseconds().toString().padStart(3, '0');
    };
    
    const formatTopic = (topic) => {
      if (!topic) return '';
      return topic.length > 300 ? topic.substring(0, 300) + '...' : topic;
    };
    
    const copyCredentials = () => {
      if (!credentials.value) return;
      
      const text = `用户名: ${credentials.value.username}
密码: ${credentials.value.password}
主题: ${credentials.value.topic}`;
      
      navigator.clipboard.writeText(text)
        .then(() => {
          alert('凭证已复制到剪贴板');
        })
        .catch(err => {
          console.error('复制失败:', err);
          alert('复制失败');
        });
    };
    
    const subscribeTopic = async (topic) => {
      if (!topic || !mqttConnected.value || subscribedTopics.value.includes(topic)) return;
      
      try {
        subscribing.value = true;
        await mqttService.subscribe(topic, handleIncomingMessage);
        if (!subscribedTopics.value.includes(topic)) {
          subscribedTopics.value.push(topic);
        }
        ElMessage.success(`成功订阅主题: ${formatTopic(topic)}`);
      } catch (error) {
        ElMessage.error(`订阅主题失败: ${error.message}`);
        console.error('订阅主题错误:', error);
      } finally {
        subscribing.value = false;
      }
    };
    
    const unsubscribeTopic = async (topic) => {
      if (!topic || !mqttConnected.value) return;
      
      try {
        subscribing.value = true;
        mqttService.unsubscribe(topic, handleIncomingMessage);
        subscribedTopics.value = subscribedTopics.value.filter(t => t !== topic);
        ElMessage.success(`已取消订阅主题: ${formatTopic(topic)}`);
      } catch (error) {
        ElMessage.error(`取消订阅主题失败: ${error.message}`);
        console.error('取消订阅主题错误:', error);
      } finally {
        subscribing.value = false;
      }
    };
    
    const subscribeAllTopics = async () => {
      if (!credentials.value?.topicGroups || !mqttConnected.value) {
        console.warn('没有可用的主题列表或MQTT未连接，无法订阅所有主题');
        ElMessage.warning('没有可用的主题列表或MQTT未连接');
        return;
      }
      
      try {
        subscribing.value = true;
        console.log('开始订阅所有主题...');
        
        let totalTopics = 0;
        let successCount = 0;
        
        // 计算所有终端的主题总数
        credentials.value.topicGroups.forEach(group => {
          if (group.topics) {
            totalTopics += Object.keys(group.topics).length;
          }
        });
        
        console.log(`共有${totalTopics}个主题需要订阅`);
        
        // 订阅所有终端的所有主题
        for (const group of credentials.value.topicGroups) {
          if (!group.topics) continue;
          
          console.log(`订阅终端 ${group.terminalName} 的主题...`);
          
          for (const [key, topic] of Object.entries(group.topics)) {
            try {
              console.log(`正在订阅主题: ${key} - ${topic}`);
              
              if (!subscribedTopics.value.includes(topic)) {
                await mqttService.subscribe(topic, handleIncomingMessage);
                subscribedTopics.value.push(topic);
                successCount++;
                console.log(`成功订阅主题: ${key} - ${topic}`);
              } else {
                console.log(`主题已订阅，跳过: ${key} - ${topic}`);
              }
            } catch (topicError) {
              console.error(`订阅单个主题失败: ${key} - ${topic}`, topicError);
              // 继续订阅下一个主题，不中断整个过程
            }
          }
        }
        
        isSubscribed.value = subscribedTopics.value.length > 0;
        
        if (successCount === totalTopics) {
          console.log('成功订阅所有主题');
          ElMessage.success(`成功订阅所有${totalTopics}个主题`);
        } else if (successCount > 0) {
          console.log(`部分主题订阅成功: ${successCount}/${totalTopics}`);
          ElMessage.warning(`部分主题订阅成功: ${successCount}/${totalTopics}`);
        } else {
          console.error('所有主题订阅失败');
          ElMessage.error('所有主题订阅失败');
        }
      } catch (error) {
        console.error('订阅所有主题过程中发生错误:', error);
        ElMessage.error(`订阅所有主题失败: ${error.message}`);
      } finally {
        subscribing.value = false;
      }
    };
    
    const unsubscribeAllTopics = async () => {
      if (!mqttConnected.value || subscribedTopics.value.length === 0) {
        ElMessage.warning('没有已订阅的主题或MQTT未连接');
        return;
      }
      
      try {
        subscribing.value = true;
        
        // 创建一个副本以避免在迭代过程中修改原数组
        const topics = [...subscribedTopics.value];
        
        // 取消订阅所有主题
        for (const topic of topics) {
          mqttService.unsubscribe(topic, handleIncomingMessage);
        }
        
        // 清空已订阅主题列表
        subscribedTopics.value = [];
        isSubscribed.value = false;
        
        ElMessage.success('已取消订阅所有主题');
      } catch (error) {
        console.error('取消订阅所有主题失败:', error);
        ElMessage.error(`取消订阅所有主题失败: ${error.message}`);
      } finally {
        subscribing.value = false;
      }
    };
    
    // 客资来源分布
    const sourceDistribution = computed(() => {
      if (!clientData.value.length) return [];
      
      const sources = {};
      clientData.value.forEach(item => {
        if (!sources[item.source]) {
          sources[item.source] = 0;
        }
        sources[item.source]++;
      });
      
      // 颜色映射
      const colorMap = {
        '抖音': '#FF0050',
        '微信': '#07C160',
        '快手': '#FE2C55',
        '其他': '#409EFF'
      };
      
      return Object.keys(sources).map((key, index) => ({
        name: key,
        value: sources[key],
        color: colorMap[key] || `hsl(${index * 30}, 70%, 50%)`
      }));
    });
    
    // 客资类型分布
    const typeDistribution = computed(() => {
      if (!clientData.value.length) return [];
      
      const types = {};
      clientData.value.forEach(item => {
        if (!types[item.clueType]) {
          types[item.clueType] = 0;
        }
        types[item.clueType]++;
      });
      
      // 计算最大值用于百分比
      const maxValue = Math.max(...Object.values(types));
      
      // 颜色映射
      const colorMap = {
        '私信': '#FF6A00',
        '评论': '#00B578',
        '关注': '#00AAFF',
        '其他': '#9254DE'
      };
      
      return Object.keys(types).map((key, index) => ({
        name: key,
        value: types[key],
        percentage: (types[key] / maxValue) * 100,
        color: colorMap[key] || `hsl(${index * 40}, 70%, 50%)`
      }));
    });
    
    // 分页控制
    const nextPage = () => {
      if (currentPage.value < totalPages.value) {
        currentPage.value++;
      }
    };
    
    const prevPage = () => {
      if (currentPage.value > 1) {
        currentPage.value--;
      }
    };
    
    // 获取当前URL作为计算属性
    const currentUrl = computed(() => {
      return window.location.href;
    });
    
    // 解析URL参数
    const parsedUrlParams = computed(() => {
      try {
        const url = new URL(currentUrl.value);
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
    
    // 判断是否为JSON值
    const isJsonValue = (value) => {
      return typeof value === 'object' && value !== null;
    };
    
    // 格式化JSON参数
    const formatJsonParam = (param) => {
      return JSON.stringify(param, null, 2);
    };
    
    // 为TaskStatusBlock组件准备数据
    const terminalStatusForComponent = computed(() => {
      return terminalStatus.value.map(terminal => ({
        id: terminal.id,
        name: terminal.terminalName,
        currentStatus: terminal.status,
        latestMessage: terminal.message,
        lastUpdateTime: terminal.lastUpdateTime,
        userData: terminal.userData || null,
        executeId: terminal.executeId || '',
        taskId: terminal.taskId || ''
      }));
    });
    
    // 处理API获取的状态数据
    const handleApiStatusData = async (statusTaskId) => {
      try {
        console.log(`获取任务状态: ${statusTaskId}`);
        
        addApiLog({
          url: `${import.meta.env.VITE_TASK_STATUS_HOST}/api/topic-statuses?task_id=${statusTaskId}`,
          method: 'GET',
          request: { taskId: statusTaskId },
          timestamp: new Date(),
          status: '请求中...'
        });
        
        // 获取任务状态 - 现在返回的是状态数组而非单个状态
        const statusList = await getTopicStatus(statusTaskId, 2000); // 添加2秒延迟
        
        addApiLog({
          url: `${import.meta.env.VITE_TASK_STATUS_HOST}/api/topic-statuses?task_id=${statusTaskId}`,
          method: 'GET',
          request: { taskId: statusTaskId },
          response: { statuses: statusList },
          timestamp: new Date(),
          status: '200 OK',
          isError: false
        });
        
        if (!statusList || statusList.length === 0) {
          console.log('API返回的状态列表为空');
          return;
        }
        
        console.log(`收到 ${statusList.length} 个终端状态，开始处理...`);
        
        // 获取已存在的终端ID列表，用于检查是否有重复创建
        const existingTerminalIds = terminalStatus.value.map(t => t.id);
        console.log('现有终端ID列表:', existingTerminalIds);
        
        // 按topic_path对状态进行分组，只取每个终端的最新基本状态
        const terminalStatusMap = new Map();
        
        // 首先过滤出主要状态（不包含特定子路径的topic，如/status, /run_logs等）
        statusList.forEach(status => {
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
        
        console.log(`筛选出 ${terminalStatusMap.size} 个有效终端状态`);
        
        // 详细打印所有状态数据，用于诊断
        if (terminalStatusMap.size > 0) {
          console.log('状态数据详情:');
          for (const [terminalId, status] of terminalStatusMap.entries()) {
            console.log(`  终端ID: ${terminalId}`);
            console.log(`  主题路径: ${status.topic_path}`);
            console.log(`  状态: ${status.status}`);
            console.log(`  消息: ${status.message}`);
            console.log(`  更新时间: ${status.updated_at}`);
            console.log('  -------------------');
          }
        }
        
        // 详细打印所有现有终端状态卡，用于诊断
        if (terminalStatus.value.length > 0) {
          console.log('现有终端状态卡详情:');
          terminalStatus.value.forEach((card, index) => {
            console.log(`  [${index}] ID: ${card.id}`);
            console.log(`  [${index}] 名称: ${card.terminalName}`);
            console.log(`  [${index}] 主题: ${card.topic}`);
            console.log(`  [${index}] 当前状态: ${card.status}`);
            console.log(`  [${index}] 消息: ${card.message}`);
            console.log('  -------------------');
          });
        }
        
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
                console.log(`通过完整topic_path找到匹配的终端：${matchingGroup.terminalName}`);
              }
            }
            
            if (matchingGroup && matchingGroup.terminalName) {
              terminalName = matchingGroup.terminalName;
            }
          }
          
          // 通过终端ID查找现有状态卡片
          let existingTerminalIndex = terminalStatus.value.findIndex(t => t.id === terminalId);
          
          // 如果通过ID没找到，尝试通过topic匹配
          if (existingTerminalIndex < 0 && status.topic_path) {
            existingTerminalIndex = terminalStatus.value.findIndex(t => t.topic === status.topic_path);
            
            if (existingTerminalIndex >= 0) {
              console.log(`通过topic_path找到匹配的终端卡片：${terminalStatus.value[existingTerminalIndex].terminalName}`);
            }
          }
          
          if (existingTerminalIndex >= 0) {
            // 更新现有终端状态
            const oldStatus = terminalStatus.value[existingTerminalIndex].status;
            const newStatus = status.status || '';
            
            console.log(`更新终端状态: ${terminalId}, 名称: ${terminalName}`);
            console.log(`- 状态从 "${oldStatus}" 更改为 "${newStatus}"`);
            console.log(`- 消息: "${status.message || ''}"`);
            
            terminalStatus.value[existingTerminalIndex] = {
              ...terminalStatus.value[existingTerminalIndex],
              status: newStatus,
              message: status.message || '',
              lastUpdateTime: formatTime(new Date(status.updated_at)),
              executeId: status.execute_id || '',
              taskId: status.task_id || '',
              completed: status.status === 'completed'
            };
            
            // 如果状态为completed，获取客资数据
            if (status.status === 'completed') {
              console.log(`终端 ${terminalName || terminalId} 状态为已完成，准备获取客资数据`);
              // 这里可以调用fetchClientData等
            }
          } else {
            // 不创建新终端状态，只记录警告日志
            console.warn(`无法更新终端状态：找不到对应的终端状态卡片`);
            console.warn(`- 终端ID: ${terminalId}`);
            console.warn(`- 主题: ${status.topic_path}`);
            console.warn(`- mqttTopicGroups中的task_reply_topics: ${matchingGroup?.topics?.task_reply_topics || '未找到'}`);
            console.warn('任务窗体卡只能由topicGroups创建，忽略此状态更新');
          }
        }
        
        return terminalStatusMap;
      } catch (error) {
        console.error('处理API状态数据失败:', error);
        
        // 添加错误日志
        addApiLog({
          url: `${import.meta.env.VITE_TASK_STATUS_HOST}/api/topic-statuses?task_id=${statusTaskId}`,
          method: 'GET',
          request: { taskId: statusTaskId },
          response: null,
          error: error.message || error.toString(),
          timestamp: new Date(),
          isError: true,
          status: error.response?.status || '请求失败'
        });
        
        return null;
      }
    };
    
    onMounted(() => {
      console.log('MqttMonitor组件已挂载, 路径:', window.location.pathname);
      
      const urlParams = new URLSearchParams(window.location.search);
      const toolId = urlParams.get('toolId');
      
      // 检查是否需要自动订阅回复主题
      const autoSubscribe = urlParams.get('autoSubscribeReplyTopics') === 'true';
      console.log('自动订阅回复主题:', autoSubscribe ? '是' : '否');
      
      if (toolId === 'mqtt-monitor' && !window.location.pathname.includes('/tools/mqtt-monitor')) {
        console.log('检测到MQTT工具访问但路径不正确，正在初始化...');
      }
      
      // 检查URL中是否包含taskParams
      const taskParamsStr = urlParams.get('taskParams');
      if (taskParamsStr) {
        try {
          const parsedTaskParams = JSON.parse(decodeURIComponent(taskParamsStr));
          console.log('解析到URL中的taskParams:', parsedTaskParams);
          
          // 保存taskId和taskParams
          if (parsedTaskParams.taskId) {
            taskId.value = parsedTaskParams.taskId;
            taskParams.value = parsedTaskParams;
            console.log(`初始化时获取到taskId: ${taskId.value}`);
          }
        } catch (e) {
          console.error('解析URL中的taskParams失败:', e);
        }
      }
      
      // 初始化MQTT，传入是否自动订阅的标志
      initMqtt(autoSubscribe);
    });
    
    onBeforeUnmount(() => {
      if (isSubscribed.value && credentials.value) {
        mqttService.unsubscribe(credentials.value.topic, handleIncomingMessage);
      }
      
      mqttService.disconnect();
    });
    
    return {
      credentials,
      isLoading,
      subscribing,
      applying,
      messages,
      mqttConnected,
      isSubscribed,
      subscribedTopics,
      clientDetailVisible,
      selectedClient,
      showOriginalContent,
      currentStatus,
      latestMessage,
      lastUpdateTime,
      taskCompleted,
      clientData,
      isLoadingClientData,
      currentPage,
      totalPages,
      displayedClientData,
      statusClass,
      statusIconClass,
      sourceDistribution,
      typeDistribution,
      toggleSubscription,
      clearMessages,
      formatMessageContent,
      formatTime,
      formatTopic,
      applySettings,
      copyCredentials,
      subscribeAllTopics,
      unsubscribeAllTopics,
      subscribeTopic,
      unsubscribeTopic,
      viewClientDetail,
      refreshDashboard,
      toggleOriginalContent,
      formatClientTime,
      nextPage,
      prevPage,
      isStatusActive,
      isStatusCompleted,
      terminalStatus,
      getStatusClass,
      getStatusIconClass,
      extractTerminalId,
      currentUrl,
      parsedUrlParams,
      isJsonValue,
      formatJsonParam,
      apiLogs,
      clearApiLogs,
      terminalStatusForComponent
    };
  }
};
</script>

<style>
@import '@/assets/css/mqttMonitor.css';
</style> 