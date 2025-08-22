import mqtt from 'mqtt'
import { ref, watch } from 'vue'

// MQTT默认配置 - 从环境变量获取值，如果未设置则使用默认值
const MQTT_CONFIG = {
  // 主机配置
  HOST: import.meta.env.VITE_MQTT_HOST || '8.130.13.226',
  
  // 端口配置
  MQTT_PORT: parseInt(import.meta.env.VITE_MQTT_PORT || '8843'),        // MQTT直连端口 (TCP)
  MQTT_PORT_PROD: parseInt(import.meta.env.VITE_MQTT_PORT_PROD || '8943'),   // 生产环境MQTT直连端口
  WS_PORT: parseInt(import.meta.env.VITE_MQTT_WS_PORT || '8845'),          // MQTT WebSocket端口
  WS_PORT_PROD: parseInt(import.meta.env.VITE_MQTT_WS_PORT_PROD || '8945'),     // 生产环境WebSocket端口
  
  // 路径和认证配置
  PATH: import.meta.env.VITE_MQTT_PATH || '/ws',            // WebSocket路径
  USERNAME: import.meta.env.VITE_MQTT_USERNAME || 'admin',
  PASSWORD: import.meta.env.VITE_MQTT_PASSWORD || 'admin20250110',
  
  // 连接配置
  RECONNECT_DELAY: parseInt(import.meta.env.VITE_MQTT_RECONNECT_DELAY || '5000'),
  MAX_RETRIES: parseInt(import.meta.env.VITE_MQTT_MAX_RETRIES || '3'),
  
  // 是否使用WebSocket
  USE_WEBSOCKETS: import.meta.env.VITE_MQTT_USE_WEBSOCKETS !== 'false', // 默认为true
  
  // 环境
  IS_PRODUCTION: import.meta.env.PROD || import.meta.env.VITE_APP_ENV === 'production'
}

// 根据环境自动选择正确的端口
if (MQTT_CONFIG.IS_PRODUCTION) {
  MQTT_CONFIG.ACTIVE_MQTT_PORT = MQTT_CONFIG.MQTT_PORT_PROD;
  MQTT_CONFIG.ACTIVE_WS_PORT = MQTT_CONFIG.WS_PORT_PROD;
  console.log('MQTT服务使用生产环境配置');
} else {
  MQTT_CONFIG.ACTIVE_MQTT_PORT = MQTT_CONFIG.MQTT_PORT;
  MQTT_CONFIG.ACTIVE_WS_PORT = MQTT_CONFIG.WS_PORT;
  console.log('MQTT服务使用测试环境配置');
}

class MQTTService {
  constructor() {
    this.client = null
    this.clientId = null
    this.connected = ref(false)
    this.subscriptions = new Map()
    this.messageListeners = new Map()
    this.retryCount = 0
    this.reconnectTimer = null
    this.credentials = null
    this.connectionWatchers = new Set() // 新增：存储连接状态观察者
  }

