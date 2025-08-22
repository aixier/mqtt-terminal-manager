/**
 * 抖音数据监测相关的辅助函数
 */
import { ElMessage } from 'element-plus';
import { getDouyinTrackingTasks } from './douyin-tracking-api';
import axios from 'axios';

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
 * 提取终端ID
 * @param {string} terminalId 终端ID
 * @returns {string} 格式化后的终端ID
 */
export const formatTerminalId = (terminalId) => {
  if (!terminalId) return '';
  
  // 只显示前8位后跟省略号
  return terminalId.substring(0, 8) + '...';
};

/**
 * 获取API基础URL
 * @returns {string} API基础URL
 */
const getApiBaseUrl = () => {
  try {
    // 尝试从URL参数中获取apiConfig
    const urlParams = new URLSearchParams(window.location.search);
    const apiConfigStr = urlParams.get('apiConfig');
    
    if (apiConfigStr) {
      try {
        const apiConfig = JSON.parse(decodeURIComponent(apiConfigStr));
        if (apiConfig && apiConfig.baseUrl) {
          console.log('[DouyinTracking] 使用URL中的API基础URL:', apiConfig.baseUrl);
          return apiConfig.baseUrl;
        }
      } catch (e) {
        console.error('[DouyinTracking] 解析URL中的apiConfig失败:', e);
      }
    }
    
    // 回退到环境变量
    const apiUrl = import.meta.env.VITE_TRACKING_API_HOST || process.env.VUE_APP_API_URL || 'http://localhost:3000/api';
    console.log('[DouyinTracking] 使用环境变量中的API基础URL:', apiUrl);
    return apiUrl;
  } catch (error) {
    console.error('[DouyinTracking] 获取API基础URL失败:', error);
    return 'http://localhost:3000/api';
  }
};

/**
 * 格式化时间 (HH:MM:SS)
 * @param {Date|string} date 日期对象或日期字符串
 * @returns {string} 格式化后的时间字符串
 */
export const formatTime = (date) => {
  if (!date) return '-';
  const d = new Date(date);
  return d.toLocaleTimeString('zh-CN', { hour12: false });
};

/**
 * 格式化日期时间 (YYYY-MM-DD HH:MM:SS)
 * @param {Date|string} date 日期对象或日期字符串
 * @returns {string} 格式化后的日期时间字符串
 */
export const formatDateTime = (date) => {
  if (!date) return '-';
  const d = new Date(date);
  return d.toLocaleString('zh-CN', { hour12: false });
};

/**
 * 格式化数字
 * @param {number} num 数字
 * @returns {string} 格式化后的数字字符串
 */
export const formatNumber = (num) => {
  if (num === undefined || num === null) return '0';
  return num.toString().replace(/(\d)(?=(\d{3})+(?!\d))/g, '$1,');
};

/**
 * 将抖音URL解析为用户ID
 * @param {string} url 抖音URL
 * @returns {string|null} 解析后的用户ID或null
 */
export const extractDouyinUserId = (url) => {
  if (!url) return null;
  
  try {
    // 尝试从URL中解析用户ID
    const regex = /\/user\/([^/?]+)/;
    const match = url.match(regex);
    return match ? match[1] : null;
  } catch (error) {
    console.error('解析抖音用户ID失败:', error);
    return null;
  }
};

/**
 * 从API获取抖音数据监测任务信息
 * @param {string} userId 用户ID
 * @param {string} agentId 代理ID
 * @param {Array} apiLogs 日志数组
 * @param {string} taskId 任务ID
 * @returns {Promise<Object>} 任务数据对象
 */
