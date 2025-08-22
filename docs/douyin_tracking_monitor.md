# 抖音运营号数据监测任务看板使用文档

## 1. 功能概述

DouyinTrackingMonitor.vue 是一个用于监控抖音运营号数据监测任务的Vue组件，主要功能包括：

1. **任务状态监控**：监控多个终端的任务执行状态
2. **MQTT消息处理**：连接MQTT服务器，订阅主题，处理消息
3. **数据展示**：展示从API获取的抖音运营号数据，包括用户信息、互动数据统计和内容发布数据
4. **调试功能**：通过MqttDetailMonitor子组件提供详细的MQTT调试视图

该组件处理整个消息流程，从MQTT消息接收、任务状态更新到抖音数据获取，并提供用户友好的界面进行展示和交互。

## 2. URL参数说明

组件支持通过URL参数进行配置，主要支持以下参数：

| 参数名 | 说明 | 示例值 |
|--------|------|---------|
| `userId` | 用户ID，用于API请求 | `01957f46-f372-7f6a-8cc9-461c61e372ea` |
| `apiKey` | API访问密钥 | `zA7svT2zBNBfO0_7xtixPe-nFXNw0J0CGiBtAGmUkE8` |
| `toolId` | 工具ID | `douyin-data-tracking` |
| `mqttUsername` | MQTT服务器用户名 | `admin` |
| `mqttPassword` | MQTT服务器密码 | `admin20250110` |
| `autoSubscribeReplyTopics` | 是否自动订阅回复主题 | `true` 或 `false` |
| `mqttTopicGroups` | MQTT主题分组（JSON格式，需URL编码） | 见下方示例 |
| `taskParams` | 任务参数（JSON格式，需URL编码） | 见下方示例 |
| `apiConfig` | API配置（JSON格式，需URL编码） | 见下方示例 |
| `nocache` | 防缓存时间戳 | `1744619865962` |

### 2.1 mqttTopicGroups参数示例

```json
[
  {
    "terminalName": "智驱万象",
    "topics": {
      "task_reply_topics": "/msg/reply/terminal/01957eb1-c9d7-7349-89dd-e9840e67dd6d/01957f46-f372-7f6a-8cc9-461c61e372ea/douyin-data-tracking-chrome-extension/2bcb2618-3061-4d8f-b792-16f8da8719bf"
    }
  }
]
```

### 2.2 taskParams参数示例

```json
{
  "user_id": "01957f46-f372-7f6a-8cc9-461c61e372ea",
  "agent_id": "douyin-data-tracking-chrome-extension"
}
```

### 2.3 apiConfig参数示例

```json
{
  "baseUrl": "http://127.0.0.1:8009",
  "maintenancePath": "/task/info"
}
```

## 3. 接口说明

### 3.1 任务数据获取接口

- **URL**: `/task/info`
- **方法**: POST
- **请求参数**:
  ```json
  {
    "user_id": "01957f46-f372-7f6a-8cc9-461c61e372ea",
    "agent_id": "douyin-data-tracking-chrome-extension"
  }
  ```
- **响应格式**:
  ```json
  {
    "success": true,
    "data": {
      "tasks": [...],        // 任务列表
      "terminal_tasks": [...], // 终端任务状态列表
      "summary": {...}       // 摘要信息
    },
    "error": null,
    "execution_time": 1.027,
    "rows_affected": 9
  }
  ```

### 3.2 数据结构

任务完成后，`terminal_tasks`中的`meta.data_tracking`字段包含以下数据：

1. **userData**: 用户基本信息，包含账号名称和抖音号
2. **contentData**: 内容相关数据
3. **operationData**: 操作数据统计，包含各类互动数据如播放量、点赞量等

## 4. 组件功能

1. **任务状态显示**: 展示任务的当前状态、进度和最近消息
2. **用户信息展示**: 展示抖音账号的基本信息
3. **互动数据统计图表**: 使用饼图展示各类互动数据的分布
4. **内容发布数据表格**: 展示内容发布相关的数据统计
5. **MQTT消息监控**: 支持订阅MQTT主题，监控实时消息
6. **调试工具**: 查看API调用日志、MQTT消息详情等

## 5. 使用方法

