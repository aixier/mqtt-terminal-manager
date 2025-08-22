# 抖音发布任务监控使用文档

## 1. 功能概述

DouyinPublishMonitor.vue 是一个用于监控抖音内容发布任务的Vue组件，主要功能包括：

1. **任务状态监控**：监控抖音发布任务的执行状态和进度
2. **任务详情展示**：展示发布任务配置信息、进度和结果
3. **终端任务跟踪**：展示每个执行终端的详细状态和操作记录
4. **视频链接查看**：提供已发布视频的直接访问链接

该组件通过API获取抖音发布任务的完整状态信息，并以直观的界面展示任务执行过程。

## 2. URL参数说明

组件支持通过URL参数进行配置，主要支持以下参数：

| 参数名 | 说明 | 示例值 |
|--------|------|---------|
| `userId` | 用户ID，用于API请求 | `01957f46-f372-7f6a-8cc9-461c61e372ea` |
| `taskId` | 任务ID，可直接指定任务ID | `7b0917cb-62c3-4274-a1cc-fa682a0baf89` |
| `mqttUsername` | MQTT连接用户名 | `admin` |
| `mqttPassword` | MQTT连接密码 | `admin20250110` |
| `mqttTopicGroups` | MQTT主题分组设置（JSON数组，URL编码） | 见下方示例 |
| `taskParams` | 任务参数（JSON格式，需URL编码） | 见下方示例 |
| `apiConfig` | API配置（JSON格式，需URL编码） | 见下方示例 |
| `autoSubscribeReplyTopics` | 是否自动订阅回复主题 | `true` |
| `apiKey` | API鉴权密钥 | `zA7svT2zBNBfO0_7xtixPe-nFXNw0J0CGiBtAGmUkE8` |
| `toolId` | 工具标识 | `douyin-publish-monitor` |
| `nocache` | 防缓存时间戳 | `1744732800000` |

### 2.1 完整URL示例

```
http://127.0.0.1:3000/tools/douyin-publish-monitor?userId=01957f46-f372-7f6a-8cc9-461c61e372ea&taskId=7b0917cb-62c3-4274-a1cc-fa682a0baf89&mqttUsername=admin&mqttPassword=admin20250110&mqttTopicGroups=%5B%7B%22terminalName%22%3A%22%E6%99%BA%E9%A9%B1%E4%B8%87%E8%B1%A1%22%2C%22topics%22%3A%7B%22task_reply_topics%22%3A%22%2Fmsg%2Freply%2Fterminal%2F01957eb1-c9d7-7349-89dd-e9840e67dd6d%2F01957f46-f372-7f6a-8cc9-461c61e372ea%2Fdouyin-publish-chrome-extension%2Fe2460fe5-1eb4-439a-a25b-a11a63ef3654%22%7D%7D%5D&apiConfig=%7B%22baseUrl%22%3A%22http%3A%2F%2F127.0.0.1%3A8009%22%2C%22maintenancePath%22%3A%22%2Ftask%2Finfo%22%7D&taskParams=%7B%22user_id%22%3A%2201957f46-f372-7f6a-8cc9-461c61e372ea%22%2C%22agent_id%22%3A%22douyin-publish-chrome-extension%22%7D&autoSubscribeReplyTopics=true&apiKey=zA7svT2zBNBfO0_7xtixPe-nFXNw0J0CGiBtAGmUkE8&toolId=douyin-publish-monitor&nocache=1744732800000
```

### 2.2 mqttTopicGroups参数示例 (解码后)

```json
[{
  "terminalName": "智驱万象",
  "topics": {
    "task_reply_topics": "/msg/reply/terminal/01957eb1-c9d7-7349-89dd-e9840e67dd6d/01957f46-f372-7f6a-8cc9-461c61e372ea/douyin-publish-chrome-extension/e2460fe5-1eb4-439a-a25b-a11a63ef3654"
  }
}]
```

### 2.3 taskParams参数示例 (解码后)

```json
{
  "user_id": "01957f46-f372-7f6a-8cc9-461c61e372ea",
  "agent_id": "douyin-publish-chrome-extension"
}
```

### 2.4 apiConfig参数示例 (解码后)

```json
{
  "baseUrl": "http://127.0.0.1:8009",
  "maintenancePath": "/task/info"
}
```

## 3. API接口说明

组件调用以下HTTP API获取任务状态和结果：

### 3.1 获取发布任务状态

**请求方法**：POST

**URL**：`http://127.0.0.1:8009/task/info`

**请求参数**：
```json
{
  "user_id": "01957f46-f372-7f6a-8cc9-461c61e372ea",
  "agent_id": "douyin-publish-chrome-extension"
}
```

**响应内容**：
包含完整的任务状态信息，包括主任务数据、终端执行记录和发布结果。

## 4. 使用示例

### 4.1 基本使用

在浏览器中访问如下URL以查看特定用户的抖音发布任务状态：

```
http://localhost:8080/douyin-publish-monitor?userId=01957f46-f372-7f6a-8cc9-461c61e372ea
```

### 4.2 集成到Electron应用

在Electron应用中，可以通过WebView加载以下URL：

```
http://localhost:8080/tools/douyin-publish-monitor?userId=01957f46-f372-7f6a-8cc9-461c61e372ea
```

## 5. 界面说明

### 5.1 任务概览

显示任务总数、终端任务数等摘要信息。

### 5.2 任务状态流程

展示任务生命周期的各个阶段：
- 队列中
- 开始
- 执行中
- 完成

### 5.3 终端任务记录

展示每个执行终端的详细操作记录，包括：
- 状态变化
- 执行时间
- 元数据信息
- 视频链接（如果发布成功）

## 6. 常见问题

### 6.1 没有显示任何任务数据

- 检查userId参数是否正确
- 确认API服务地址配置正确且可访问
- 检查是否有符合条件的发布任务

### 6.2 视频链接打不开

抖音视频链接需要在安装了抖音App的设备上打开，或使用抖音网页版访问。 