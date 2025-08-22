# MQTT终端监控状态看板 (MqttMonitor.vue) 功能文档

## 1. 功能概述

MqttMonitor.vue 是一个用于监控MQTT任务状态和客资数据的Vue组件，主要功能包括：

1. **任务状态监控**：监控多个终端的任务执行状态
2. **MQTT消息处理**：连接MQTT服务器，订阅主题，处理消息
3. **客资数据展示**：展示从API获取的客资数据，包括统计信息和详情
4. **调试功能**：通过MqttDetailMonitor子组件提供详细的MQTT调试视图

该组件处理整个消息流程，从MQTT消息接收、任务状态更新到客资数据获取，并提供用户友好的界面进行展示和交互。

## 2. 功能模块说明

### 2.1 核心数据模块

```plantuml
@startuml 核心数据模块
!theme plain
skinparam backgroundColor transparent
skinparam ClassBackgroundColor #FEFEFE
skinparam ClassBorderColor #A5A5A5

package "状态管理" {
  class "MQTT连接状态" as MqttStatus {
    mqttConnected: Boolean
    isSubscribed: Boolean
    subscribedTopics: Array
    credentials: Object
  }
  
  class "任务状态" as TaskStatus {
    terminalStatus: Array
    currentStatus: String
    latestMessage: String
    lastUpdateTime: String
    taskCompleted: Boolean
    executeId: String
    taskId: String
  }
  
  class "客资数据" as ClientData {
    clientData: Array
    isLoadingClientData: Boolean
    taskParams: Object
    apiConfig: Object
    sourceDistribution: Object
    typeDistribution: Object
  }
  
  class "UI状态" as UIStatus {
    isLoading: Boolean
    subscribing: Boolean
    applying: Boolean
    clientDetailVisible: Boolean
    showOriginalContent: Boolean
    currentPage: Number
    totalPages: Number
    displayedClientData: Array
  }
}

TaskStatus -- MqttStatus : 通过MQTT获取状态
ClientData -- TaskStatus : 任务完成后获取数据
UIStatus -- ClientData : 控制数据展示
UIStatus -- MqttStatus : 控制连接操作

@enduml
```

### 2.2 主要功能模块

```plantuml
@startuml 主要功能模块
!theme plain
skinparam backgroundColor transparent
skinparam componentStyle rectangle

[MQTT连接管理] as MQTT
[任务状态监控] as TaskMonitor
[消息处理] as MessageHandler
[客资数据获取] as DataFetcher
[数据展示与交互] as UI
[API日志记录] as APILog

MQTT --> MessageHandler : 接收消息
MessageHandler --> TaskMonitor : 更新状态
TaskMonitor --> DataFetcher : 任务完成触发
DataFetcher --> UI : 更新数据显示
MessageHandler --> APILog : 记录API调用

@enduml
```

## 3. 运行时序

### 3.1 组件初始化和MQTT连接流程

```plantuml
@startuml 初始化流程
!theme plain
skinparam backgroundColor transparent
skinparam SequenceMessageAlign center

participant "组件" as Component
participant "URL参数" as URL
participant "MQTT服务" as MQTT
participant "API服务" as API

Component -> Component : 组件挂载\n(onMounted)
Component -> URL : 解析URL参数
URL --> Component : 获取taskId、autoSubscribe等参数
alt 如果URL中包含taskId
    Component -> API : 获取初始任务状态
    API --> Component : 返回状态信息
    note right: 如果状态已完成，立即获取客资数据
end

Component -> MQTT : 初始化MQTT连接
MQTT --> Component : 返回凭证信息
Component -> MQTT : 连接MQTT服务器
MQTT --> Component : 连接成功

alt 如果开启自动订阅
    Component -> MQTT : 订阅所有终端主题
    MQTT --> Component : 订阅确认
end

@enduml
```

### 3.2 消息处理和状态更新流程

```plantuml
@startuml 消息处理流程
!theme plain
skinparam backgroundColor transparent
skinparam SequenceMessageAlign center

participant "MQTT服务" as MQTT
participant "消息处理器" as MessageHandler
participant "任务状态监控" as TaskMonitor
participant "客资数据获取" as DataFetcher
participant "API服务" as API
participant "UI显示" as UI

MQTT -> MessageHandler : 接收消息
MessageHandler -> MessageHandler : 解析消息
alt 任务状态相关消息
    MessageHandler -> TaskMonitor : 更新任务状态
    
    alt 如果状态变为completed
        TaskMonitor -> DataFetcher : 触发客资数据获取
        DataFetcher -> API : 请求客资数据
        API --> DataFetcher : 返回客资数据
        DataFetcher -> UI : 更新数据显示
    end
end

MessageHandler -> UI : 更新消息列表
TaskMonitor -> UI : 更新状态卡片

@enduml
```

