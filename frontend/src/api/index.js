import axios from 'axios';

// 配置基础URL
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

// 创建axios实例
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  }
});

// 添加请求拦截器
apiClient.interceptors.request.use(
  config => {
    // 从localStorage获取token
    const token = localStorage.getItem('token');
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  error => {
    return Promise.reject(error);
  }
);

// API函数
export default {
  // 登录
  login(credentials) {
    return apiClient.post('/auth/login', credentials);
  },

  // 环境管理
  getEnvironments() {
    return apiClient.get('/environments');
  },

  // 主题相关
  getTopics() {
    return apiClient.get('/topics');
  },

  // 获取所有主题（用于调试器）
  getAllTopics(params) {
    return apiClient.get('/all-topics', { params });
  },

  // 获取主题状态
  getTopicStatus(taskId) {
    return apiClient.get(`/topic-statuses/${taskId}`);
  },

  // 根据终端ID获取主题状态
  getTopicStatusesByTerminalId(terminalId) {
    return apiClient.get(`/topic-statuses/terminal/${terminalId}`);
  },

  // 根据代理ID获取主题状态
  getTopicStatusesByAgentId(agentId) {
    return apiClient.get(`/topic-statuses/agent/${agentId}`);
  },

  // 获取唯一主题路径（新接口）
  getUniqueTopicPaths(params) {
    return apiClient.get('/topic-messages/unique-topics', { params })
      .then(response => response.data);
  },

  // MQTT消息发布
  publishMqttMessage(data) {
    return apiClient.post('/mqtt/publish', data);
  },

  // MQTT主题订阅
  subscribeMqttTopic(data) {
    return apiClient.post('/mqtt/subscribe', data);
  },

  // MQTT取消订阅
  unsubscribeMqttTopic(data) {
    return apiClient.post('/mqtt/unsubscribe', data);
  }
}; 