  // 连接到MQTT Broker
  connect(credentials) {
    // 保存传入的凭证，如果有的话
    if (credentials) {
      this.credentials = credentials;
    }
    
    if (this.client) {
      return Promise.resolve(this.client)
    }

    return new Promise((resolve, reject) => {
      try {
        // 生成随机客户端ID
        this.clientId = `web_${Date.now()}_${Math.random().toString(16).substr(2, 8)}`
        
        // 使用传入的凭证或默认配置
        const username = this.credentials?.username || MQTT_CONFIG.USERNAME;
        const password = this.credentials?.password || MQTT_CONFIG.PASSWORD;
        
        // 根据连接方式决定URL和options
        let url, options
        
        if (MQTT_CONFIG.USE_WEBSOCKETS) {
          // WebSocket连接 (备用方案)
          url = `ws://${MQTT_CONFIG.HOST}:${MQTT_CONFIG.ACTIVE_WS_PORT}${MQTT_CONFIG.PATH}`
          options = {
            username: username,
            password: password,
            clientId: this.clientId,
            clean: true,
            keepalive: 30,
            reconnectPeriod: 3000, // 启用自动重连，每3秒尝试一次
            protocolId: 'MQTT',
            protocolVersion: 4,
            connectTimeout: 20000  // 连接超时10秒
          }
        } else {
          // 直连方式 (测试证明这种方式工作正常)
          url = `mqtt://${MQTT_CONFIG.HOST}:${MQTT_CONFIG.ACTIVE_MQTT_PORT}`
          options = {
            username: username,
            password: password,
            clientId: this.clientId,
            clean: true,
            keepalive: 60,
            reconnectPeriod: 0 // 自己处理重连
          }
        }

        console.log(`MQTT连接中... 使用${MQTT_CONFIG.USE_WEBSOCKETS ? 'WebSocket' : '直连'}方式`)
        console.log(`连接URL: ${url}`)
        console.log(`使用凭证 - 用户名: ${username}, 密码: ${password ? '已设置' : '未设置'}`)
        this.client = mqtt.connect(url, options)

        // 连接成功事件
        this.client.on('connect', () => {
          console.log('MQTT连接成功')
          this.connected.value = true
          this.retryCount = 0
          
          // 重新订阅主题
          this.resubscribe()
          resolve(this.client)
        })

        // 错误事件
        this.client.on('error', (err) => {
          console.error('MQTT连接错误:', err)
          // 不立即拒绝，让mqtt库的自动重连机制处理
          if (err.code === 'ECONNREFUSED' || err.code === 'ETIMEDOUT') {
            console.log('连接被拒绝或超时，等待自动重连...')
          } else {
            reject(err)  // 其他错误才拒绝
          }
        })

        // 关闭事件
        this.client.on('close', () => {
          console.log('MQTT连接已关闭')
          this.connected.value = false
          
          // 如果启用了自动重连，不再手动处理重连
          if (options.reconnectPeriod === 0) {
            this.handleReconnect()
          } else {
            console.log('等待mqtt库自动重连...')
          }
        })

        // 添加更多事件监听
        this.client.on('reconnect', () => {
          console.log('MQTT正在尝试重连...')
        })
        
        this.client.on('disconnect', (packet) => {
          console.log('MQTT断开连接:', packet)
        })
        
        this.client.on('offline', () => {
          console.log('MQTT客户端离线')
        })
        
        // 订阅确认事件
        this.client.on('subscribe', (packet) => {
          console.log('订阅确认:', packet)
        })

        // 消息事件
        this.client.on('message', (topic, message) => {
          try {
            // 尝试将消息解析为JSON
            const parsedMessage = JSON.parse(message.toString())
            this.handleMessage(topic, parsedMessage)
          } catch (e) {
            // 如果不是JSON，则以字符串方式处理
            this.handleMessage(topic, message.toString())
          }
        })
      } catch (error) {
        console.error('MQTT连接失败:', error)
        reject(error)
      }
    })
  }

  // 处理重连
  handleReconnect() {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
    }