### 3.3 用户交互流程

```plantuml
@startuml 用户交互流程
!theme plain
skinparam backgroundColor transparent

actor 用户
participant "UI" as UI
participant "MQTT服务" as MQTT
participant "API服务" as API

用户 -> UI : 切换显示模式
UI -> UI : 显示/隐藏详细监控组件

用户 -> UI : 查看客资详情
UI -> UI : 显示详情对话框

用户 -> UI : 订阅/取消订阅主题
UI -> MQTT : 发送订阅/取消订阅请求
MQTT --> UI : 确认操作

用户 -> UI : 清空消息/日志
UI -> UI : 清空相应数据

alt 通过详细监控界面
    用户 -> UI : 查看MQTT凭证
    UI -> UI : 显示凭证对话框
    
    用户 -> UI : 更新MQTT参数
    UI -> MQTT : 应用新参数
    MQTT --> UI : 重新连接
end

@enduml
```

## 4. 业务逻辑

### 4.1 终端状态管理

```plantuml
@startuml 终端状态管理
!theme plain
skinparam backgroundColor transparent
skinparam StateBorderColor #A5A5A5
skinparam StateBackgroundColor #FEFEFE

[*] --> 等待开始
等待开始 --> 队列中 : 接收queued状态消息
队列中 --> 已开始 : 接收started状态消息
已开始 --> 运行中 : 接收running状态消息
运行中 --> 已完成 : 接收completed状态消息

state 已完成 {
  state "检查数据获取条件" as check
  state "获取客资数据" as fetch
  state "处理无数据情况" as nodata
  
  check --> fetch : 条件满足
  fetch --> nodata : 数据为空
}

note right of 已完成
  当终端状态变为completed时：
  1. 设置taskCompleted为true
  2. 如果之前不是completed状态或者是新终端
  3. 获取客资数据
end note

@enduml
```

### 4.2 MQTT消息处理流程

```plantuml
@startuml MQTT消息处理流程
!theme plain
skinparam backgroundColor transparent

start
:接收MQTT消息;
:检查主题类型;

if (是任务状态相关主题?) then (是)
  :提取终端ID;
  :解析状态数据;
  :查找/创建相应终端状态;
  
  if (状态为completed?) then (是)
    :设置taskCompleted=true;
    
    if (需要获取数据?) then (是)
      :清空现有数据;
      :检查任务参数和API配置;
      :获取客资数据;
      :更新界面显示;
    else (否)
      :记录日志;
    endif
  endif
else (否)
  :添加到普通消息列表;
endif

:更新界面状态;
stop

@enduml
```

### 4.3 客资数据处理

```plantuml
@startuml 客资数据处理
!theme plain
skinparam backgroundColor transparent

start
:fetchClientData触发;

if (有任务参数和API配置?) then (是)
  :构建请求参数;
  :记录API调用日志;
  :发送API请求;
  
  if (请求成功?) then (是)
    if (有数据?) then (是)
      :处理客资数据;
      :计算数据分布;
      :显示数据表格和图表;
    else (否)
      :显示无数据提示;
    endif
  else (否)
    :显示错误消息;
    :记录错误日志;
  endif
else (否)
  :记录缺少参数错误;
endif

stop

@enduml
```

## 5. 组件间交互

```plantuml
@startuml 组件间交互
!theme plain
skinparam backgroundColor transparent
skinparam componentStyle rectangle

[MqttMonitor] as Monitor
[MqttDetailMonitor] as Detail
[MQTT服务] as MqttService
[API服务] as ApiService

Monitor --> Detail : 传递状态和数据\n1. MQTT连接状态\n2. 订阅信息\n3. 消息列表\n4. API日志
Detail --> Monitor : 事件通知\n1. 订阅/取消订阅主题\n2. 清空消息/日志\n3. 应用设置

Monitor --> MqttService : 1. 连接/断开\n2. 订阅/取消订阅\n3. 发送消息
MqttService --> Monitor : 1. 连接状态变化\n2. 接收消息

Monitor --> ApiService : 1. 获取初始状态\n2. 获取客资数据
ApiService --> Monitor : 1. 返回状态数据\n2. 返回客资数据

@enduml
```

