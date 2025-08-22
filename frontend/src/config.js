// Configuration file for environment-specific settings

// 获取API URL并确保格式正确
let apiBaseUrl = import.meta.env.VITE_API_BASE_URL ;

// 确保URL包含http://或https://前缀
if (!apiBaseUrl.startsWith('http://') && !apiBaseUrl.startsWith('https://')) {
  apiBaseUrl = `http://${apiBaseUrl}`;
  console.log(`已自动添加http://前缀到API URL: ${apiBaseUrl}`);
}

// 导出API URL
export const API_URL = apiBaseUrl;

// Other configuration values can be added here
export const API_TIMEOUT = import.meta.env.VITE_API_TIMEOUT || 10000; 