    if (this.retryCount < MQTT_CONFIG.MAX_RETRIES) {
      this.retryCount += 1
      console.log(`MQTT尝试重连 (${this.retryCount}/${MQTT_CONFIG.MAX_RETRIES})...`)
      
      this.reconnectTimer = setTimeout(() => {
        this.connect()
          .catch(err => {
            console.error('MQTT重连失败:', err)
          })
      }, MQTT_CONFIG.RECONNECT_DELAY)
    } else {
      console.error('MQTT连接失败，达到最大重试次数')
    }
  }

  // 订阅主题 - 测试证明斜杠格式和点格式都可以工作
  subscribe(topic, callback, qos = 0) {
    console.log(`订阅主题: ${topic}，QoS: ${qos}`)
    
    return this.connect()
      .then(() => {
        if (!this.subscriptions.has(topic)) {
          console.log(`发送订阅请求: ${topic}`)
          // 添加订阅选项
          const subscribeOptions = { qos: qos }
          this.client.subscribe(topic, subscribeOptions, (err, granted) => {
            if (err) {
              console.error(`订阅失败: ${topic}`, err)
            } else {
              console.log(`订阅成功: ${topic}`, granted)
              this.subscriptions.set(topic, true)
              
              // 添加消息监听器
              if (!this.messageListeners.has(topic)) {
                this.messageListeners.set(topic, new Set())
              }
              
              if (callback) {
                this.messageListeners.get(topic).add(callback)
              }
            }
          })
        } else {
          // 主题已订阅，只添加新的回调
          if (!this.messageListeners.has(topic)) {
            this.messageListeners.set(topic, new Set())
          }
          
          if (callback) {
            this.messageListeners.get(topic).add(callback)
          }
        }
        
        return true
      })
      .catch(err => {
        console.error(`订阅主题失败: ${topic}`, err)
        throw err
      })
  }

  // 取消订阅主题
  unsubscribe(topic, callback) {
    if (this.client && this.subscriptions.has(topic)) {
      console.log(`取消订阅主题: ${topic}`)
      this.client.unsubscribe(topic)
      this.subscriptions.delete(topic)
      
      // 移除特定的回调
      if (callback && this.messageListeners.has(topic)) {
        this.messageListeners.get(topic).delete(callback)
        if (this.messageListeners.get(topic).size === 0) {
          this.messageListeners.delete(topic)
        }
      } else if (!callback) {
        // 移除所有回调
        this.messageListeners.delete(topic)
      }
    }
  }

  // 重新订阅之前的主题
  resubscribe() {
    for (const topic of this.subscriptions.keys()) {
      console.log(`重新订阅主题: ${topic}`)
      this.client.subscribe(topic)
    }
  }

  // 发布消息
  publish(topic, message, options = {}) {
    console.log(`发布消息到: ${topic}`)
    
    return this.connect()
      .then(() => {
        const messageStr = typeof message === 'object' ? JSON.stringify(message) : message
        this.client.publish(topic, messageStr, options)
        return true
      })
      .catch(err => {
        console.error(`发布消息失败: ${topic}`, err)
        throw err
      })
  }

  // 处理接收到的消息
  handleMessage(topic, message) {
    console.log(`收到消息: ${topic}`, message)
    
    // 调用注册的监听器
    if (this.messageListeners.has(topic)) {
      // 精确匹配的主题
      this.messageListeners.get(topic).forEach(callback => {
        try {
          callback(message, topic)
        } catch (err) {
          console.error('消息处理错误:', err)
        }
      })
      return
    }
    
    // 如果没有精确匹配，尝试通配符匹配
    for (const [subscribedTopic, callbacks] of this.messageListeners.entries()) {
      // 检查通配符主题匹配
      if (this.topicMatches(subscribedTopic, topic)) {
        console.log(`通配符匹配成功: 订阅的主题 "${subscribedTopic}" 匹配接收的主题 "${topic}"`)
        callbacks.forEach(callback => {
          try {
            callback(message, topic)
          } catch (err) {
            console.error('消息处理错误:', err)
          }
        })
      }
    }
  }
  
  // 检查主题是否匹配（支持通配符）
  topicMatches(subscription, receivedTopic) {
    // 如果是精确匹配
    if (subscription === receivedTopic) return true
    
    // 分解主题路径
    const subParts = subscription.split('/')
    const recParts = receivedTopic.split('/')
    
    // 如果层级不同，且订阅主题不以多层通配符结束
    if (subParts.length !== recParts.length && subParts[subParts.length - 1] !== '#') {
      return false
    }
    
    // 逐级比较
    for (let i = 0; i < subParts.length; i++) {
      // 单级通配符 + 匹配任何单层内容
      if (subParts[i] === '+') {
        continue
      }
      
      // 多层通配符 # 匹配剩余所有层级
      if (subParts[i] === '#') {
        return true
      }
      
      // 如果层级不匹配
      if (i >= recParts.length || subParts[i] !== recParts[i]) {
        return false
      }
    }
    
    // 所有层级都匹配
    return true
  }

  // 新增：监听连接状态变化
  watchConnection(callback) {
    if (typeof callback !== 'function') {
      console.error('监听连接状态变化的参数必须是函数');
      return null;
    }
    
    // 如果当前已连接，立即调用回调
    if (this.connected.value) {
      try {
        callback(true);
      } catch (error) {
        console.error('执行连接状态回调时出错:', error);
      }
    }
    
    // 使用Vue的watch来监听连接状态变化
    const unwatch = watch(this.connected, (newValue) => {
      try {
        callback(newValue);
      } catch (error) {
        console.error('执行连接状态回调时出错:', error);
      }
    });
    
    // 将取消监听函数存储，便于后续管理
    this.connectionWatchers.add(unwatch);
    
    // 返回取消监听的函数
    return () => {
      unwatch();
      this.connectionWatchers.delete(unwatch);
    };
  }

  // 修改disconnect方法，清理所有观察者
  disconnect() {
    if (this.client) {
      // 清除重连定时器
      if (this.reconnectTimer) {
        clearTimeout(this.reconnectTimer)
        this.reconnectTimer = null
      }
      
      // 清理所有连接状态观察者
      this.connectionWatchers.forEach(unwatch => {
        try {
          unwatch();
        } catch (error) {
          console.error('取消连接状态监听时出错:', error);
        }
      });
      this.connectionWatchers.clear();
      
      // 断开连接
      console.log('断开MQTT连接')
      this.client.end(true)
      this.client = null
      this.connected.value = false
      this.subscriptions.clear()
      this.messageListeners.clear()
    }
  }
}

// 导出单例
export default new MQTTService() 