1. **部署前端项目**:
   ```
   cd mqtt-terminal-manager/frontend
   npm install
   npm run dev
   ```

2. **访问页面**:
   使用以下完整URL访问（请根据实际部署情况修改主机名和端口）：
   ```
   http://localhost:3000/tools/douyin-tracking-monitor?userId=01957f46-f372-7f6a-8cc9-461c61e372ea&apiKey=zA7svT2zBNBfO0_7xtixPe-nFXNw0J0CGiBtAGmUkE8&toolId=douyin-data-tracking&mqttUsername=admin&mqttPassword=admin20250110&autoSubscribeReplyTopics=true&mqttTopicGroups=%5B%7B%22terminalName%22%3A%22%E6%99%BA%E9%A9%B1%E4%B8%87%E8%B1%A1%22%2C%22topics%22%3A%7B%22task_reply_topics%22%3A%22%2Fmsg%2Freply%2Fterminal%2F01957eb1-c9d7-7349-89dd-e9840e67dd6d%2F01957f46-f372-7f6a-8cc9-461c61e372ea%2Fdouyin-data-tracking-chrome-extension%2F2bcb2618-3061-4d8f-b792-16f8da8719bf%22%7D%7D%5D&taskParams=%7B%22user_id%22%3A%2201957f46-f372-7f6a-8cc9-461c61e372ea%22%2C%22agent_id%22%3A%22douyin-data-tracking-chrome-extension%22%7D&apiConfig=%7B%22baseUrl%22%3A%22http%3A%2F%2F127.0.0.1%3A8009%22%2C%22maintenancePath%22%3A%22%2Ftask%2Finfo%22%7D&nocache=1744619865962
   ```

3. **连接MQTT**: 点击"订阅主题"按钮订阅MQTT消息
4. **获取数据**: 点击"获取数据"按钮手动获取数据（任务完成后会自动获取）

## 6. 注意事项

1. 确保环境变量中设置了正确的API地址（`VITE_TRACKING_API_HOST`）
2. URL参数中的JSON格式数据需要进行URL编码
3. 使用上面提供的完整URL可以快速访问监控页面
4. 如需调试，可点击"查看详情"按钮打开详细监控面板

## 7. 故障排查

### 7.1 API连接问题

如果在使用过程中遇到API连接问题，请检查以下几点：

1. **检查控制台日志**：打开浏览器开发者工具(F12)，查看控制台日志中是否有以下前缀的错误信息：
   - `[DouyinTracking] API请求失败`
   - `[MqttHelpers] 解析URL中的apiConfig失败`

2. **检查URL参数**：确保URL中包含正确的`apiConfig`参数，格式如下：
   ```json
   {
     "baseUrl": "http://127.0.0.1:8009",
     "maintenancePath": "/task/info"
   }
   ```

3. **检查API服务状态**：确保API服务正在运行且可访问，可以使用以下命令测试API连接：
   ```
   curl -X POST -H "Content-Type: application/json" -d '{"user_id":"YOUR_USER_ID","agent_id":"douyin-data-tracking-chrome-extension"}' http://127.0.0.1:8009/task/info
   ```

4. **检查环境变量**：如果没有通过URL参数指定apiConfig，则会使用环境变量。检查`.env`文件中是否定义了正确的`VITE_TRACKING_API_HOST`变量。

### 7.2 常见错误与解决方案

| 错误信息 | 可能原因 | 解决方案 |
|---------|---------|---------|
| 网络错误(Network Error) | API服务器未启动或不可访问 | 启动API服务或检查网络连接 |
| 404 Not Found | API路径配置错误 | 检查`maintenancePath`配置是否正确 |
| 401 Unauthorized | 缺少授权信息 | 检查是否提供了正确的`apiKey`参数 |
| 解析URL参数失败 | URL参数格式错误 | 确保URL参数正确编码 |

### 7.3 日志调试

为了更好地排查问题，可以在页面加载时添加URL参数`debug=true`来启用详细日志模式，例如：

```
http://localhost:3000/tools/douyin-tracking-monitor?...(其他参数)...&debug=true
```

这将在控制台输出更详细的API请求和响应日志，有助于诊断问题。 