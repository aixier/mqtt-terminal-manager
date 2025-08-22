FROM node:18-alpine

WORKDIR /app

# Copy package files first (for better caching)
COPY package.json pnpm-lock.yaml ./

# Install pnpm and dependencies using Taobao npm mirror
RUN npm config set registry https://registry.npmmirror.com/ && \
    npm install -g pnpm && \
    pnpm config set registry https://registry.npmmirror.com/ && \
    pnpm install

# Copy source code
COPY . .

# 设置环境变量 - 生产环境
ENV NODE_ENV=production
ENV VITE_APP_ENV=production

# MQTT配置 - 生产环境 - 可以在运行容器时覆盖这些默认值
ENV VITE_MQTT_HOST=8.130.13.226
ENV VITE_MQTT_PORT_PROD=8943
ENV VITE_MQTT_WS_PORT_PROD=8945
ENV VITE_MQTT_PATH=/ws
ENV VITE_MQTT_USERNAME=admin
ENV VITE_MQTT_PASSWORD=admin20250110
ENV VITE_MQTT_USE_WEBSOCKETS=true

# 后端API配置
ENV VITE_API_URL=/api
ENV VITE_API_BASE_URL=http://mqtt-manerger-backend.paitongai.com
ENV VITE_TASK_STATUS_HOST=http://mqtt-manerger-backend.paitongai.com

# 监控服务配置 - 默认启用
ENV VITE_ENABLE_TOPIC_STATUS_SERVICE=true
ENV VITE_ENABLE_ALL_TOPIC_MONITORING=true

# 构建应用
RUN pnpm build

# 确保入口点脚本有执行权限
RUN chmod +x ./docker-entrypoint.sh

# 暴露3000端口
EXPOSE 3000

# 使用入口点脚本
ENTRYPOINT ["./docker-entrypoint.sh"] 