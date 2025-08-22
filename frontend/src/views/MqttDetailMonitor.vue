<template>
  <div>
    <!-- 原始MQTT监控界面 -->
    <div class="original-mqtt-content">
      <div class="section-divider">
        <span>详细MQTT监控</span>
      </div>
      
      <!-- URL参数显示区域 -->
      <div class="url-params-card">
        <div class="card-header">
          <h3>URL参数</h3>
        </div>
        <div class="url-params-content">
          <div class="structured-url-params" v-if="parsedUrlParams">
            <div v-for="(param, key) in parsedUrlParams" :key="key" class="param-item">
              <div class="param-name">{{ key }}:</div>
              <div class="param-value" :class="{ 'json-value': isJsonValue(param) }">
                <pre v-if="isJsonValue(param)">{{ formatJsonParam(param) }}</pre>
                <span v-else>{{ param }}</span>
              </div>
            </div>
          </div>
          <pre class="url-params-text" v-else>{{ currentUrl }}</pre>
        </div>
      </div>
      
      <!-- API请求日志区域 -->
      <div class="api-logs-card">
        <div class="card-header">
          <h3>API请求日志</h3>
          <div class="header-actions">
            <button class="default-btn small-btn" @click="onClearApiLogs" :disabled="apiLogs.length === 0">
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
      
      <div class="mqtt-card">
        <div class="card-header">
          <h3>MQTT消息监控</h3>
          <div class="header-actions">
            <button 
              class="primary-btn"
              :disabled="!mqttConnected"
              @click="onShowCredentials"
            >
              查看连接凭证
            </button>
            <button 
              class="success-btn"
              @click="onShowSettings"
            >
              参数设置
            </button>
          </div>
        </div>
        
        <!-- 状态和控制区 -->
        <div class="status-bar">
          <div class="status-group">
            <span class="status-label">MQTT状态:</span>
            <span class="status-value" :class="{ 'connected': mqttConnected, 'disconnected': !mqttConnected }">
              {{ mqttConnected ? '已连接' : '未连接' }}
            </span>
          </div>
          
          <div class="status-group">
            <span class="status-label">订阅状态:</span>
            <span class="status-value" :class="{ 'subscribed': isSubscribed, 'unsubscribed': !isSubscribed }">
              {{ isSubscribed ? '已订阅' : '未订阅' }}
              <span v-if="subscribedTopics.length > 0">({{ subscribedTopics.length }} 个主题)</span>
            </span>
          </div>
          
          <div class="controls">
            <button class="control-btn" @click="onToggleSubscription" :disabled="subscribing || !mqttConnected">
              {{ isSubscribed ? '取消订阅' : '订阅主题' }}
            </button>
            
            <button class="control-btn" @click="onSubscribeAllTopics" :disabled="subscribing || !mqttConnected || !credentials?.topicGroups">
              订阅全部主题
            </button>
            
            <button class="control-btn" @click="onUnsubscribeAllTopics" :disabled="subscribing || !mqttConnected || subscribedTopics.length === 0">
              取消全部订阅
            </button>
            
            <button class="control-btn" @click="onClearMessages">
              清空消息
            </button>
            
            <button class="control-btn" @click="onShowSettings">
              设置
            </button>
          </div>
        </div>
        
        <!-- 主题订阅管理区域 -->
        <div class="topics-management" v-if="mqttConnected">
          <div class="topics-section">
            <h3>已订阅主题列表</h3>
            <div class="topic-list" v-if="subscribedTopics.length > 0">
              <div v-for="(topic, index) in subscribedTopics" :key="index" class="topic-item">
                <span class="topic-name">{{ formatTopic(topic) }}</span>
                <span class="topic-full" :title="topic">{{ topic }}</span>
                <button class="topic-action" @click="onUnsubscribeTopic(topic)" :disabled="subscribing">
                  取消订阅
                </button>
              </div>
            </div>
            <div v-else class="empty-list">
              尚未订阅任何主题
            </div>
          </div>
          
          <div class="topics-section" v-if="credentials && credentials.topicGroups">
            <h3>可用主题</h3>
            
            <!-- 按终端分组显示可用主题 -->
            <div v-for="(group, groupIndex) in credentials.topicGroups" :key="groupIndex" class="terminal-topics-group">
              <div class="terminal-name">{{ group.terminalName }}</div>
              
              <div class="topic-list">
                <div v-for="(topic, key) in group.topics" :key="key" class="topic-item">
                  <span class="topic-type">{{ key }}</span>
                  <span class="topic-full" :title="topic">{{ topic }}</span>
                  <button 
                    class="topic-action" 
                    @click="onSubscribeTopic(topic)" 
                    :disabled="subscribing || subscribedTopics.includes(topic)"
                  >
                    {{ subscribedTopics.includes(topic) ? '已订阅' : '订阅' }}
                  </button>
                </div>
              </div>
            </div>
            
            <div class="topics-actions">
              <button class="control-btn" @click="onSubscribeAllTopics" :disabled="subscribing || !mqttConnected">
                订阅全部主题
              </button>
              <button class="control-btn" @click="onUnsubscribeAllTopics" :disabled="subscribing || !mqttConnected || subscribedTopics.length === 0">
                取消全部订阅
              </button>
            </div>
          </div>
        </div>
        
        <!-- 消息列表 -->
        <div class="messages-section">
          <div class="messages-header">
            <h4>消息列表</h4>
            <div>
              <button 
                class="default-btn small-btn"
                @click="onClearMessages" 
                :disabled="messages.length === 0"
              >
                清空消息
              </button>
            </div>
          </div>
          
          <div class="messages-container">
            <div v-if="isLoading" class="loading-indicator">加载中...</div>
            <template v-else-if="messages.length > 0">
              <div 
                v-for="(msg, index) in messages" 
                :key="index" 
                class="message-item"
              >
                <div class="message-header">
                  <span class="message-time">{{ formatTime(msg.timestamp) }}</span>
                  <div v-if="msg.topic" class="topic-label">{{ formatTopic(msg.topic) }}</div>
                  <div v-if="msg.qos !== undefined" class="qos-label">QoS {{ msg.qos }}</div>
                  <div v-if="msg.retain" class="retain-label">保留</div>
                </div>
                <div class="message-content">
                  <pre>{{ formatMessageContent(msg.content) }}</pre>
                </div>
              </div>
            </template>
            <div v-else class="empty-state">暂无消息</div>
          </div>
        </div>
      </div>
      
      <!-- MQTT凭证对话框 -->
      <div v-if="credentialsDialogVisible" class="dialog-overlay">
        <div class="dialog-container">
          <div class="dialog-header">
            <h3>MQTT连接凭证</h3>
            <button class="close-btn" @click="closeCredentialsDialog">×</button>
          </div>
          <div class="dialog-body">
            <template v-if="credentials">
              <div class="credentials-content">
                <div class="credentials-item">
                  <strong>用户名:</strong> {{ credentials.username }}
                </div>
                <div class="credentials-item">
                  <strong>密码:</strong> {{ credentials.password }}
                </div>
                <div class="credentials-item">
                  <strong>主题:</strong> 
                  <div class="topic-value">{{ credentials.topic }}</div>
                </div>
              </div>
            </template>
          </div>
          <div class="dialog-footer">
            <button class="default-btn" @click="closeCredentialsDialog">关闭</button>
            <button class="primary-btn" @click="copyCredentials">复制凭证</button>
          </div>
        </div>
      </div>
      
      <!-- 参数设置对话框 -->
      <div v-if="settingsDialogVisible" class="dialog-overlay">
        <div class="dialog-container">
          <div class="dialog-header">
            <h3>MQTT参数设置</h3>
            <button class="close-btn" @click="closeSettingsDialog">×</button>
          </div>
          <div class="dialog-body">
            <div class="settings-form">
              <div class="form-item">
                <label>用户名:</label>
                <input type="text" v-model="settingsForm.username" placeholder="输入MQTT用户名" />
              </div>
              <div class="form-item">
                <label>密码:</label>
                <input type="password" v-model="settingsForm.password" placeholder="输入MQTT密码" />
              </div>
              <div class="form-item">
                <label>主题:</label>
                <textarea v-model="settingsForm.topic" placeholder="输入要订阅的主题" rows="2"></textarea>
              </div>
            </div>
          </div>
          <div class="dialog-footer">
            <button class="default-btn" @click="closeSettingsDialog">取消</button>
            <button 
              class="primary-btn" 
              @click="applySettings" 
              :disabled="applying"
            >
              {{ applying ? '应用中...' : '应用设置' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, defineComponent } from 'vue';

export default defineComponent({
  name: 'MqttDetailMonitor',
  props: {
    mqttConnected: {
      type: Boolean,
      default: false
    },
    isSubscribed: {
      type: Boolean,
      default: false
    },
    subscribedTopics: {
      type: Array,
      default: () => []
    },
    messages: {
      type: Array,
      default: () => []
    },
    apiLogs: {
      type: Array,
      default: () => []
    },
    credentials: {
      type: Object,
      default: () => null
    },
    currentUrl: {
      type: String,
      default: ''
    },
    parsedUrlParams: {
      type: Object,
      default: () => null
    },
    isLoading: {
      type: Boolean,
      default: false
    },
    subscribing: {
      type: Boolean,
      default: false
    },
    applying: {
      type: Boolean,
      default: false
    }
  },
  emits: [
    'subscribe-topic',
    'unsubscribe-topic',
    'subscribe-all',
    'unsubscribe-all',
    'clear-messages',
    'clear-api-logs',
    'toggle-subscription',
    'show-credentials',
    'show-settings',
    'copy-credentials',
    'apply-settings'
  ],
  setup(props, { emit }) {
    // Dialog visibility states
    const credentialsDialogVisible = ref(false);
    const settingsDialogVisible = ref(false);
    
    // Settings form data
    const settingsForm = ref({
      username: '',
      password: '',
      topic: ''
    });
    
    // 事件处理函数
    const onSubscribeTopic = (topic) => {
      emit('subscribe-topic', topic);
    };
    
    const onUnsubscribeTopic = (topic) => {
      emit('unsubscribe-topic', topic);
    };
    
    const onSubscribeAllTopics = () => {
      emit('subscribe-all');
    };
    
    const onUnsubscribeAllTopics = () => {
      emit('unsubscribe-all');
    };
    
    const onClearMessages = () => {
      emit('clear-messages');
    };
    
    const onClearApiLogs = () => {
      emit('clear-api-logs');
    };
    
    const onToggleSubscription = () => {
      emit('toggle-subscription');
    };
    
    const onShowCredentials = () => {
      credentialsDialogVisible.value = true;
    };
    
    const onShowSettings = () => {
      // Initialize settings form with current values
      if (props.credentials) {
        settingsForm.value.username = props.credentials.username || '';
        settingsForm.value.password = props.credentials.password || '';
        settingsForm.value.topic = props.credentials.topic || '';
      }
      settingsDialogVisible.value = true;
    };
    
    const closeCredentialsDialog = () => {
      credentialsDialogVisible.value = false;
    };
    
    const closeSettingsDialog = () => {
      settingsDialogVisible.value = false;
    };
    
    const copyCredentials = () => {
      emit('copy-credentials');
    };
    
    const applySettings = () => {
      emit('apply-settings', settingsForm.value);
      closeSettingsDialog();
    };
    
    // 工具函数
    const formatTime = (timestamp) => {
      const date = new Date(timestamp);
      return date.toLocaleTimeString() + '.' + date.getMilliseconds().toString().padStart(3, '0');
    };
    
    const formatTopic = (topic) => {
      if (!topic) return '';
      return topic.length > 300 ? topic.substring(0, 300) + '...' : topic;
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
    
    // 判断是否为JSON值
    const isJsonValue = (value) => {
      return typeof value === 'object' && value !== null;
    };
    
    // 格式化JSON参数
    const formatJsonParam = (param) => {
      return JSON.stringify(param, null, 2);
    };
    
    return {
      credentialsDialogVisible,
      settingsDialogVisible,
      settingsForm,
      onSubscribeTopic,
      onUnsubscribeTopic,
      onSubscribeAllTopics,
      onUnsubscribeAllTopics,
      onClearMessages,
      onClearApiLogs,
      onToggleSubscription,
      onShowCredentials,
      onShowSettings,
      closeCredentialsDialog,
      closeSettingsDialog,
      copyCredentials,
      applySettings,
      formatTime,
      formatTopic,
      formatMessageContent,
      isJsonValue,
      formatJsonParam
    };
  }
});
</script>

<style scoped>
/* URL参数显示区域样式 */
.url-params-card {
  margin-bottom: 15px;
  background-color: white;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.url-params-content {
  padding: 10px;
  background-color: #f5f7fa;
  overflow-x: auto;
}

.url-params-text {
  margin: 0;
  padding: 10px;
  background-color: #2c3e50;
  color: #e6e6e6;
  border-radius: 4px;
  font-family: monospace;
  font-size: 12px;
  line-height: 1.4;
  white-space: pre-wrap;
  word-break: break-all;
}

.card-header {
  padding: 10px 15px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #ebeef5;
  background-color: #f5f7fa;
}

.card-header h3 {
  margin: 0;
  font-size: 16px;
  color: #303133;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.default-btn, .primary-btn, .success-btn {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.3s;
}

.default-btn {
  background-color: #f4f4f5;
  color: #606266;
}

.default-btn:hover {
  background-color: #e9e9eb;
}

.primary-btn {
  background-color: #409eff;
  color: white;
}

.primary-btn:hover {
  background-color: #66b1ff;
}

.success-btn {
  background-color: #67c23a;
  color: white;
}

.success-btn:hover {
  background-color: #85ce61;
}

.small-btn {
  padding: 4px 8px;
  font-size: 11px;
}

/* API日志卡片样式 */
.api-logs-card {
  margin-bottom: 15px;
  background-color: white;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  overflow: hidden;
}

.api-logs-content {
  padding: 10px;
  background-color: #f5f7fa;
  max-height: 500px;
  overflow-y: auto;
}

.empty-logs {
  padding: 20px;
  text-align: center;
  color: #909399;
  font-style: italic;
}

.api-logs-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.api-log-item {
  background-color: #fff;
  border-radius: 4px;
  padding: 12px;
  border-left: 3px solid #409eff;
}

.api-log-error {
  border-left-color: #f56c6c;
}

.api-log-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 8px;
  gap: 8px;
}

.api-log-time {
  font-size: 12px;
  color: #909399;
}

.api-log-url {
  font-weight: bold;
  color: #303133;
  margin-right: auto;
}

.api-log-method {
  background-color: #e1f3ff;
  color: #409eff;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: bold;
}

.api-log-status {
  background-color: #f0f9eb;
  color: #67c23a;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 12px;
}

.status-error {
  background-color: #fef0f0;
  color: #f56c6c;
}

.api-log-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.api-log-section {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.api-log-label {
  font-weight: bold;
  color: #606266;
  font-size: 12px;
}

.api-log-content {
  background-color: #f8f8f8;
  padding: 8px;
  border-radius: 4px;
  margin: 0;
  font-size: 12px;
  max-height: 200px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-all;
}

.api-log-error-details {
  background-color: #fef0f0;
  padding: 4px 8px;
  border-radius: 4px;
}

.api-log-error-details .api-log-label {
  color: #f56c6c;
}

/* MQTT监控卡片样式 */
.mqtt-card {
  background-color: white;
  border-radius: 4px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);
  overflow: hidden;
  margin-bottom: 15px;
}

/* 状态栏样式 */
.status-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  padding: 10px;
  background-color: #f5f7fa;
  border-bottom: 1px solid #e4e7ed;
}

.status-group {
  display: flex;
  align-items: center;
  margin-right: 20px;
}

.status-label {
  font-weight: bold;
  margin-right: 5px;
}

.status-value {
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 0.9em;
}

.connected {
  background-color: #67c23a;
  color: white;
}

.disconnected {
  background-color: #f56c6c;
  color: white;
}

.subscribed {
  background-color: #409eff;
  color: white;
}

.unsubscribed {
  background-color: #909399;
  color: white;
}

.controls {
  display: flex;
  flex-wrap: wrap;
  margin-left: auto;
}

.control-btn {
  margin-left: 8px;
  padding: 5px 10px;
  background-color: #409eff;
  color: white;
  border: none;
  border-radius: 3px;
  cursor: pointer;
  transition: all 0.3s;
}

.control-btn:hover {
  background-color: #66b1ff;
}

.control-btn:disabled {
  background-color: #c0c4cc;
  cursor: not-allowed;
}

/* 主题管理区域样式 */
.topics-management {
  display: flex;
  padding: 10px;
  background-color: #f9f9fa;
  border-bottom: 1px solid #e4e7ed;
  overflow-x: auto;
}

.topics-section {
  flex: 1;
  min-width: 300px;
  margin-right: 10px;
  background-color: white;
  border-radius: 4px;
  padding: 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.topics-section h3 {
  margin-top: 0;
  margin-bottom: 10px;
  font-size: 14px;
  color: #606266;
  border-bottom: 1px solid #ebeef5;
  padding-bottom: 5px;
}

.topic-list {
  max-height: 150px;
  overflow-y: auto;
}

.topic-item {
  display: flex;
  align-items: center;
  padding: 5px 0;
  border-bottom: 1px solid #f2f2f2;
}

.topic-name {
  font-weight: bold;
  margin-right: 10px;
  min-width: 100px;
}

.topic-full {
  flex: 1;
  color: #909399;
  font-size: 0.9em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.topic-action {
  background-color: #409eff;
  color: white;
  border: none;
  border-radius: 3px;
  padding: 2px 8px;
  cursor: pointer;
  margin-left: 10px;
}

.topic-action:disabled {
  background-color: #c0c4cc;
  cursor: not-allowed;
}

.empty-list {
  color: #909399;
  text-align: center;
  padding: 20px 0;
  font-style: italic;
}

.messages-section {
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #ebeef5;
}

.messages-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.messages-header h4 {
  margin: 0;
  font-size: 16px;
  font-weight: 500;
}

.messages-container {
  border: 1px solid #ebeef5;
  border-radius: 4px;
  padding: 10px;
  max-height: 500px;
  overflow-y: auto;
}

.loading-indicator, .empty-state {
  padding: 20px;
  text-align: center;
  color: #909399;
}

.message-item {
  padding: 12px;
  margin-bottom: 12px;
  border-radius: 4px;
  background-color: #f9f9f9;
  border-left: 3px solid #409EFF;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}

.message-time {
  color: #909399;
  font-size: 13px;
}

.topic-label, .qos-label, .retain-label {
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
}

.topic-label {
  background-color: #f4f4f5;
  color: #909399;
}

.qos-label {
  background-color: #e1f3ff;
  color: #409eff;
}

.retain-label {
  background-color: #fdf5e6;
  color: #e6a23c;
}

.message-content {
  background-color: white;
  padding: 8px;
  border-radius: 4px;
  overflow-x: auto;
}

.message-content pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
}

/* URL参数结构化显示 */
.structured-url-params {
  margin: 0;
  padding: 10px;
  background-color: #2c3e50;
  color: #e6e6e6;
  border-radius: 4px;
  font-family: monospace;
  font-size: 12px;
  line-height: 1.4;
}

.param-item {
  display: flex;
  padding: 6px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.param-item:last-child {
  border-bottom: none;
}

.param-name {
  font-weight: bold;
  color: #42b983;
  width: 180px;
  padding-right: 10px;
  flex-shrink: 0;
}

.param-value {
  flex: 1;
  word-break: break-all;
}

.param-value pre {
  margin: 0;
  white-space: pre-wrap;
}

.json-value {
  color: #ffcc5c;
}

/* 终端主题分组样式 */
.terminal-topics-group {
  margin-bottom: 16px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  overflow: hidden;
}

.terminal-name {
  padding: 8px 12px;
  background-color: #f5f7fa;
  font-weight: 500;
  color: #606266;
  border-bottom: 1px solid #ebeef5;
}

.topic-type {
  font-weight: 500;
  margin-right: 10px;
  min-width: 120px;
  padding: 2px 8px;
  border-radius: 4px;
  background-color: #f0f2f5;
  color: #606266;
  font-size: 12px;
}

.topics-actions {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.section-divider {
  display: flex;
  align-items: center;
  margin: 20px 0;
  color: #606266;
}

.section-divider:before,
.section-divider:after {
  content: "";
  flex: 1;
  border-bottom: 1px solid #dcdfe6;
}

.section-divider span {
  padding: 0 16px;
  font-weight: 500;
}

/* 原始MQTT内容容器 */
.original-mqtt-content {
  padding: 20px;
  background-color: #f8f9fa;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
  margin-top: 20px;
}
</style> 