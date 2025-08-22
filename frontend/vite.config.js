import { defineConfig, loadEnv } from 'vite';
import vue from '@vitejs/plugin-vue';
import { fileURLToPath, URL } from 'url';

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  // Load env file based on `mode` in the current directory
  const env = loadEnv(mode, process.cwd())
  
  // Use VITE_API_BASE_URL from env or default to localhost
  const apiBaseUrl = env.VITE_API_BASE_URL 
  // 是否禁用代理（直接通过CORS访问后端）
  const disableProxy = env.VITE_DISABLE_PROXY === 'true'
  
  const config = {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url))
      }
    },
    server: {
      port: 3000,
      host: '0.0.0.0',
      cors: true,
      allowedHosts: ['mqtt-manerger-frontend.paitongai.com']
    }
  };
  
  // 如果不禁用代理，添加代理配置
  if (!disableProxy) {
    config.server.proxy = {
      '/api': {
        target: apiBaseUrl,
        changeOrigin: true
      }
    };
  }
  
  return config;
}); 