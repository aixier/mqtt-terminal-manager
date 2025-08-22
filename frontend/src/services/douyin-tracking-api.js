import axios from 'axios';

/**
 * 获取抖音数据监测任务信息
 * @param {string} userId - 用户ID
 * @param {string} agentId - 代理ID，默认为抖音数据监测扩展
 * @param {string} taskId - 任务ID，可选参数
 * @returns {Promise<object>} - 返回任务状态和数据信息
 */
export const getDouyinTrackingTasks = async (userId, agentId = 'douyin-data-tracking-chrome-extension', taskId = null) => {
  try {
    // 获取基础URL，如果环境变量未设置则使用默认值
    const baseUrl = import.meta.env.VITE_TRACKING_API_HOST || 'http://127.0.0.1:8009';
    console.log(`[DouyinTrackingAPI] 开始请求任务数据，userId: ${userId}，baseUrl: ${baseUrl}`);
    
    // 构建请求参数
    const requestData = {
      user_id: userId,
      agent_id: agentId
    };
    
    // 添加任务ID参数（如果提供）
    if (taskId) {
      requestData.task_id = taskId;
      console.log(`[DouyinTrackingAPI] 添加任务ID参数: ${taskId}`);
    }
    
    // 构建完整的API URL
    const apiUrl = `${baseUrl}/task/info`;
    console.log(`[DouyinTrackingAPI] 完整请求URL: ${apiUrl}`);
    
    // 发送请求
    const startTime = Date.now();
    const response = await axios.post(apiUrl, requestData);
    const endTime = Date.now();
    
    // 记录请求结果
    console.log(`[DouyinTrackingAPI] 请求成功，耗时: ${endTime - startTime}ms`, {
      status: response.status,
      statusText: response.statusText,
      data: response.data
    });
    
    return response.data;
  } catch (error) {
    // 详细记录错误信息
    console.error('[DouyinTrackingAPI] 获取抖音数据监测任务信息失败:', {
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
  getDouyinTrackingTasks
}; 