export const fetchDouyinTrackingData = async (userId, deviceId, apiLogs = [], taskId = null) => {
  try {
    // 获取基础URL
    const baseUrl = getApiBaseUrl();
    console.log('[DouyinTracking] 获取到API基础URL:', baseUrl);
    
    // 尝试从URL参数获取endpoint路径
    let endpoint = '/douyin-tracking';
    const urlParams = new URLSearchParams(window.location.search);
    const apiConfigStr = urlParams.get('apiConfig');
    
    if (apiConfigStr) {
      try {
        const apiConfig = JSON.parse(decodeURIComponent(apiConfigStr));
        if (apiConfig && apiConfig.maintenancePath) {
          endpoint = apiConfig.maintenancePath;
          console.log('[DouyinTracking] 使用URL中的API路径:', endpoint);
        }
      } catch (e) {
        console.error('[DouyinTracking] 解析URL中的apiConfig.maintenancePath失败:', e);
      }
    }
    
    // 构建完整API URL
    const apiUrl = `${baseUrl}${endpoint}`;
    console.log('[DouyinTracking] 完整API URL:', apiUrl);
    
    // 准备请求参数
    const requestData = {
      user_id: userId,
      agent_id: deviceId
    };
    
    // 添加task_id参数（如果提供）
    if (taskId) {
      requestData.task_id = taskId;
    }
    
    console.log('[DouyinTracking] 开始请求数据，参数:', requestData);
    
    // 记录请求到apiLogs
    const requestTime = new Date();
    apiLogs.unshift({
      type: 'request',
      url: apiUrl,
      method: 'POST',
      params: requestData,
      time: requestTime
    });
    
    console.log('[DouyinTracking] 发送POST请求中...');
    
    try {
      // 发送请求 - 使用POST方法，适应后端API设计
      const response = await axios.post(apiUrl, requestData);
      
      // 请求成功，记录响应
      console.log('[DouyinTracking] 请求成功，状态码:', response.status);
      console.log('[DouyinTracking] 响应数据:', response.data);
      
      // 记录响应到apiLogs
      apiLogs.unshift({
        type: 'response',
        url: apiUrl,
        status: response.status,
        data: response.data,
        time: new Date(),
        duration: new Date() - requestTime
      });
      
      return response.data;
    } catch (requestError) {
      // 请求失败，处理错误
      console.error('[DouyinTracking] 发送请求失败:', requestError);
      
      // 详细记录错误信息
      let errorDetail = {
        message: requestError.message
      };
      
      // 如果是axios错误，记录更多细节
      if (requestError.response) {
        errorDetail.status = requestError.response.status;
        errorDetail.statusText = requestError.response.statusText;
        errorDetail.data = requestError.response.data;
      }
      
      console.error('[DouyinTracking] 请求错误详情:', errorDetail);
      
      // 记录错误到apiLogs
      apiLogs.unshift({
        type: 'error',
        error: requestError.toString(),
        message: requestError.message,
        details: errorDetail,
        time: new Date()
      });
      
      throw requestError;
    }
  } catch (error) {
    // 记录错误
    console.error('[DouyinTracking] API请求过程中出现异常:', { 
      userId, 
      deviceId,
      taskId,
      error: error.message,
      stack: error.stack
    });
    
    apiLogs.unshift({
      type: 'error',
      error: error.toString(),
      message: error.message,
      time: new Date()
    });
    
    throw error;
  }
};

/**
 * 处理API返回的数据
 * @param {Object} response API响应对象
 * @returns {Object} 处理后的数据
 */
