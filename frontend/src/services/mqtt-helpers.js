/**
 * MQTT监控相关的辅助函数
 */
import { ElMessage } from 'element-plus';
import axios from 'axios';
import { getTopicStatus } from './topic-api';

/**
 * 从主题中提取终端ID
 * @param {string} topic MQTT主题
 * @returns {string|null} 提取的终端ID或null
 */
export const extractTerminalId = (topic) => {
  if (!topic) return null;
  
  // 从主题字符串中提取最后一段作为终端ID
  const parts = topic.split('/');
  return parts[parts.length - 1];
};

/**
 * 获取终端名称
 * @param {string} terminalId 终端ID
 * @param {Object} credentials MQTT凭证对象
 * @param {string} topic 可选的主题
 * @returns {string} 终端名称
 */
export const getTerminalName = (terminalId, credentials, topic = null) => {
  if (!terminalId) return '';
  
  const matchingGroup = credentials?.topicGroups?.find(group => {
    return extractTerminalId(group.topics.task_reply_topics) === terminalId;
  });
  
  return matchingGroup?.terminalName || `终端 ${terminalId.substring(0, 8)}...`;
};

/**
 * 从URL参数中提取任务参数和API配置
 * @param {Object} taskParams 当前任务参数
 * @param {Object} apiConfig 当前API配置
 * @param {Object} statusData 状态数据(可选)
 * @returns {Object} 包含提取结果的对象
 */
export const extractParamsFromUrl = (taskParams, apiConfig, statusData = null) => {
  console.log('[MqttHelpers] 开始解析URL参数，初始值:', { 
    taskParams, 
    apiConfig, 
    statusData,
    url: window.location.href
  });

  // 尝试从状态消息中提取任务ID
  if (statusData?.taskId) {
    if (!taskParams) taskParams = {};
    taskParams.taskId = statusData.taskId;
    console.log('[MqttHelpers] 从状态消息提取taskId:', taskParams.taskId);
  }
  
  const urlParams = new URLSearchParams(window.location.search);
  console.log('[MqttHelpers] URL参数列表:', Object.fromEntries(urlParams.entries()));
  
  // 提取taskParams
  if (!taskParams || !taskParams.user_id) {
    const taskParamsStr = urlParams.get('taskParams');
    console.log('[MqttHelpers] 从URL获取的taskParams参数:', taskParamsStr);
    
    if (taskParamsStr) {
      try {
        const urlTaskParams = JSON.parse(decodeURIComponent(taskParamsStr));
        console.log('[MqttHelpers] 解析后的taskParams:', urlTaskParams);
        
        taskParams = taskParams ? 
          { ...urlTaskParams, taskId: taskParams.taskId } : 
          urlTaskParams;
      } catch (e) {
        console.error('[MqttHelpers] 解析URL中的taskParams失败:', e);
      }
    }
  }
  
  // 提取apiConfig
  if (!apiConfig) {
    const apiConfigStr = urlParams.get('apiConfig');
    console.log('[MqttHelpers] 从URL获取的apiConfig参数:', apiConfigStr);
    
    if (apiConfigStr) {
      try {
        apiConfig = JSON.parse(decodeURIComponent(apiConfigStr));
        console.log('[MqttHelpers] 解析后的apiConfig:', apiConfig);
      } catch (e) {
        console.error('[MqttHelpers] 解析URL中的apiConfig失败:', e);
      }
    }
  }
  
  const result = {
    taskParams,
    apiConfig,
    hasTaskParams: Boolean(taskParams?.taskId),
    hasApiConfig: Boolean(apiConfig)
  };
  
  console.log('[MqttHelpers] URL参数解析结果:', result);
  return result;
};

/**
 * 格式化时间
 * @param {Date} date 日期对象
 * @returns {string} 格式化后的时间字符串
 */
export const formatTime = (date) => {
  return date.toLocaleTimeString() + '.' + date.getMilliseconds().toString().padStart(3, '0');
};

/**
 * 格式化消息内容
 * @param {any} content 消息内容
 * @returns {string} 格式化后的内容
 */