## 6. 主要功能点详述

### 6.1 URL参数解析

组件能够解析URL中的多种参数，以支持不同的初始化选项：

- `userId`, `apiKey`: 用户身份验证信息
- `toolId`: 当前工具标识
- `mqttUsername`, `mqttPassword`: MQTT连接凭证
- `mqttTopicGroups`: MQTT主题分组信息，包含多个终端的主题
- `taskParams`: 任务相关参数，包含任务ID等
- `apiConfig`: API配置信息，包含API请求的基础URL等
- `autoSubscribeReplyTopics`: 是否自动订阅回复主题

### 6.2 多终端支持

组件支持同时监控多个终端的任务状态：

1. 每个终端单独维护状态信息，包括：
   - 终端名称
   - 订阅主题
   - 当前状态
   - 状态消息
   - 最后更新时间
   - 执行ID
   - 任务ID

2. 在UI上以卡片形式展示每个终端的状态
3. 支持通过进度指示器直观展示任务进行的阶段
4. 支持任务完成后针对特定终端获取客资数据

### 6.3 客资数据处理与展示

当任务状态变为"completed"时，组件会自动获取客资数据并进行处理：

1. 统计客资来源分布，生成饼图数据
2. 统计客资类型分布，生成条形图数据
3. 以表格形式展示客资详细信息
4. 支持分页浏览大量客资数据
5. 支持查看单条客资的详细信息

### 6.4 调试功能

通过MqttDetailMonitor子组件，提供全面的MQTT调试功能：

1. 查看MQTT连接状态和凭证
2. 管理主题订阅
3. 查看原始MQTT消息
4. 记录并展示API调用日志
5. 查看解析后的URL参数

## 7. 注意事项和优化建议

1. **错误处理**：组件已实现基本的错误处理，但仍可加强网络异常、消息格式错误等场景的处理。

2. **性能优化**：
   - 消息列表和API日志限制条数，避免内存占用过大
   - 大量客资数据时采用分页加载
   - 可考虑添加虚拟滚动优化长列表性能

3. **兼容性**：
   - 组件保留了对单一终端的兼容（通过全局状态currentStatus等）
   - 新功能主要基于多终端模式（terminalStatus数组）

4. **扩展性**：
   - 模块化设计便于功能扩展
   - 子组件分离使代码结构更清晰
   - 事件驱动模式便于添加新的交互功能 

## 8. URL参数示例与说明

### 8.1 URL参数示例

```
http://127.0.0.1:3000/tools/mqtt-monitor?userId=01957f46-f372-7f6a-8cc9-461c61e372ea&apiKey=zA7svT2zBNBfO0_7xtixPe-nFXNw0J0CGiBtAGmUkE8&toolId=mqtt-monitor&mqttUsername=admin&mqttPassword=admin20250110&taskParams=%7B%22user_id%22%3A%2201957f46-f372-7f6a-8cc9-461c61e372ea%22%2C%22start_time%22%3A1744619865633%2C%22end_time%22%3A1744619865633%2C%22taskId%22%3A%22dcc93d6e-33d2-4db6-9c0a-b45bec3bc077%22%7D&mqttTopicGroups=%5B%7B%22terminalName%22%3A%22%E6%99%BA%E9%A9%B1%E4%B8%87%E8%B1%A1%22%2C%22topics%22%3A%7B%22task_reply_topics%22%3A%22%2Fmsg%2Freply%2Fterminal%2F01957eb1-c9d7-7349-89dd-e9840e67dd6d%2F01957f46-f372-7f6a-8cc9-461c61e372ea%2Fdouyin-channel-chrome-extension%2F04f5c0bf-d633-49c1-a319-8207429e6e31%22%7D%7D%5D&apiConfig=%7B%22baseUrl%22%3A%22http%3A%2F%2Fapi-router.paitongai.com%22%2C%22clientPath%22%3A%22%2Fclient%2Fdouyin%22%7D&autoSubscribeReplyTopics=true&nocache=1744619865962
```

### 8.2 URL参数解析

下面是URL参数的详细解析和说明：

#### 1. 基础参数