export const processTrackingData = (response) => {
  console.log('[DouyinTracking] 开始处理数据:', response);
  
  if (!response || !response.success) {
    console.warn('[DouyinTracking] 响应不成功或为空');
    return {
      userData: [],
      contentData: [],
      operationData: [],
      terminalTasks: [],
      taskStatus: null,
      error: response?.error || '数据不可用'
    };
  }
  
  try {
    // 新的响应结构处理
    if (response.data && response.data.terminal_tasks) {
      console.log('[DouyinTracking] 处理新版API响应结构');
      
      // 获取终端任务列表
      const terminalTasks = response.data.terminal_tasks || [];
      
      // 获取任务状态列表
      const tasks = response.data.tasks || [];
      
      // 按完成时间排序终端任务，最新的在前面
      const sortedTasks = [...terminalTasks].sort((a, b) => {
        // 优先按状态排序，完成的优先
        if (a.status === 'completed' && b.status !== 'completed') return -1;
        if (a.status !== 'completed' && b.status === 'completed') return 1;
        
        // 其次按完成时间或开始时间排序
        const aTime = a.completed_time || a.start_time;
        const bTime = b.completed_time || b.start_time;
        
        if (!aTime) return 1;
        if (!bTime) return -1;
        
        return new Date(bTime).getTime() - new Date(aTime).getTime();
      });
      
      console.log('[DouyinTracking] 排序后的终端任务:', sortedTasks);
      
      // 查找已完成的包含数据的任务
      const completedTask = sortedTasks.find(task => 
        task.status === 'completed' && 
        task.meta && 
        task.meta.data_tracking
      );
      
      // 如果找到了包含数据的完成任务
      if (completedTask && completedTask.meta && completedTask.meta.data_tracking) {
        const { userData, contentData, operationData } = completedTask.meta.data_tracking;
        
        console.log('[DouyinTracking] 提取的用户数据:', userData);
        console.log('[DouyinTracking] 提取的内容数据:', contentData);
        console.log('[DouyinTracking] 提取的操作数据:', operationData);
        
        return {
          userData: userData || [],
          contentData: contentData || [],
          operationData: operationData || [],
          terminalTasks: sortedTasks,
          taskStatus: tasks && tasks.length > 0 ? tasks[0] : null
        };
      }
      
      // 兜底逻辑：如果没有找到完成的任务或没有data_tracking数据
      // 查找任何一个包含data_tracking数据的任务
      const anyTaskWithData = sortedTasks.find(task => 
        task.meta && task.meta.data_tracking
      );
      
      if (anyTaskWithData && anyTaskWithData.meta && anyTaskWithData.meta.data_tracking) {
        const { userData, contentData, operationData } = anyTaskWithData.meta.data_tracking;
        
        return {
          userData: userData || [],
          contentData: contentData || [],
          operationData: operationData || [],
          terminalTasks: sortedTasks,
          taskStatus: tasks && tasks.length > 0 ? tasks[0] : null
        };
      }
      
      // 如果所有任务都没有数据，返回空结果
      console.warn('[DouyinTracking] 未找到包含data_tracking数据的任务');
      return {
        userData: [],
        contentData: [],
        operationData: [],
        terminalTasks: sortedTasks,
        taskStatus: tasks && tasks.length > 0 ? tasks[0] : null
      };
    } 
    // 兼容旧版结构
    else if (response.data) {
      console.log('[DouyinTracking] 尝试处理旧版API响应结构');
      
      // 兼容旧版结构：如果response.data直接包含tasks和terminal_tasks
      const tasks = response.data.tasks || [];
      const terminalTasks = response.data.terminal_tasks || [];
      const sortedTasks = [...terminalTasks].sort((a, b) => {
        // 优先按状态排序，完成的优先
        if (a.status === 'completed' && b.status !== 'completed') return -1;
        if (a.status !== 'completed' && b.status === 'completed') return 1;
        
        // 其次按完成时间或开始时间排序
        const aTime = a.completed_time || a.start_time;
        const bTime = b.completed_time || b.start_time;
        
        if (!aTime) return 1;
        if (!bTime) return -1;
        
        return new Date(bTime).getTime() - new Date(aTime).getTime();
      });
      
      const completedTask = sortedTasks.find(task => 
        task.status === 'completed' && 
        task.meta && 
        task.meta.data_tracking
      );
      
      if (completedTask && completedTask.meta && completedTask.meta.data_tracking) {
        const { userData, contentData, operationData } = completedTask.meta.data_tracking;
        
        return {
          userData: userData || [],
          contentData: contentData || [],
          operationData: operationData || [],
          terminalTasks: sortedTasks,
          taskStatus: tasks && tasks.length > 0 ? tasks[0] : null
        };
      }
      
      // 兜底处理
      return {
        userData: [],
        contentData: [],
        operationData: [],
        terminalTasks: sortedTasks,
        taskStatus: tasks && tasks.length > 0 ? tasks[0] : null
      };
    }
    
    // 如果数据完全不符合预期格式
    console.warn('[DouyinTracking] 响应数据格式不符合预期');
    return {
      userData: [],
      contentData: [],
      operationData: [],
      terminalTasks: [],
      taskStatus: null,
      error: '数据格式不符合预期'
    };
  } catch (error) {
    console.error('[DouyinTracking] 处理数据时出错:', error);
    return {
      userData: [],
      contentData: [],
      operationData: [],
      terminalTasks: [],
      taskStatus: null,
      error: error.message
    };
  }
};

