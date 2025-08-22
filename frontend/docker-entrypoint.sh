#!/bin/sh
set -e

# 输出环境信息
echo "Running in $([ "$NODE_ENV" = "production" ] && echo "PRODUCTION" || echo "DEVELOPMENT") mode"
echo "MQTT Host: $VITE_MQTT_HOST"
echo "API Base URL: $VITE_API_BASE_URL"
echo "Topic Status Service: $([ "$VITE_ENABLE_TOPIC_STATUS_SERVICE" = "true" ] && echo "ENABLED" || echo "DISABLED")"
echo "All Topic Monitoring: $([ "$VITE_ENABLE_ALL_TOPIC_MONITORING" = "true" ] && echo "ENABLED" || echo "DISABLED")"

# 检查是否需要重新构建
if [ "$REBUILD" = "true" ]; then
  echo "Rebuilding application..."
  pnpm build
fi

# 根据环境选择启动方式
if [ "$NODE_ENV" = "production" ]; then
  echo "Starting in preview mode on port 3000..."
  exec pnpm run preview --host 0.0.0.0 --port 3000
else
  echo "Starting in development mode on port 3000..."
  exec pnpm run dev --host 0.0.0.0 --port 3000
fi 