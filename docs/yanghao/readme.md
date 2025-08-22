# 抖音养号助手监控组件

## 1. 功能概述

YangHaoMonitor.vue 是一个用于监控抖音养号助手任务状态的Vue组件，主要功能包括：

1. **任务状态监控**：通过HTTP API实时获取并显示任务执行状态
2. **终端状态展示**：展示多个终端的任务执行状态和进度
3. **任务配置信息**：显示任务的详细配置参数
4. **API日志记录**：记录API请求和响应，便于调试
5. **养号数据展示**：显示任务完成后的养号操作数据，如浏览、点赞、评论等

该组件基于MqttMonitor.vue重构，但移除了MQTT连接部分，改为HTTP轮询方式获取任务状态和最终结果数据。

## 2. 使用方法

### 2.1 URL参数说明

访问路径：`http://127.0.0.1:3000/tools/yanghao-monitor`

支持的URL参数：

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| userId | string | 是 | 用户唯一标识 |
| taskId | string | 是 | 养号任务ID |
| mqttUsername | string | 是 | MQTT连接用户名 |
| mqttPassword | string | 是 | MQTT连接密码 |
| mqttTopicGroups | JSON | 是 | MQTT主题分组信息（URL编码）|
| apiConfig | JSON | 是 | API配置信息（URL编码）|
| autoSubscribeReplyTopics | boolean | 否 | 是否自动订阅回复主题 |

示例：
```
http://127.0.0.1:3000/tools/yanghao-monitor?userId=01957f46-f372-7f6a-8cc9-461c61e372ea&taskId=b07d496d-f6f4-4e4c-b9a4-ba1105e97fbe&mqttUsername=admin&mqttPassword=admin20250110&mqttTopicGroups=%5B%7B%22terminalName%22%3A%22%E6%99%BA%E9%A9%B1%E4%B8%87%E8%B1%A1%22%2C%22topics%22%3A%7B%22task_reply_topics%22%3A%22%2Fmsg%2Freply%2Fterminal%2F01957eb1-c9d7-7349-89dd-e9840e67dd6d%2F01957f46-f372-7f6a-8cc9-461c61e372ea%2Fdouyin-yanghaozhushou-channel-chrome-extension%2F978128d7-4b61-4209-b359-872573899c9%22%7D%7D%5D&apiConfig=%7B%22baseUrl%22%3A%22http%3A%2F%2F127.0.0.1%3A8009%22%2C%22maintenancePath%22%3A%22%2Fdouyin%2Fmaintenance%2Finfo%22%7D&autoSubscribeReplyTopics=true
```

#### 2.1.1 mqttTopicGroups参数解码后的内容：
```json
[
  {
    "terminalName": "智驱万象",
    "topics": {
      "task_reply_topics": "/msg/reply/terminal/01957eb1-c9d7-7349-89dd-e9840e67dd6d/01957f46-f372-7f6a-8cc9-461c61e372ea/douyin-yanghaozhushou-channel-chrome-extension/978128d7-4b61-4209-b359-872573899c9"
    }
  }
]
```

#### 2.1.2 apiConfig参数解码后的内容：
```json
{
  "baseUrl": "http://127.0.0.1:8009",
  "maintenancePath": "/douyin/maintenance/info"
}
```

### 2.2 组件集成

在Vue项目中引入组件：

```javascript
import YangHaoMonitor from './views/YangHaoMonitor.vue';

// 在路由配置中添加
const routes = [
  {
    path: '/yanghao-monitor',
    name: 'yanghao-monitor',
    component: YangHaoMonitor,
    meta: {
      title: '抖音养号助手监控'
    }
  }
];
```

## 3. API接口说明

组件使用以下HTTP API获取任务状态和结果：

### 3.1 MQTT消息监控

组件通过MQTT协议监听任务状态变化，主题格式为：
```
/msg/reply/terminal/{终端ID}/{用户ID}/{代理ID}/{任务ID}
```

当任务状态变为completed时，组件会调用以下API获取养号任务的结果数据。

### 3.2 获取养号任务结果

**请求方法**：POST

**URL**：`http://127.0.0.1:8009/douyin/maintenance/info`

**请求参数**：
```json
{
  "task_id": "b07d496d-f6f4-4e4c-b9a4-ba1105e97fbe"
}
```