/**
 * 获取操作数据统计
 * @param {Array} operationData 操作数据数组
 * @param {Array} contentData 内容数据数组
 * @returns {Object} 处理后的统计数据
 */
export const getOperationStats = (operationData, contentData = []) => {
  console.log('[DouyinTracking] 开始统计操作数据:', { operationData, contentData });
  
  if ((!operationData || operationData.length === 0) && (!contentData || contentData.length === 0)) {
    console.warn('[DouyinTracking] 操作数据和内容数据都为空');
    return {
      interactionData: [],
      contentData: [],
      otherData: [],
      videoStats: []
    };
  }
  
  try {
    // 处理API返回的新格式：每个项是一个包含单一键值对的对象
    // 将操作数据转换为键值对对象
    const dataMap = {};
    
    if (operationData && operationData.length > 0) {
      operationData.forEach(item => {
        const key = Object.keys(item)[0];
        const value = item[key];
        dataMap[key] = value;
      });
    }
    
    console.log('[DouyinTracking] 转换后的操作数据映射:', dataMap);
    
    // 处理内容数据，聚合视频统计
    const videoStats = [];
    let totalPlays = 0;
    let totalLikes = 0;
    let totalComments = 0;
    let totalShares = 0;
    let totalProfileVisits = 0;
    let avgCompletionRate = 0;
    let avgFiveSecCompletionRate = 0;
    
    if (contentData && contentData.length > 0) {
      console.log('[DouyinTracking] 开始处理内容数据，共', contentData.length, '条');
      
      // 计算数据汇总
      let completionRateSum = 0;
      let fiveSecCompletionRateSum = 0;
      let completionRateCount = 0;
      let fiveSecCompletionRateCount = 0;
      
      contentData.forEach(item => {
        // 累加各项数据
        totalPlays += Number(item.播放量 || 0);
        totalLikes += Number(item.点赞量 || 0);
        totalComments += Number(item.评论量 || 0);
        totalShares += Number(item.分享量 || 0);
        totalProfileVisits += Number(item.主页访问量 || 0);
        
        // 累加完播率数据
        if (item.完播率 !== undefined && item.完播率 !== null) {
          completionRateSum += Number(item.完播率);
          completionRateCount++;
        }
        
        // 累加5秒完播率数据
        if (item.五秒完播率 !== undefined && item.五秒完播率 !== null) {
          fiveSecCompletionRateSum += Number(item.五秒完播率);
          fiveSecCompletionRateCount++;
        }
        
        // 将每个视频添加到统计数组
        videoStats.push({
          title: item.标题 || `视频 ${videoStats.length + 1}`,
          status: item.状态 || '未知',
          plays: Number(item.播放量 || 0),
          likes: Number(item.点赞量 || 0),
          comments: Number(item.评论量 || 0),
          shares: Number(item.分享量 || 0),
          completionRate: Number(item.完播率 || 0),
          fiveSecCompletionRate: Number(item.五秒完播率 || 0),
          twoSecExitRate: Number(item.两秒跳出率 || 0),
          profileVisits: Number(item.主页访问量 || 0),
          followerIncrease: Number(item.粉丝增量 || 0),
          avgPlayDuration: Number(item.平均播放时长 || 0),
          publishTime: item.发布时间 || '未知'
        });
      });
      
      // 计算平均完播率
      if (completionRateCount > 0) {
        avgCompletionRate = completionRateSum / completionRateCount;
      }
      
      // 计算平均5秒完播率
      if (fiveSecCompletionRateCount > 0) {
        avgFiveSecCompletionRate = fiveSecCompletionRateSum / fiveSecCompletionRateCount;
      }
      
      // 将这些聚合数据也添加到dataMap中，以便在统计中使用
      if (!dataMap['总播放量'] && totalPlays > 0) dataMap['总播放量'] = totalPlays;
      if (!dataMap['总点赞'] && totalLikes > 0) dataMap['总点赞'] = totalLikes;
      if (!dataMap['总评论'] && totalComments > 0) dataMap['总评论'] = totalComments;
      if (!dataMap['总分享'] && totalShares > 0) dataMap['总分享'] = totalShares;
      if (!dataMap['总主页访问'] && totalProfileVisits > 0) dataMap['总主页访问'] = totalProfileVisits;
      if (!dataMap['平均完播率'] && avgCompletionRate > 0) dataMap['平均完播率'] = avgCompletionRate;
      if (!dataMap['平均五秒完播率'] && avgFiveSecCompletionRate > 0) dataMap['平均五秒完播率'] = avgFiveSecCompletionRate;
    }
    
    // 互动数据统计 - 首先查找特定关键字数据
    const interactionCounts = {
      comments: dataMap['作品评论'] || dataMap['评论量'] || dataMap['总评论'] || 0,
      likes: dataMap['作品点赞'] || dataMap['点赞量'] || dataMap['总点赞'] || 0,
      follows: dataMap['净增粉丝'] || 0,
      shares: dataMap['作品分享'] || dataMap['分享量'] || dataMap['总分享'] || 0,
      collects: dataMap['收藏量'] || 0
    };
    
    // 内容数据统计
    const contentCounts = {
      videoViews: dataMap['播放量'] || dataMap['总播放量'] || 0,
      profileViews: dataMap['主页访问量'] || dataMap['总主页访问'] || 0,
      searchActions: dataMap['搜索行为'] || 0,
      completionRate: dataMap['完播率'] || dataMap['平均完播率'] || 0,
      fiveSecCompletionRate: dataMap['五秒完播率'] || dataMap['平均五秒完播率'] || 0,
      
      // 额外追加的内容指标
      publishVideo: dataMap['发布视频'] || 0,
      publishImage: dataMap['发布图文'] || 0,
      publishPanorama: dataMap['发布全景视频'] || 0
    };
    
    // 其他数据统计
    const otherCounts = {
      totalOperations: operationData?.length || 0,
      totalFollowers: dataMap['总粉丝量'] || 0,
      totalVideos: contentData?.length || 0,
      totalPlays: dataMap['播放量'] || dataMap['总播放量'] || 0
    };
    
    console.log('[DouyinTracking] 统计结果:', {
      interactionCounts,
      contentCounts,
      otherCounts,
      videoStats
    });
    
    // 转换为数组格式，方便前端展示
    const interactionData = [
      { label: '评论', value: interactionCounts.comments, color: '#409EFF' },
      { label: '点赞', value: interactionCounts.likes, color: '#F56C6C' },
      { label: '关注', value: interactionCounts.follows, color: '#67C23A' },
      { label: '分享', value: interactionCounts.shares, color: '#E6A23C' },
      { label: '收藏', value: interactionCounts.collects, color: '#909399' }
    ].filter(item => item.value > 0); // 只保留有数据的项
    
    const contentDataItems = [
      { label: '视频浏览', value: contentCounts.videoViews, icon: 'video-camera' },
      { label: '个人主页', value: contentCounts.profileViews, icon: 'user' },
      { 
        label: '完播率', 
        value: contentCounts.completionRate * 100, 
        isPercentage: true, 
        icon: 'film' 
      },
      { 
        label: '5秒完播率', 
        value: contentCounts.fiveSecCompletionRate * 100, 
        isPercentage: true, 
        icon: 'timer' 
      },
      { label: '搜索行为', value: contentCounts.searchActions, icon: 'search' },
      { label: '发布视频', value: contentCounts.publishVideo, icon: 'video-play' },
      { label: '发布图文', value: contentCounts.publishImage, icon: 'picture' },
      { label: '发布全景', value: contentCounts.publishPanorama, icon: 'film' }
    ].filter(item => item.value > 0); // 只保留有数据的项
    
    const otherData = [
      { label: '总操作数', value: otherCounts.totalOperations, icon: 'data-analysis' },
      { label: '总粉丝量', value: otherCounts.totalFollowers, icon: 'user-filled' },
      { label: '视频数量', value: otherCounts.totalVideos, icon: 'video-camera' },
      { label: '总播放量', value: otherCounts.totalPlays, icon: 'video-play' }
    ].filter(item => item.value > 0); // 只保留有数据的项
    
    return {
      interactionData,
      contentData: contentDataItems,
      otherData,
      videoStats, // 新增视频统计数据
      rawData: dataMap // 返回原始数据映射，方便后续使用
    };
  } catch (error) {
    console.error('[DouyinTracking] 统计操作数据时出错:', error);
    return {
      interactionData: [],
      contentData: [],
      otherData: [],
      videoStats: [],
      error: error.message
    };
  }
};

