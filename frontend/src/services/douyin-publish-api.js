import axios from 'axios';

/**
 * 获取抖音发布任务信息
 * @param {string} userId - 用户ID
 * @param {string} agentId - 代理ID，默认为抖音发布扩展
 * @param {Object} customConfig - 自定义API配置
 * @param {string} customConfig.baseUrl - 自定义基础URL
 * @param {string} customConfig.maintenancePath - 自定义请求路径
 * @param {string} taskId - 可选的任务ID，用于筛选特定任务
 * @returns {Promise<object>} - 返回任务状态和数据信息
 */
export const getDouyinPublishTasks = async (userId, agentId = 'douyin-publish-chrome-extension', customConfig = null, taskId = null) => {
  try {
    // 获取基础URL，优先使用自定义配置，其次使用环境变量，最后使用默认值
    const baseUrl = customConfig?.baseUrl || import.meta.env.VITE_PUBLISH_API_HOST || 'http://127.0.0.1:8009';
    
    // 获取API路径，优先使用自定义配置，其次使用默认值
    const apiPath = customConfig?.maintenancePath || '/task/info';
    
    console.log(`[DouyinPublishAPI] 开始请求任务数据，userId: ${userId}${taskId ? '，taskId: ' + taskId : ''}，baseUrl: ${baseUrl}, apiPath: ${apiPath}`);
    
    // 构建请求参数
    const requestData = {
      user_id: userId,
      agent_id: agentId
    };

    // 如果提供了任务ID，则添加到请求参数中
    if (taskId) {
      requestData.task_id = taskId;
    }
    
    // 构建完整的API URL
    const apiUrl = `${baseUrl}${apiPath}`;
    console.log(`[DouyinPublishAPI] 完整请求URL: ${apiUrl}`, requestData);
    
    // 发送请求
    const startTime = Date.now();
    const response = await axios.post(apiUrl, requestData);
    const endTime = Date.now();
    
    // 记录请求结果
    console.log(`[DouyinPublishAPI] 请求成功，耗时: ${endTime - startTime}ms`, {
      status: response.status,
      statusText: response.statusText,
      data: response.data
    });
    
    return response.data;
  } catch (error) {
    // 详细记录错误信息
    console.error('[DouyinPublishAPI] 获取抖音发布任务信息失败:', {
      userId,
      agentId,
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

export default {
  getDouyinPublishTasks
}; 