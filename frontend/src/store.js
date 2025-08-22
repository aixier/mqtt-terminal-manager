import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from './api'

// 环境相关的状态
export const useEnvironmentStore = defineStore('environment', () => {
  const currentEnvironment = ref(null)
  const environments = ref([])
  const isLoading = ref(false)
  // 本地保存的环境密码映射，key是环境name，value是密码
  const environmentPasswords = ref({})
  
  const isConnected = computed(() => !!currentEnvironment.value)
  
  // 加载所有环境
  async function loadEnvironments() {
    try {
      isLoading.value = true
      const response = await api.getEnvironments()
      
      // 将服务器返回的环境数据与本地保存的密码合并
      environments.value = response.environments.map(env => {
        // 如果有本地保存的密码，则添加到环境数据中
        if (environmentPasswords.value[env.name]) {
          return {
            ...env,
            password: environmentPasswords.value[env.name]
          }
        }
        return env
      })
      
      return true
    } catch (error) {
      console.error('加载环境失败:', error)
      return false
    } finally {
      isLoading.value = false
    }
  }
  
  // 设置当前环境
  function setCurrentEnvironment(environment) {
    currentEnvironment.value = environment
  }
  
  // 添加新环境
  async function addEnvironment(environmentData) {
    try {
      // 保存密码到本地存储
      if (environmentData.password) {
        environmentPasswords.value[environmentData.name] = environmentData.password
      }
      
      // 创建用于发送到服务器的数据（实际上后端会处理）
      const serverData = { ...environmentData }
      
      // 调用API创建环境
      await api.createEnvironment(serverData)
      
      // 刷新环境列表
      await loadEnvironments()
      return true
    } catch (error) {
      console.error('添加环境失败:', error)
      throw error
    }
  }
  
  // 更新环境
  async function updateEnvironment(environmentData) {
    try {
      // 保存密码到本地存储
      if (environmentData.password) {
        environmentPasswords.value[environmentData.name] = environmentData.password
      }
      
      // 创建用于发送到服务器的数据（实际上后端会处理）
      const serverData = { ...environmentData }
      
      // 调用API更新环境
      await api.updateEnvironment(serverData)
      
      // 刷新环境列表
      await loadEnvironments()
      return true
    } catch (error) {
      console.error('更新环境失败:', error)
      throw error
    }
  }
  
  // 删除环境
  async function deleteEnvironment(name) {
    try {
      // 调用API删除环境
      await api.deleteEnvironment(name)
      
      // 删除本地保存的密码
      if (environmentPasswords.value[name]) {
        delete environmentPasswords.value[name]
      }
      
      // 刷新环境列表
      await loadEnvironments()
      return true
    } catch (error) {
      console.error('删除环境失败:', error)
      throw error
    }
  }
  
  return {
    currentEnvironment,
    environments,
    isLoading,
    isConnected,
    loadEnvironments,
    setCurrentEnvironment,
    addEnvironment,
    updateEnvironment,
    deleteEnvironment
  }
})

// 用户认证相关的状态
export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('token') || '')
  const user = ref(null)
  
  const isAuthenticated = computed(() => !!token.value)
  
  // 登录
  async function login(credentials) {
    try {
      const response = await api.login(credentials)
      const authToken = response.access_token
      
      // 保存token
      token.value = authToken
      localStorage.setItem('token', authToken)
      
      // 添加token到axios默认头
      api.setAuthHeader(authToken)
      
      return true
    } catch (error) {
      console.error('登录失败:', error)
      return false
    }
  }
  
  // 登出
  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('token')
    api.removeAuthHeader()
  }
  
  // 初始化认证状态
  function initAuth() {
    const savedToken = localStorage.getItem('token')
    if (savedToken) {
      token.value = savedToken
      api.setAuthHeader(savedToken)
    }
  }
  
  return {
    token,
    user,
    isAuthenticated,
    login,
    logout,
    initAuth
  }
})

// 队列管理相关的状态
export const useQueueStore = defineStore('queue', () => {
  const queues = ref([])
  const isLoading = ref(false)
  
  // 加载队列列表
  async function loadQueues() {
    try {
      isLoading.value = true
      const response = await api.getQueues()
      queues.value = response
      return true
    } catch (error) {
      console.error('加载队列失败:', error)
      return false
    } finally {
      isLoading.value = false
    }
  }
  
  // 创建队列
  async function createQueue(queueData) {
    try {
      const response = await api.createQueue(queueData)
      await loadQueues()
      return response
    } catch (error) {
      console.error('创建队列失败:', error)
      throw error
    }
  }
  
  // 删除队列
  async function deleteQueue(name, vhost = '/') {
    try {
      await api.deleteQueue(name, vhost)
      await loadQueues()
      return true
    } catch (error) {
      console.error('删除队列失败:', error)
      throw error
    }
  }
  
  return {
    queues,
    isLoading,
    loadQueues,
    createQueue,
    deleteQueue
  }
})

