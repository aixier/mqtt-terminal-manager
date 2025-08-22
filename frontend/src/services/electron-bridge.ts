import { ref } from 'vue'

// 定义topic组的接口
interface MqttTopicGroup {
  terminalName: string;
  topics: {
    task_topic?: string;
    task_reply_topics?: string;
    status_reply_topics?: string;
    heart_beat_topics?: string;
    report_topics?: string;
    [key: string]: string | undefined;
  };
}

// MQTT凭证接口
export interface MqttCredentials {
  username: string;
  password: string;
  topicGroups?: MqttTopicGroup[];
  topic?: string;
}

// 定义Electron API接口
interface ElectronAPI {
  getMqttCredentials: () => Promise<MqttCredentials>;
  onMqttCredentialsUpdate: (callback: (credentials: MqttCredentials) => void) => () => void;
}

// 声明全局Window接口扩展
declare global {
  interface Window {
    electronAPI?: ElectronAPI;
  }
}

// 响应式数据
export const mqttCredentials = ref<MqttCredentials | null>(null);

/**
 * 从URL参数中获取MQTT凭证
 */
const getMqttCredentialsFromUrl = (): MqttCredentials | null => {
  try {
    const urlParams = new URLSearchParams(window.location.search);
    const username = urlParams.get('mqttUsername');
    const password = urlParams.get('mqttPassword');
    const topicGroupsParam = urlParams.get('mqttTopicGroups');
    
    if (username && password) {
      let topicGroups: MqttTopicGroup[] = [];
      
      // 尝试解析topicGroups参数
      if (topicGroupsParam) {
        try {
          topicGroups = JSON.parse(decodeURIComponent(topicGroupsParam));
        } catch (error) {
          console.error('解析topicGroups参数失败:', error);
        }
      }
      
      return {
        username,
        password,
        topicGroups,
        // 兼容旧版接口
        topic: topicGroups?.[0]?.topics?.heart_beat_topics || ''
      };
    }
    
    return null;
  } catch (error) {
    console.error('从URL获取MQTT凭证失败:', error);
    return null;
  }
};

/**
 * 检查是否在Electron环境中运行
 */
export const isElectronEnvironment = (): boolean => {
  return Boolean(window.electronAPI);
};

/**
 * 初始化与Electron的通信
 */
export const initElectronCommunication = (): void => {
  // 首先尝试从URL参数获取MQTT凭证
  const urlCredentials = getMqttCredentialsFromUrl();
  if (urlCredentials) {
    mqttCredentials.value = urlCredentials;
    console.log('从URL参数获取MQTT凭证:', urlCredentials);
    return;
  }
  
  // 如果URL中没有凭证，再尝试从Electron API获取
  if (isElectronEnvironment()) {
    console.log('在Electron环境中初始化通信');
    
    // 获取MQTT凭证
    window.electronAPI?.getMqttCredentials().then(credentials => {
      mqttCredentials.value = credentials;
      console.log('已获取MQTT凭证:', credentials);
    });
    
    // 监听MQTT凭证更新
    window.electronAPI?.onMqttCredentialsUpdate(credentials => {
      mqttCredentials.value = credentials;
      console.log('MQTT凭证已更新:', credentials);
    });
  } else {
    // 浏览器环境处理
    console.log('在浏览器环境中运行，使用默认MQTT凭证');
    
    // 设置默认凭证（用于开发测试）
    mqttCredentials.value = {
      username: 'admin',
      password: 'admin20250110',
      topic: '/msg/reply/terminal/01952c9a-7e53-7ca9-a11b-1958597129cd/01956f6c-483f-79df-9262-b46d60d636a5/douyin-publish-chrome-extension/855ed116-5b23-4865-a318-471dc7d81396/heart_beat'
    };
  }

  console.log('MQTT电子桥接服务初始化完成', {
    isElectron: isElectronEnvironment()
  });
};

/**
 * 获取MQTT凭证
 */
export const getMqttCredentials = async (): Promise<MqttCredentials | null> => {
  // 首先尝试从URL参数获取
  const urlCredentials = getMqttCredentialsFromUrl();
  if (urlCredentials) {
    return urlCredentials;
  }
  
  // 如果URL中没有，再尝试从Electron API获取
  if (isElectronEnvironment() && window.electronAPI) {
    try {
      return await window.electronAPI.getMqttCredentials();
    } catch (error) {
      console.error('获取MQTT凭证失败:', error);
      return null;
    }
  } else {
    // 返回默认凭证
    return mqttCredentials.value;
  }
};

export default {
  isElectronEnvironment,
  initElectronCommunication,
  getMqttCredentials,
  mqttCredentials
}; 