/**
 * 获取图表颜色
 * @param {string} label 标签
 * @returns {string} 颜色值
 */
const getChartColor = (label) => {
  const colorMap = {
    '评论': '#409EFF',
    '点赞': '#F56C6C',
    '关注': '#67C23A',
    '分享': '#E6A23C',
    '收藏': '#909399',
    '视频浏览': '#409EFF',
    '个人主页': '#67C23A',
    '搜索行为': '#E6A23C',
    '发布视频': '#F56C6C',
    '发布图文': '#909399',
    '发布全景': '#FF9900',
    '完播率': '#36B368',
    '5秒完播率': '#FF9900'
  };
  
  return colorMap[label] || `hsl(${Math.random() * 360}, 70%, 60%)`;
};

/**
 * 获取图表数据
 * @param {Array} userData 用户数据
 * @param {Array} interactionData 互动数据
 * @param {Array} videoStats 视频统计数据（可选）
 * @returns {Object} 图表数据
 */
export const getChartData = (userData, interactionData, videoStats = []) => {
  console.log('[DouyinTracking] 准备图表数据:', {
    userData,
    interactionData,
    videoStats
  });
  
  // 互动数据图表
  const interactionLabels = interactionData.map(item => item.label);
  const interactionValues = interactionData.map(item => item.value);
  const interactionColors = interactionData.map(item => item.color || getChartColor(item.label));
  
  const interactionChartData = {
    labels: interactionLabels,
    datasets: [{
      data: interactionValues,
      backgroundColor: interactionColors,
      hoverOffset: 4
    }]
  };
  
  // 视频数据图表 (如果有视频统计数据)
  let videoChartData = null;
  
  if (videoStats && videoStats.length > 0) {
    const topVideos = videoStats.slice(0, 5); // 取前5个视频
    
    videoChartData = {
      labels: topVideos.map(v => v.title.substring(0, 15) + (v.title.length > 15 ? '...' : '')),
      datasets: [
        {
          label: '播放量',
          data: topVideos.map(v => v.plays),
          backgroundColor: 'rgba(75, 192, 192, 0.6)',
          borderColor: 'rgba(75, 192, 192, 1)',
          borderWidth: 1
        },
        {
          label: '点赞量',
          data: topVideos.map(v => v.likes),
          backgroundColor: 'rgba(255, 99, 132, 0.6)',
          borderColor: 'rgba(255, 99, 132, 1)',
          borderWidth: 1
        }
      ]
    };
  }
  
  return {
    interactionChartData,
    videoChartData
  };
};

