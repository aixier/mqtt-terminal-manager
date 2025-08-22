import axios from 'axios';
import mqttService from './mqtt';

/**
 * 获取任务状态信息，确保MQTT连接已建立
 * @param {string} taskId - 任务ID
 * @param {number} [delay=0] - 延迟执行的时间(毫秒)
 * @param {number} [mqttTimeout=10000] - 等待MQTT连接的最大时间(毫秒)
 * @returns {Promise<object>} - 返回任务状态信息数组
 */
export const getTopicStatus = async (taskId, delay = 0, mqttTimeout = 10000) => {
  try {
    // 首先等待MQTT连接建立
    console.log('[TopicAPI] 等待MQTT连接建立...');
    const mqttConnected = await waitForMqttConnection(mqttTimeout);
    
    if (!mqttConnected) {
      console.warn('[TopicAPI] MQTT连接超时，继续获取任务状态但可能不同步');
    } else {
      console.log('[TopicAPI] MQTT连接已建立，准备获取任务状态');
    }
    
    // 如果指定了延迟，则等待指定的时间
    if (delay > 0) {
      console.log(`[TopicAPI] 延迟 ${delay}ms 后获取任务状态`);
      await new Promise(resolve => setTimeout(resolve, delay));
    }
    
    // 获取基础URL，如果环境变量未设置则使用空字符串
    const baseUrl = import.meta.env.VITE_TASK_STATUS_HOST || '';
    console.log(`[TopicAPI] 开始请求任务状态，taskId: ${taskId}，baseUrl: ${baseUrl}`);
    
    // 构建完整的API URL - 使用查询参数而非路径参数
    const apiUrl = `${baseUrl}/api/topic-statuses?task_id=${taskId}`;
    console.log(`[TopicAPI] 完整请求URL: ${apiUrl}`);
    
    // 发送请求
    const startTime = Date.now();
    const response = await axios.get(apiUrl);
    const endTime = Date.now();
    
    // 记录请求结果
    console.log(`[TopicAPI] 请求成功，耗时: ${endTime - startTime}ms`, {
      status: response.status,
      statusText: response.statusText,
      data: response.data
    });
    
    // 返回状态数组而不是单个状态对象
    if (response.data && response.data.statuses && Array.isArray(response.data.statuses)) {
      console.log(`[TopicAPI] 成功获取到 ${response.data.statuses.length} 个终端状态`);
      return response.data.statuses;
    } else {
      console.warn('[TopicAPI] 返回的数据结构不符合预期', response.data);
      return [];
    }
  } catch (error) {
    // 详细记录错误信息
    console.error('[TopicAPI] 获取任务状态信息失败:', {
      taskId,
      message: error.message,
      status: error.response?.status,
      statusText: error.response?.statusText,
      data: error.response?.data,
      stack: error.stack
    });
    
    // 重新抛出错误以便上层处理
    throw {
      message: error.message,
      status: error.response?.status,
      statusText: error.response?.statusText,
      data: error.response?.data
    };
  }
};

/**
 * 等待MQTT连接建立
 * @param {number} timeout - 最大等待时间(毫秒)
 * @returns {Promise<boolean>} - MQTT是否成功连接
 */
const waitForMqttConnection = (timeout = 10000) => {
  return new Promise((resolve) => {
    // 如果MQTT已连接，直接返回成功
    if (mqttService.connected && mqttService.connected.value === true) {
      console.log('[TopicAPI] MQTT已连接，无需等待');
      return resolve(true);
    }
    
    // 设置超时
    const timeoutId = setTimeout(() => {
      console.warn(`[TopicAPI] 等待MQTT连接超时(${timeout}ms)`);
      resolve(false);
    }, timeout);
    
    // 监听MQTT连接状态
    const unwatch = mqttService.watchConnection((connected) => {
      if (connected) {
        clearTimeout(timeoutId);
        unwatch();
        console.log('[TopicAPI] MQTT成功连接');
        resolve(true);
      }
    });
    
    // 如果无法添加监听（可能服务未初始化），设置一个备用检查
    if (!unwatch) {
      console.warn('[TopicAPI] 无法监听MQTT连接状态，使用轮询检查');
      
      const checkInterval = setInterval(() => {
        if (mqttService.connected && mqttService.connected.value === true) {
          clearTimeout(timeoutId);
          clearInterval(checkInterval);
          console.log('[TopicAPI] 轮询检测到MQTT已连接');
          resolve(true);
        }
      }, 500);
      
      // 确保间隔检查也会在超时后清除
      setTimeout(() => clearInterval(checkInterval), timeout);
    }
  });
};

export default {
  getTopicStatus
}; 