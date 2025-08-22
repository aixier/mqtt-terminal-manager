import axios from 'axios';

/**
 * 获取养号助手任务状态信息
 * @param {string} userId - 用户ID
 * @param {string} [taskId] - 可选的任务ID，用于过滤特定任务
 * @returns {Promise<object>} - 返回任务状态信息
 */
export const getYangHaoTaskInfo = async (userId, agentId = 'douyin-yanghaozhushou-channel-chrome-extension') => {
  try {
    // 基础URL，生产环境中可从环境变量获取
    const baseUrl = import.meta.env.VITE_YANGHAO_API_HOST || 'http://127.0.0.1:8009';
    console.log(`[YangHaoAPI] 开始请求任务信息，userId: ${userId}，agentId: ${agentId}，baseUrl: ${baseUrl}`);
    
    // 构建完整的API URL
    const apiUrl = `${baseUrl}/task/info`;
    console.log(`[YangHaoAPI] 完整请求URL: ${apiUrl}`);
    
    // 构建请求体
    const requestData = {
      user_id: userId,
      agent_id: agentId
    };
    
    // 发送请求
    const startTime = Date.now();
    const response = await axios.post(apiUrl, requestData);
    const endTime = Date.now();
    
    // 记录请求结果
    console.log(`[YangHaoAPI] 请求成功，耗时: ${endTime - startTime}ms`, {
      status: response.status,
      statusText: response.statusText,
      data: response.data
    });
    
    // 返回响应数据
    return response.data;
  } catch (error) {
    // 详细记录错误信息
    console.error('[YangHaoAPI] 获取任务信息失败:', {
      userId,
      agentId,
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
 * 获取养号维护结果数据
 * @param {string} taskId - 任务ID
 * @param {object} apiConfig - API配置信息
 * @returns {Promise<object>} - 返回养号维护结果数据
 */
export const getMaintenanceResult = async (taskId, apiConfig) => {
  try {
    if (!taskId || !apiConfig || !apiConfig.baseUrl || !apiConfig.maintenancePath) {
      throw new Error('缺少必要的请求参数');
    }
    
    // 构建完整的API URL
    const requestUrl = `${apiConfig.baseUrl}${apiConfig.maintenancePath}`;
    console.log(`[YangHaoAPI] 请求养号维护结果，taskId: ${taskId}，URL: ${requestUrl}`);
    
    // 构建请求体
    const requestData = {
      task_id: taskId
    };
    
    // 发送请求
    const startTime = Date.now();
    const response = await axios.post(requestUrl, requestData);
    const endTime = Date.now();
    
    // 记录请求结果
    console.log(`[YangHaoAPI] 获取养号维护结果成功，耗时: ${endTime - startTime}ms`, {
      status: response.status,
      statusText: response.statusText,
      data: response.data
    });
    
    // 返回响应数据
    return response.data;
  } catch (error) {
    // 详细记录错误信息
    console.error('[YangHaoAPI] 获取养号维护结果失败:', {
      taskId,
      apiConfig,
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
 * 过滤特定任务ID的数据
 * @param {object} taskData - 原始任务数据
 * @param {string} taskId - 任务ID
 * @returns {object} - 过滤后的数据
 */
export const filterTaskById = (taskData, taskId) => {
  if (!taskData || !taskData.data || !taskId) {
    return taskData;
  }
  
  const result = { ...taskData };
  
  // 过滤任务列表
  if (result.data.tasks && Array.isArray(result.data.tasks)) {
    result.data.tasks = result.data.tasks.filter(task => task.task_id === taskId);
  }
  
  // 过滤终端任务列表
  if (result.data.terminal_tasks && Array.isArray(result.data.terminal_tasks)) {
    result.data.terminal_tasks = result.data.terminal_tasks.filter(task => task.task_id === taskId);
  }
  
  return result;
};

export default {
  getYangHaoTaskInfo,
  filterTaskById,
  getMaintenanceResult
}; 