/**
 * 将操作类型转换为可读文本
 * @param {string} type 操作类型
 * @returns {string} 可读文本
 */
export const getOperationTypeText = (type) => {
  const typeMap = {
    'comment': '评论',
    'like': '点赞',
    'follow': '关注',
    'share': '分享',
    'collect': '收藏',
    'view_video': '观看视频',
    'view_profile': '查看主页',
    'search': '搜索'
  };
  
  return typeMap[type] || type;
};

/**
 * 将状态转换为可读文本
 * @param {string} status 状态
 * @returns {string} 可读文本
 */
export const getStatusText = (status) => {
  const statusMap = {
    'success': '成功',
    'failed': '失败',
    'queued': '队列中',
    'started': '已开始',
    'running': '执行中',
    'completed': '已完成'
  };
  
  return statusMap[status] || status;
};

/**
 * 获取操作状态标签类型
 * @param {string} status 状态
 * @returns {string} 标签类型
 */
export const getOperationStatusTagType = (status) => {
  switch (status) {
    case 'success': return 'success';
    case 'failed': return 'danger';
    default: return 'info';
  }
};

/**
 * 获取用户数据展示项
 * @param {Array} userData 用户数据
 * @param {Object} statsData 统计数据
 * @returns {Array} 用户数据展示项
 */
