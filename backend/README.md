# MQTT Terminal Manager 后端

这是基于 FastAPI 开发的 MQTT 终端管理系统后端服务。

## 开发环境

### 安装依赖

```bash
pip install -r requirements.txt
```

### 启动开发服务器

```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

## Docker 部署

### 构建 Docker 镜像

```bash
docker build -t mqtt-terminal-backend .
```

### 运行 Docker 容器

```bash
docker run -d -p 8000:8000 --name mqtt-backend mqtt-terminal-backend
```

## CORS 配置

系统已配置 CORS 以允许前端跨域请求。默认允许以下来源：

- http://localhost:3000
- http://127.0.0.1:3000
- http://localhost:80
- http://127.0.0.1:80
- http://mqtt-manager-frontend.paitongai.com

如果需要添加其他前端域名，请修改 `config.py` 中的 `CORS_ORIGINS` 设置：

```python
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    # 添加您的域名
    "http://your-domain.com"
]
```

## API 文档

启动服务后，可以通过以下URL访问API文档：

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 环境变量

可以通过 `.env` 文件或环境变量配置以下设置：

- `JWT_SECRET_KEY`: JWT 令牌密钥
- `RABBITMQ_HOST`: RabbitMQ 服务器地址
- `RABBITMQ_USERNAME`: RabbitMQ 用户名
- `RABBITMQ_PASSWORD`: RabbitMQ 密码
- `RABBITMQ_TEST_MGMT_PORT`: 测试环境管理端口
- `RABBITMQ_PROD_MGMT_PORT`: 生产环境管理端口

## 故障排除

### CORS 问题

如果前端在访问 API 时遇到 CORS 错误：

1. 确认前端的域名已添加到 `config.py` 的 `CORS_ORIGINS` 列表中
2. 重启后端服务使更改生效
3. 检查网络请求中是否包含正确的 `Origin` 头
4. 使用浏览器开发者工具检查预检（OPTIONS）请求的响应

## 后端系统说明

## 服务组件

本系统包含多个微服务组件，分别负责不同的功能：

- **topic_status_service** - 监控特定主题的状态变化并记录到数据库
- **all_topic_monitoring_service** - 监控所有主题的消息并存储到数据库
- **clean_stale_queues.py** - 清理不再使用的MQTT订阅队列

## 队列管理

### 关于MQTT客户端ID和队列

每个MQTT客户端连接时都会创建一个客户端ID，RabbitMQ会为每个客户端ID和订阅创建相应的队列。为了防止过多的队列累积，系统做了以下优化：

1. **固定客户端ID**：
   - 各服务使用基于主机名和进程ID的固定客户端ID，避免每次连接都创建新队列
   - 客户端ID格式为：`服务名_主机名_进程ID_哈希值`

2. **连接关闭时的清理**：
   - 服务停止时会主动取消所有订阅并正确关闭连接
   - 取消订阅有助于RabbitMQ及时清理相关资源

3. **队列清理工具**：
   - 提供`clean_stale_queues.py`工具定期清理过期队列
   - 支持"积极模式"清理持续创建的队列

### 队列累积问题

如果观察到队列数量仍然不断增加，可能的原因包括：

1. 服务异常退出未能正常关闭连接
2. 网络波动导致客户端频繁断开重连
3. 服务重启时创建了新的队列但旧队列未被清理

### 解决方案

1. 定期运行队列清理工具：
   ```bash
   python backend/clean_stale_queues.py --aggressive
   ```

2. 设置crontab定时任务自动清理队列：
   ```bash
   # 每天凌晨2点运行清理
   0 2 * * * cd /path/to/project && python backend/clean_stale_queues.py --aggressive
   ```

3. 监控服务运行状态，确保服务能正常启停

## 配置管理

// ... 其他原有文档内容 ... 