**响应内容**：
```json
{
  "success": true,
  "data": {
    "maintenance_results": [
      {
        "data": {
          "like": 1,
          "view": 1,
          "follow": 0,
          "comment": 0,
          "favorite": 0,
          "video_tags": [],
          "video_title": "视频标题",
          "video_creator": "视频作者"
        },
        "tag": [],
        "comment": "",
        "douyin": {
          "douyin_id": "用户ID",
          "douyin_name": "用户名"
        },
        "task_id": "任务ID",
        "created_at": "2025-04-14T06:44:33.477044+00:00"
      }
    ],
    "task_info": {
      "id": "任务实例ID",
      "user_id": "用户ID",
      "tenant_id": "租户ID",
      "douyin": null,
      "task_options": {
        "taskId": "任务ID",
        "agentId": "代理ID",
        "executeId": "执行ID",
        "terminalId": "终端ID"
      },
      "started_at": null,
      "created_at": "2025-04-14T10:31:24.856709Z",
      "updated_at": "2025-04-14T10:31:24.856722Z"
    },
    "summary": {
      "original_task_id": "任务ID",
      "actual_task_id": null,
      "maintenance_id": "维护ID",
      "douyin_id": null,
      "douyin_name": null,
      "result_count": 90,
      "start_time": 1744646400000,
      "end_time": 1744732800000,
      "time_range": "2025-04-15 00:00:00 至 2025-04-16 00:00:00"
    }
  },
  "error": null,
  "execution_time": 1.5235505104064941,
  "rows_affected": 90
}
```

## 4. 组件结构

### 4.1 主要功能模块

```plantuml
@startuml 功能模块
!theme plain
skinparam backgroundColor transparent
skinparam componentStyle rectangle

[任务状态管理] as TaskManager
[MQTT消息服务] as MqttService
[HTTP请求服务] as HttpService
[状态刷新] as Refresh
[API日志记录] as ApiLogger
[任务配置展示] as ConfigDisplay
[养号结果展示] as ResultDisplay

TaskManager --> MqttService : 监听任务状态
TaskManager --> HttpService : 请求任务结果
HttpService --> ApiLogger : 记录请求日志
HttpService --> TaskManager : 返回任务数据
TaskManager --> ResultDisplay : 更新结果显示
TaskManager --> ConfigDisplay : 更新配置显示
Refresh --> TaskManager : 触发定时刷新

@enduml
```

### 4.2 数据流

```plantuml
@startuml 数据流
!theme plain
skinparam backgroundColor transparent
skinparam SequenceMessageAlign center

participant "组件" as Component
participant "MQTT服务" as MQTT
participant "API服务" as API
participant "状态管理" as State
participant "UI视图" as UI

Component -> Component : 初始化(解析URL参数)
Component -> MQTT : 连接MQTT服务器并订阅主题
MQTT --> Component : 连接成功并开始监听

loop MQTT消息监听
  MQTT -> Component : 接收任务状态消息
  Component -> State : 更新任务状态
  State -> UI : 更新状态视图
  
  alt 任务状态为completed
    Component -> API : 请求养号任务结果
    API --> Component : 返回养号数据
    Component -> State : 更新结果数据
    State -> UI : 更新结果视图
  end
end

@enduml
```

## 5. 养号结果数据展示

### 5.1 养号操作统计

组件将对养号结果数据进行统计和可视化展示，包括：

1. **浏览统计**：显示浏览视频的总数量
2. **互动统计**：展示点赞、评论、收藏、关注等互动行为的数量
3. **视频标签统计**：分析浏览视频的标签分布情况
4. **时间分布**：显示养号操作的时间分布

### 5.2 养号操作明细

以列表形式展示详细的养号操作记录，包括：

| 字段 | 说明 |
|------|------|
| 时间 | 操作时间 |
| 视频作者 | 视频创作者账号 |
| 视频标题 | 操作的视频标题 |
| 标签 | 视频标签列表 |
| 操作类型 | 浏览、点赞、评论、收藏、关注等 |
| 评论内容 | 若进行了评论，显示评论内容 |

### 5.3 抖音账号信息

显示用于养号的抖音账号信息：

| 字段 | 说明 |
|------|------|
| 抖音ID | 抖音用户唯一标识 |
| 抖音名称 | 抖音账号名称 |

## 6. 注意事项和优化建议

1. **实时性**：
   - MQTT方式获取状态变化，确保任务状态及时更新
   - 任务完成后立即请求结果数据，提供实时反馈

2. **数据可视化**：
   - 考虑增加图表展示养号数据分布
   - 可添加关键指标的趋势分析

3. **错误处理**：
   - 针对MQTT连接异常增加重连机制
   - API请求失败时添加重试逻辑
   - 提供明确的错误提示

4. **扩展性**：
   - 支持多账号养号数据对比
   - 添加养号任务历史记录查询功能
   - 考虑支持任务控制功能，如暂停、继续、终止等 