export const getUserDataDisplayItems = (userData, statsData) => {
  console.log('[DouyinTracking] 处理用户数据展示:', userData, statsData);
  
  if (!userData || !Array.isArray(userData) || userData.length === 0) {
    console.warn('[DouyinTracking] 用户数据为空');
    return [];
  }
  
  try {
    const user = userData[0];
    
    // 准备展示项
    const displayItems = [
      { label: '昵称', value: user.name || '-', icon: 'user' },
      { label: '抖音号', value: user.uniqueId?.replace('抖音号：', '') || '-', icon: 'id-card' }
    ];
    
    // 如果有统计数据，添加更多展示项
    if (statsData && statsData.rawData) {
      // 从统计数据中获取额外信息
      const { rawData } = statsData;
      
      // 添加粉丝数
      if (rawData['总粉丝量'] !== undefined) {
        displayItems.push({
          label: '粉丝数',
          value: formatNumber(rawData['总粉丝量']) || '0',
          icon: 'user-filled'
        });
      }
      
      // 添加播放量
      if (rawData['播放量'] !== undefined) {
        displayItems.push({
          label: '播放量',
          value: formatNumber(rawData['播放量']) || '0',
          icon: 'video-play'
        });
      }
      
      // 添加点赞数
      if (rawData['作品点赞'] !== undefined || rawData['点赞量'] !== undefined) {
        displayItems.push({
          label: '获赞数',
          value: formatNumber(rawData['作品点赞'] || rawData['点赞量'] || 0),
          icon: 'star-filled'
        });
      }
      
      // 添加评论数
      if (rawData['作品评论'] !== undefined || rawData['评论量'] !== undefined) {
        displayItems.push({
          label: '评论数',
          value: formatNumber(rawData['作品评论'] || rawData['评论量'] || 0),
          icon: 'chat-dot-round'
        });
      }
      
      // 添加分享数
      if (rawData['作品分享'] !== undefined || rawData['分享量'] !== undefined) {
        displayItems.push({
          label: '分享数',
          value: formatNumber(rawData['作品分享'] || rawData['分享量'] || 0),
          icon: 'share'
        });
      }
      
      // 添加发布视频数
      if (rawData['发布视频'] !== undefined) {
        displayItems.push({
          label: '发布视频',
          value: formatNumber(rawData['发布视频']) || '0',
          icon: 'video-camera-filled'
        });
      }
    }
    
    console.log('[DouyinTracking] 用户数据展示项:', displayItems);
    return displayItems;
  } catch (error) {
    console.error('[DouyinTracking] 处理用户数据展示项时出错:', error);
    return [];
  }
};

export default {
  addApiLog,
  formatTerminalId,
  formatTime,
  formatDateTime,
  formatNumber,
  extractDouyinUserId,
  fetchDouyinTrackingData,
  processTrackingData,
  getOperationStats,
  getChartData,
  getOperationTypeText,
  getStatusText,
  getOperationStatusTagType,
  getUserDataDisplayItems
}; 