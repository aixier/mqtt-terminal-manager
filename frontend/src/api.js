import axios from 'axios'
import { API_URL, API_TIMEOUT } from './config'

// 确保URL包含/api前缀
const getUrl = (path) => {
  // 如果是完整URL，确保路径正确
  if (API_URL.includes('http')) {
    const url = new URL(path, API_URL);
    // 如果API_URL不以/api结尾，且path不以/api开头，则添加/api
    if (!API_URL.endsWith('/api') && !path.startsWith('/api')) {
      return `${API_URL}/api${path.startsWith('/') ? path : '/' + path}`;
    }
    return `${API_URL}${path.startsWith('/') ? path : '/' + path}`;
  }
  // 如果是相对路径，直接返回
  return path;
};

// 创建axios实例
const apiClient = axios.create({
  baseURL: API_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json'
  }
})

// 请求拦截器
apiClient.interceptors.request.use(
  config => {
    // 修改请求URL确保包含/api
    if (!config.url.startsWith('/api') && !API_URL.endsWith('/api')) {
      config.url = `/api${config.url.startsWith('/') ? config.url : '/' + config.url}`;
    }
    
    console.log('API请求: ', config.method.toUpperCase(), config.baseURL + config.url);
    
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
apiClient.interceptors.response.use(
  response => {
    // 只返回响应数据
    return response.data
  },
  error => {
    // 处理错误
    if (error.response) {
      // 服务器返回错误
      const status = error.response.status
      
      // 401未授权，清除token并跳转到登录页
      if (status === 401) {
        localStorage.removeItem('token')
        window.location.href = '/login'
      }
      
      return Promise.reject(error.response.data)
    } else if (error.request) {
      // 请求发出但没有收到响应
      return Promise.reject({ message: '服务器无响应，请检查网络连接' })
    } else {
      // 请求配置出错
      return Promise.reject({ message: '请求配置错误' })
    }
  }
)

// API函数
const api = {
  // 认证相关
  login(credentials) {
    return apiClient.post('/auth/login', credentials)
  },
  
  // Token相关
  setAuthHeader(token) {
    apiClient.defaults.headers.common['Authorization'] = `Bearer ${token}`
  },
  
  removeAuthHeader() {
    delete apiClient.defaults.headers.common['Authorization']
  },
  
  // 环境管理
  getEnvironments() {
    return apiClient.get('/environments')
  },
  
  createEnvironment(data) {
    return apiClient.post('/environments', data)
  },
  
  updateEnvironment(data) {
    return apiClient.put(`/environments/${data.name}`, data)
  },
  
  deleteEnvironment(name) {
    return apiClient.delete(`/environments/${name}`)
  },
  
  // 总览
  getOverview() {
    return apiClient.get('/overview')
  },
  
  // 队列管理
  getQueues(vhost = '/') {
    return apiClient.get('/queues', { params: { vhost } })
  },
  
  getQueue(name, vhost = '/') {
    return apiClient.get(`/queues/${name}`, { params: { vhost } })
  },
  
  createQueue(data) {
    return apiClient.post('/queues', data)
  },
  
  deleteQueue(name, vhost = '/') {
    return apiClient.delete(`/queues/${name}`, { params: { vhost } })
  },
  
  // 交换机管理
  getExchanges(vhost = '/') {
    return apiClient.get('/exchanges', { params: { vhost } })
  },
  
  getExchange(name, vhost = '/') {
    return apiClient.get(`/exchanges/${name}`, { params: { vhost } })
  },
  
  createExchange(data) {
    return apiClient.post('/exchanges', data)
  },
  
  deleteExchange(name, vhost = '/') {
    return apiClient.delete(`/exchanges/${name}`, { params: { vhost } })
  },
  
  // 绑定管理
  getBindings(vhost = '/') {
    return apiClient.get('/bindings', { params: { vhost } })
  },
  
  getQueueBindings(queue, vhost = '/') {
    return apiClient.get(`/queues/${queue}/bindings`, { params: { vhost } })
  },
  
  createBinding(data) {
    return apiClient.post('/bindings', data)
  },
  
  deleteBinding(source, destination, routingKey = '', vhost = '/', destinationType = 'queue') {
    return apiClient.delete('/bindings', { 
      params: { 
        source, 
        destination, 
        routing_key: routingKey, 
        vhost, 
        destination_type: destinationType 
      } 
    })
  },
  
  // 消息管理
  publishMessage(data) {
    return apiClient.post('/messages/publish', data)
  },
  
  getMessages(queue, count = 5, requeue = true, vhost = '/') {
    return apiClient.get(`/messages/${queue}`, { 
      params: { count, requeue, vhost } 
    })
  },
  
  // 节点监控
  getNodes() {
    return apiClient.get('/nodes')
  },
  
  getNode(name) {
    return apiClient.get(`/nodes/${name}`)
  },
  
  // Topic管理
  getTopics() {
    return apiClient.get('/topics')
  },
  
  getTopic(id) {
    return apiClient.get(`/topics/${id}`)
  },
  
  createTopic(data) {
    return apiClient.post('/topics', data)
  },
  
  updateTopic(id, data) {
    return apiClient.put(`/topics/${id}`, data)
  },
  
  deleteTopic(id) {
    return apiClient.delete(`/topics/${id}`)
  },
  
  // 主题列表相关
  getAllTopics(params = {}) {
    return apiClient.get('/all-topics', { params })
  },
  
  // MQTT消息发布
  publishMqttMessage(topic, payload, qos = 0, retain = false) {
    return apiClient.post('/mqtt/publish', { topic, payload, qos, retain })
  },
  
  // MQTT订阅相关
  subscribeMqttTopic(topic, qos = 0) {
    return apiClient.post('/mqtt/subscribe', { topic, qos })
  },
  
  unsubscribeMqttTopic(topic) {
    return apiClient.post('/mqtt/unsubscribe', { topic })
  },
  
  // 获取唯一主题路径
  getUniqueTopicPaths(params = {}) {
    return apiClient.get('/topic-messages/unique-topics', { params })
  }
}

export default api 