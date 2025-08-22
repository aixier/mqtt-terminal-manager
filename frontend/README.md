# MQTT Terminal Manager 前端

这是MQTT终端管理系统的前端应用，基于Vue 3和Vite构建。

## 本地开发

### 安装依赖

```bash
# 使用pnpm安装依赖
pnpm install
```

### 启动开发服务器

```bash
# 运行开发服务器，默认在localhost:3000
pnpm dev
```

### 配置后端API

开发模式下，有两种方式连接后端API：

#### 1. 使用代理（默认）

API请求会被代理到`.env.development`中配置的后端地址：

```
# .env.development
VITE_API_BASE_URL=http://127.0.0.1:8000
```

#### 2. 直接请求（CORS，适用于远程后端）

如果后端已配置CORS，可以直接请求：

```bash
# 直接设置完整API地址并禁用代理
VITE_API_BASE_URL=http://mqtt-manager-backend.paitongai.com/api VITE_DISABLE_PROXY=true pnpm dev
```

## 使用Docker开发环境

现在Docker环境可以直接请求后端，不再需要通过代理。

### 构建Docker镜像:

```bash
docker build -t mqtt-terminal-frontend-dev .
```

### 运行Docker容器:

```bash
# 直接指定完整的后端API地址（包含/api路径）
docker run -d -p 3000:3000 \
  -e VITE_API_BASE_URL=http://mqtt-manager-backend.paitongai.com/api \
  --name mqtt-frontend mqtt-terminal-frontend-dev
```

### 连接本地开发环境:

```bash
# Windows/Mac开发环境
docker run -d -p 3000:3000 \
  -e VITE_API_BASE_URL=http://host.docker.internal:8000/api \
  --name mqtt-frontend mqtt-terminal-frontend-dev
```

**注意**: 
1. 确保`VITE_API_BASE_URL`包含完整URL，包括`/api`路径
2. 后端服务必须允许来自前端的跨域请求(CORS)

## 环境变量

### 可配置的环境变量

- `VITE_API_BASE_URL`: 完整的后端API URL (例如: `http://mqtt-manager-backend.paitongai.com/api`)
- `VITE_DISABLE_PROXY`: 设置为`true`时禁用代理，直接请求后端API
- `VITE_API_TIMEOUT`: API请求超时时间毫秒数 (默认: `10000`)

## 生产部署

对于生产环境，您可以使用:

```bash
# 构建生产版本
pnpm build

# 构建后的文件在dist目录
```

将`dist`目录部署到任何Web服务器，如Nginx、Apache等。确保配置服务器将API请求正确代理到后端。

## 生产部署

### 使用Docker部署（推荐）

构建Docker镜像:

```bash
docker build -t mqtt-terminal-frontend .
```

运行容器:

```bash
# 指定后端服务地址（不需要包含/api路径）
docker run -d -p 3000:80 -e BACKEND_URL=mqtt-manager-backend.paitongai.com --name mqtt-frontend mqtt-terminal-frontend
```

后端地址设置示例:

```bash
# 生产环境示例 - 直接指定域名，无需http://前缀或/api后缀
docker run -d -p 3000:80 -e BACKEND_URL=mqtt-manager-backend.paitongai.com --name mqtt-frontend mqtt-terminal-frontend

# 开发环境示例(Windows/Mac) - 自动使用host.docker.internal
docker run -d -p 3000:80 -e BACKEND_URL=host.docker.internal:8000 --name mqtt-frontend mqtt-terminal-frontend

# 开发环境示例(Linux) - 使用Docker网桥IP
docker run -d -p 3000:80 -e BACKEND_URL=172.17.0.1:8000 --name mqtt-frontend mqtt-terminal-frontend
```

> **注意**: 
> 1. Docker容器中，`localhost`或`127.0.0.1`指向的是容器自身，不是宿主机。如果后端运行在宿主机上，请使用`host.docker.internal`(Windows/Mac)或宿主机的实际IP地址。
> 2. 系统会自动处理URL，您只需提供域名或IP:端口即可，无需http://前缀或/api后缀。

## 环境变量配置

### 开发环境变量

开发环境变量在`.env.development`文件中配置:

```
VITE_API_URL=/api
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_API_TIMEOUT=10000
```

### Docker环境变量

- `BACKEND_URL`: 后端服务地址，**不**需要包含http://前缀或/api后缀 (例如: mqtt-manager-backend.paitongai.com 或 host.docker.internal:8000)
- `NGINX_PORT`: Nginx监听端口 (默认: 80)

## 故障排除

### API请求404错误

如果遇到API请求返回404错误:

1. **检查Docker容器日志**，确认BACKEND_URL是否正确设置和处理
   ```bash
   docker logs mqtt-frontend
   ```

2. **确认后端服务是否正常运行**
   ```bash
   # 测试后端服务是否可访问
   curl http://mqtt-manager-backend.paitongai.com/api/auth/login
   ```

3. **检查网络连接**
   - 在Docker环境中，确保使用正确的主机地址(不要使用localhost/127.0.0.1)
   - 确认后端服务器的防火墙允许来自Docker容器的连接

4. **重建并重启容器**
   ```bash
   docker stop mqtt-frontend
   docker rm mqtt-frontend
   docker build -t mqtt-terminal-frontend:latest .
   docker run -d -p 3000:80 -e BACKEND_URL=mqtt-manager-backend.paitongai.com --name mqtt-frontend mqtt-terminal-frontend:latest
   ``` 