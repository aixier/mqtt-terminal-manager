/**
 * 抖音发布相关的辅助函数
 */
import { ElMessage } from 'element-plus';
import { getDouyinPublishTasks } from './douyin-publish-api';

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
 * 格式化时间
 * @param {string|Date} date 日期对象或日期字符串
 * @returns {string} 格式化后的时间字符串
 */
export const formatTime = (date) => {
  if (!date) return '';
  const dateObj = typeof date === 'string' ? new Date(date) : date;
  return dateObj.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  });
};

/**
 * 获取状态标签类型
 * @param {string} status 状态值
 * @returns {string} 状态标签类型
 */
export const getStatusTagType = (status) => {
  switch (status) {
    case 'completed':
      return 'success';
    case 'running':
      return 'info';
    case 'started':
      return 'warning';
    case 'queued':
      return 'primary';
    case 'failed':
      return 'danger';
    default:
      return 'info';
  }
};

/**
 * 翻译状态名称
 * @param {string} status 状态英文名
 * @returns {string} 状态中文名
 */
export const translateStatus = (status) => {
  const statusMap = {
    'queued': '队列中',
    'started': '已开始',
    'running': '执行中',
    'completed': '已完成',
    'failed': '失败'
  };
  return statusMap[status] || status;
};

/**
 * 是否为视频URL
 * @param {string} url URL链接
 * @returns {boolean} 是否为视频URL
 */
export const isVideoUrl = (url) => {
  if (!url) return false;
  return url.toLowerCase().endsWith('.mp4') || 
         url.toLowerCase().endsWith('.webm') || 
         url.toLowerCase().endsWith('.mov');
};

/**
 * 从API获取抖音发布任务信息
 * @param {string} userId 用户ID
 * @param {Array} apiLogs 日志数组
 * @returns {Promise<Object>} 任务数据对象
 */
export const fetchDouyinPublishData = async (userId, apiLogs = []) => {
  try {
    console.log('[DouyinPublish] 开始获取抖音发布任务数据，userId:', userId);
    
    // 准备请求参数
    const agentId = 'douyin-publish-chrome-extension';
    
    // 记录请求到apiLogs
    const requestTime = new Date();
    const apiUrl = `${import.meta.env.VITE_PUBLISH_API_HOST || 'http://127.0.0.1:8009'}/task/info`;
    
    addApiLog({
      url: apiUrl,
      method: 'POST',
      request: { user_id: userId, agent_id: agentId },
      timestamp: requestTime,
      status: '请求中...'
    }, apiLogs);
    
    // 发送请求
    const response = await getDouyinPublishTasks(userId, agentId);
    
    // 添加成功日志
    addApiLog({
      url: apiUrl,
      method: 'POST',
      request: { user_id: userId, agent_id: agentId },
      response: response,
      timestamp: new Date(),
      status: '200 OK',
      isError: false
    }, apiLogs);
    
    console.log('[DouyinPublish] 获取抖音发布任务数据成功:', response);
    ElMessage.success('获取抖音发布任务数据成功');
    
    return processPublishData(response);
  } catch (error) {
    console.error('[DouyinPublish] 获取抖音发布任务数据失败:', error);
    
    // 添加错误日志
    addApiLog({
      url: `${import.meta.env.VITE_PUBLISH_API_HOST || 'http://127.0.0.1:8009'}/task/info`,
      method: 'POST',
      request: { user_id: userId, agent_id: 'douyin-publish-chrome-extension' },
      response: null,
      error: error.message || error.toString(),
      timestamp: new Date(),
      isError: true,
      status: error.status || '请求失败'
    }, apiLogs);
    
    ElMessage.error('获取抖音发布任务数据失败: ' + (error.message || '未知错误'));
    return {
      tasks: [],
      terminalTasks: [],
      summary: null
    };
  }
};

/**
 * 处理抖音发布数据
 * @param {Object} response API返回的响应对象
 * @returns {Object} 处理后的数据
 */
export const processPublishData = (response) => {
  console.log('[DouyinPublish] 处理抖音发布任务数据:', response);
  
  if (!response || !response.data) {
    console.warn('[DouyinPublish] 无效的响应数据');
    return {
      tasks: [],
      terminalTasks: [],
      summary: null
    };
  }
  
  try {
    const { tasks, terminal_tasks, summary } = response.data;
    
    // 处理任务列表
    const processedTasks = tasks ? tasks.map(task => {
      return {
        ...task,
        // 添加附加信息
        formattedStartTime: formatTime(task.start_time),
        formattedCompletedTime: formatTime(task.completed_time),
        statusType: getStatusTagType(task.status),
        statusText: translateStatus(task.status)
      };
    }) : [];
    
    // 处理终端任务列表
    const processedTerminalTasks = terminal_tasks ? terminal_tasks.map(task => {
      return {
        ...task,
        // 添加附加信息
        formattedStartTime: formatTime(task.start_time),
        formattedCompletedTime: formatTime(task.completed_time),
        statusType: getStatusTagType(task.status),
        statusText: translateStatus(task.status),
        // 处理元数据
        parsedMeta: task.meta ? (typeof task.meta === 'string' ? JSON.parse(task.meta) : task.meta) : {},
        // 处理消息
        parsedMessage: task.message ? (typeof task.message === 'string' ? JSON.parse(task.message) : task.message) : ''
      };
    }) : [];
    
    // 按时间排序终端任务，最新的排在前面
    const sortedTerminalTasks = [...processedTerminalTasks].sort((a, b) => {
      const timeA = a.completed_time || a.start_time || '';
      const timeB = b.completed_time || b.start_time || '';
      return new Date(timeB) - new Date(timeA);
    });
    
    return {
      tasks: processedTasks,
      terminalTasks: sortedTerminalTasks,
      summary: summary
    };
  } catch (error) {
    console.error('[DouyinPublish] 处理抖音发布任务数据失败:', error);
    return {
      tasks: [],
      terminalTasks: [],
      summary: null,
      error: error.message || '处理数据出错'
    };
  }
}; 