export const formatMessageContent = (content) => {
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

/**
 * 添加API日志
 * @param {Object} log 日志对象
 * @param {Array} apiLogs 日志数组
 */
export const addApiLog = (log, apiLogs) => {
  // 限制日志数量，最多保存50条
  if (apiLogs.length >= 50) {
    apiLogs.pop();
  }
  apiLogs.unshift(log);
};

/**
 * 从API获取任务状态
 * @param {string} statusTaskId 任务ID
 * @param {Array} apiLogs 日志数组
 * @returns {Promise<Object>} 状态对象
 */
export const fetchTopicStatus = async (statusTaskId, apiLogs) => {
  try {
    console.log(`获取任务状态: ${statusTaskId}`);
    
    addApiLog({
      url: `${import.meta.env.VITE_TASK_STATUS_HOST}/api/topic-statuses?task_id=${statusTaskId}`,
      method: 'GET',
      request: { taskId: statusTaskId },
      timestamp: new Date(),
      status: '请求中...'
    }, apiLogs);
    
    const statusList = await getTopicStatus(statusTaskId);
    
    addApiLog({
      url: `${import.meta.env.VITE_TASK_STATUS_HOST}/api/topic-statuses?task_id=${statusTaskId}`,
      method: 'GET',
      request: { taskId: statusTaskId },
      response: { statuses: statusList },
      timestamp: new Date(),
      status: '200 OK',
      isError: false
    }, apiLogs);
    
    // 如果没有状态，返回空
    if (!statusList || statusList.length === 0) {
      console.log('没有找到任何终端状态');
      return null;
    }
    
    console.log(`成功获取到 ${statusList.length} 个终端状态`);
    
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
      console.log(`返回最新的终端状态，更新时间: ${mainStatusList[0].updated_at}`);
      return { 
        statuses: mainStatusList,
        // 兼容旧代码，也返回最新状态的属性
        ...mainStatusList[0]
      };
    }
    
    return null;
  } catch (error) {
    console.error('获取任务状态失败:', error);
    addApiLog({
      url: `${import.meta.env.VITE_TASK_STATUS_HOST}/api/topic-statuses?task_id=${statusTaskId}`,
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

/**
 * 获取客资数据
 * @param {Object} params 请求参数
 * @param {Array} apiLogs 日志数组
 * @param {Array} clientData 客资数据数组
 * @returns {Promise<void>}
 */
export const fetchClientData = async (params, apiLogs, clientData) => {
  const { 
    taskParams, 
    apiConfig, 
    specificTaskId, 
    terminalId, 
    setLoading 
  } = params;
  
  if (!taskParams || !apiConfig) {
    console.warn('没有任务参数或API配置，无法获取客资数据');
    
    addApiLog({
      url: '客资数据获取',
      method: 'ERROR',
      request: { specificTaskId, terminalId },
      response: null,
      error: '没有任务参数或API配置，无法获取客资数据',
      timestamp: new Date(),
      isError: true
    }, apiLogs);
    
    return null;
  }
  
  // 构建请求参数，使用特定任务ID或默认任务ID
  const requestParams = {
    user_id: taskParams.user_id,
    start_time: taskParams.start_time,
    end_time: taskParams.end_time,
    request_id: `req_${Date.now()}`,
    taskId: specificTaskId || taskParams.taskId
  };
  
  // 请求URL
  const requestUrl = `${apiConfig.baseUrl}${apiConfig.clientPath}`;
  
  try {
    if (setLoading) setLoading(true);
    
    // 开始获取数据前，先清空现有数据
    clientData.splice(0, clientData.length);
    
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
    }, apiLogs);
    
    // 处理响应
    if (response.data && response.data.success && response.data.data && response.data.data.data) {
      // 添加数据
      const newData = response.data.data.data;
      newData.forEach(item => clientData.push(item));
      
      ElMessage.success(`成功获取 ${newData.length} 条客资数据`);
      console.log(`已获取最新客资数据: ${newData.length} 条`);
      return newData;
    } else {
      ElMessage.warning(`未获取到${terminalId ? ('终端 ' + terminalId + ' 的') : ''}客资数据或数据为空`);
      return [];
    }
  } catch (error) {
    console.error('获取客资数据失败:', error);
    ElMessage.error('获取客资数据失败');
    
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
    }, apiLogs);
    
    return null;
  } finally {
    if (setLoading) setLoading(false);
  }
}; 