// 交换机管理相关的状态
export const useExchangeStore = defineStore('exchange', () => {
  const exchanges = ref([])
  const isLoading = ref(false)
  
  // 加载交换机列表
  async function loadExchanges() {
    try {
      isLoading.value = true
      const response = await api.getExchanges()
      exchanges.value = response
      return true
    } catch (error) {
      console.error('加载交换机失败:', error)
      return false
    } finally {
      isLoading.value = false
    }
  }
  
  // 创建交换机
  async function createExchange(exchangeData) {
    try {
      const response = await api.createExchange(exchangeData)
      await loadExchanges()
      return response
    } catch (error) {
      console.error('创建交换机失败:', error)
      throw error
    }
  }
  
  // 删除交换机
  async function deleteExchange(name, vhost = '/') {
    try {
      await api.deleteExchange(name, vhost)
      await loadExchanges()
      return true
    } catch (error) {
      console.error('删除交换机失败:', error)
      throw error
    }
  }
  
  return {
    exchanges,
    isLoading,
    loadExchanges,
    createExchange,
    deleteExchange
  }
})

// 绑定管理相关的状态
export const useBindingStore = defineStore('binding', () => {
  const bindings = ref([])
  const isLoading = ref(false)
  
  // 加载绑定列表
  async function loadBindings() {
    try {
      isLoading.value = true
      const response = await api.getBindings()
      bindings.value = response.data
      return true
    } catch (error) {
      console.error('加载绑定失败:', error)
      return false
    } finally {
      isLoading.value = false
    }
  }
  
  // 创建绑定
  async function createBinding(bindingData) {
    try {
      await api.createBinding(bindingData)
      await loadBindings()
      return true
    } catch (error) {
      console.error('创建绑定失败:', error)
      throw error
    }
  }
  
  // 删除绑定
  async function deleteBinding(source, destination, props) {
    try {
      await api.deleteBinding(source, destination, props)
      await loadBindings()
      return true
    } catch (error) {
      console.error('删除绑定失败:', error)
      throw error
    }
  }
  
  return {
    bindings,
    isLoading,
    loadBindings,
    createBinding,
    deleteBinding
  }
})

// Topic管理相关的状态
export const useTopicStore = defineStore('topic', () => {
  const topics = ref([])
  const isLoading = ref(false)
  const currentTopic = ref(null)
  
  // 加载Topic列表
  async function loadTopics() {
    try {
      isLoading.value = true
      const response = await api.getTopics()
      topics.value = response
      return true
    } catch (error) {
      console.error('加载Topic失败:', error)
      return false
    } finally {
      isLoading.value = false
    }
  }
  
  // 获取单个Topic
  async function getTopic(id) {
    try {
      const response = await api.getTopic(id)
      currentTopic.value = response
      return currentTopic.value
    } catch (error) {
      console.error(`获取Topic详情失败: ${id}`, error)
      throw error
    }
  }
  
  // 创建Topic
  async function createTopic(topicData) {
    try {
      const response = await api.createTopic(topicData)
      await loadTopics()
      return response
    } catch (error) {
      console.error('创建Topic失败:', error)
      // 确保错误信息正确传递
      if (error.detail) {
        throw new Error(error.detail)
      } else {
        throw error
      }
    }
  }
  
  // 更新Topic
  async function updateTopic(id, topicData) {
    try {
      const response = await api.updateTopic(id, topicData)
      await loadTopics()
      return response
    } catch (error) {
      console.error('更新Topic失败:', error)
      throw error
    }
  }
  
  // 删除Topic
  async function deleteTopic(id) {
    try {
      await api.deleteTopic(id)
      await loadTopics()
      return true
    } catch (error) {
      console.error('删除Topic失败:', error)
      throw error
    }
  }
  
  return {
    topics,
    currentTopic,
    isLoading,
    loadTopics,
    getTopic,
    createTopic,
    updateTopic,
    deleteTopic
  }
}) 