| 参数名 | 示例值 | 说明 |
|--------|--------|------|
| `userId` | `01957f46-f372-7f6a-8cc9-461c61e372ea` | 用户唯一标识符，用于API请求身份验证 |
| `apiKey` | `zA7svT2zBNBfO0_7xtixPe-nFXNw0J0CGiBtAGmUkE8` | API访问密钥，用于API请求授权 |
| `toolId` | `mqtt-monitor` | 工具标识符，指定当前使用的工具类型 |
| `nocache` | `1744619865962` | 防缓存时间戳，确保每次请求都获取最新数据 |

#### 2. MQTT连接参数

| 参数名 | 示例值 | 说明 |
|--------|--------|------|
| `mqttUsername` | `admin` | MQTT服务器连接用户名 |
| `mqttPassword` | `admin20250110` | MQTT服务器连接密码 |
| `autoSubscribeReplyTopics` | `true` | 是否自动订阅所有回复主题 |

#### 3. 任务参数 (JSON格式，URL编码)

`taskParams` 解码后的JSON格式：
```json
{
  "user_id": "01957f46-f372-7f6a-8cc9-461c61e372ea",
  "start_time": 1744619865633,
  "end_time": 1744619865633,
  "taskId": "dcc93d6e-33d2-4db6-9c0a-b45bec3bc077"
}
```

| 字段名 | 说明 |
|--------|------|
| `user_id` | 任务关联的用户ID |
| `start_time` | 任务开始时间戳（毫秒） |
| `end_time` | 任务结束时间戳（毫秒） |
| `taskId` | 任务唯一标识符 |

#### 4. MQTT主题分组 (JSON数组格式，URL编码)

`mqttTopicGroups` 解码后的JSON格式：
```json
[
  {
    "terminalName": "智驱万象",
    "topics": {
      "task_reply_topics": "/msg/reply/terminal/01957eb1-c9d7-7349-89dd-e9840e67dd6d/01957f46-f372-7f6a-8cc9-461c61e372ea/douyin-channel-chrome-extension/04f5c0bf-d633-49c1-a319-8207429e6e31"
    }
  }
]
```

| 字段名 | 说明 |
|--------|------|
| `terminalName` | 终端显示名称，此示例中为"智驱万象" |
| `topics` | 该终端的主题集合对象 |
| `topics.task_reply_topics` | 任务回复主题，包含终端ID、用户ID、工具类型和执行ID |

#### 5. API配置参数 (JSON格式，URL编码)

`apiConfig` 解码后的JSON格式：
```json
{
  "baseUrl": "http://api-router.paitongai.com",
  "clientPath": "/client/douyin"
}
```

| 字段名 | 说明 |
|--------|------|
| `baseUrl` | API服务基础URL |
| `clientPath` | 客资数据接口路径 |

### 8.3 主题格式说明

MQTT主题采用层级结构设计，以斜杠分隔各层级，示例主题：

```
/msg/reply/terminal/01957eb1-c9d7-7349-89dd-e9840e67dd6d/01957f46-f372-7f6a-8cc9-461c61e372ea/douyin-channel-chrome-extension/04f5c0bf-d633-49c1-a319-8207429e6e31
```

| 层级 | 值 | 说明 |
|------|------|------|
| 1 | `msg` | 消息类型标识 |
| 2 | `reply` | 指示这是回复消息 |
| 3 | `terminal` | 表明这是终端消息 |
| 4 | `01957eb1-c9d7-7349-89dd-e9840e67dd6d` | 终端ID |
| 5 | `01957f46-f372-7f6a-8cc9-461c61e372ea` | 用户ID |
| 6 | `douyin-channel-chrome-extension` | 工具类型标识符 |
| 7 | `04f5c0bf-d633-49c1-a319-8207429e6e31` | 执行ID |

### 8.4 URL参数使用流程

1. 组件初始化时解析URL中的参数
2. 使用`mqttUsername`和`mqttPassword`连接MQTT服务器
3. 根据`mqttTopicGroups`确定需要监控的终端和主题
4. 如果`autoSubscribeReplyTopics`为true，自动订阅所有回复主题
5. 使用`taskParams`中的taskId获取任务初始状态
6. 通过`apiConfig`中的配置构建API请求，获取客资数据

### 8.5 注意事项

1. URL参数中的JSON格式数据需要URL编码（百分号编码）
2. 中文字符（如"智驱万象"）会被编码为UTF-8格式
3. 时间戳参数使用毫秒级时间戳
4. MQTT主题包含敏感信息，需要安全处理
5. 终端可以有多个不同类型的主题（status、heart_beat等） 