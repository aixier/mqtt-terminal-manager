让我分析前端代码中的MQTT相关时序。首先我需要查找相关文件和代码。

Ran tool
我继续查找相关代码，特别关注services目录中的MQTT相关服务：

Ran tool

Ran tool

Ran tool
现在让我查看最主要的MQTT相关组件代码：

Read file: src/pages/XiaohongshuAgent/index.tsx

Read file: src/pages/XiaohongshuAgent/index.tsx

Read file: src/pages/TaskDetailPage/index.tsx

Read file: src/pages/CustomerLeadsTool/index.tsx
基于对前端代码的分析，以下是用PlantUML表示的MQTT连接时序图：

```plantuml
@startuml 前端MQTT连接时序

!theme plain
skinparam responseMessageBelowArrow true
skinparam sequenceArrowThickness 2
skinparam roundcorner 10
skinparam maxmessagesize 150
skinparam sequenceParticipant underline

' 定义参与者
participant "React页面\n(XiaohongshuAgent)" as Client
participant "MQTT Broker" as Broker
participant "终端设备\n(浏览器插件)" as Terminal
participant "API服务器" as API

' 初始化阶段
note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: useEffect
  初始化MQTT配置:
    - HOST: "8.130.13.226"
    - PORT: 8845
    - PATH: "/ws"
    - USERNAME: "admin"
    - PASSWORD: "admin20250110"
end note

' 获取终端列表
Client -> API: 1. 获取终端列表
note right
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: fetchTerminals()
  参数: 
    - Authorization Bearer token
end note

API --> Client: 2. 返回终端列表
note left
  响应数据: 
  - terminalId
  - agentId
  - tenantId
  - userId
  - terminal_name
  - remark
end note

' 处理终端数据
note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: fetchTerminals()
  创建终端对象数组:
  - topic: `/msg/reply/terminal/${item.tenantId}/+/${item.agentId}/${item.terminal_id}/status`
  - heartbeatTopic: `.../heart_beat`
end note

' MQTT 连接
note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: connectMQTT()
  生成clientId: `web_${uuidv4()}`
end note

Client -> Broker: 3. MQTT连接请求
note right
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: mqtt.connect()
  参数:
    - url: `ws://${MQTT_CONFIG.HOST}:${MQTT_CONFIG.PORT}`
    - options: {
        username: MQTT_CONFIG.USERNAME,
        password: MQTT_CONFIG.PASSWORD, 
        clientId: clientId,
        clean: true,
        keepalive: 60,
        reconnectPeriod: 0,
        path: MQTT_CONFIG.PATH
      }
end note

Broker --> Client: 4. MQTT连接成功响应
note left
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: client.on('connect')
  设置状态: setMqttConnected(true)
end note

' 订阅主题
note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: subscribeToTerminals()
  对每个终端订阅主题
end note

Client -> Broker: 5. 订阅终端状态和心跳主题
note right
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: client.subscribe()
  参数:
    - 状态主题: terminal.topic
    - 心跳主题: terminal.heartbeatTopic
end note

Broker --> Client: 6. 订阅确认响应

' 终端向Broker发送心跳
Terminal -> Broker: 7. 发布心跳消息
note left
  主题: `/msg/reply/terminal/{tenantId}/{userId}/{agentId}/{terminalId}/heart_beat`
  消息: { "s": "ok", "n": "终端名称" }
end note

' Broker向客户端转发心跳消息
Broker -> Client: 8. 接收心跳消息
note left
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: client.on('message')
  处理函数: handleHeartbeat()
  设置终端在线状态
end note

' 终端状态更新
Terminal -> Broker: 9. 发布终端状态更新
note left
  主题: `/msg/reply/terminal/{tenantId}/{userId}/{agentId}/{terminalId}/status`
  消息: {
    "taskId": "任务ID",
    "userId": "用户ID",
    "terminalId": "终端ID",
    "data": {
      "viewCount": 数值,
      "commentCount": 数值,
      "likeCount": 数值,
      ...
    }
  }
end note

Broker -> Client: 10. 接收状态更新消息
note left
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: client.on('message')
  更新终端状态: setTerminals()
end note

' 错误处理
note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: client.on('error')
  处理连接错误
end note

note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: client.on('close')
  处理连接关闭并尝试重连
end note

' 重连机制
note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  重连配置:
  - RECONNECT_DELAY: 5000 (5秒)
  - MAX_RETRIES: 3
end note

Client -> Broker: 11. 断线重连尝试
note right
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: connectMQTT()
  参数: retryCount增加
end note

' 组件卸载时清理
note over Client
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: useEffect返回的清理函数
  操作:
  - 清除重连定时器
  - 断开MQTT连接
  - 清除心跳检测定时器
end note

Client -> Broker: 12. 断开连接
note right
  文件: src/pages/XiaohongshuAgent/index.tsx
  方法: client.end(true)
  强制断开连接
end note

@enduml
```

```plantuml
@startuml 不同页面MQTT实现比较

!theme plain
skinparam componentStyle rectangle
skinparam componentBorderColor #gray
skinparam componentBackgroundColor #f0f0f0
skinparam ArrowColor #555
skinparam nodeSep 120
skinparam rankSep 100

package "前端MQTT实现" {
  [XiaohongshuAgent\nindex.tsx] as XHS
  [TaskDetailPage\nindex.tsx] as Task
  [CustomerLeadsTool\nindex.tsx] as CLT
  [mqtt库] as MQTT
  
  cloud "WebSocket MQTT Broker" as Broker {
    [8.130.13.226:8845/ws] as WSURL
  }
  
  database "MQTT主题" as Topics {
    [终端状态主题\n/msg/reply/terminal/.../status] as Status
    [终端心跳主题\n/msg/reply/terminal/.../heart_beat] as Heartbeat
    [终端报告主题\n/msg/reply/terminal/.../report] as Report
  }
  
  XHS -down-> MQTT : 导入
  Task -down-> MQTT : 导入
  CLT -down-> MQTT : 导入
  
  MQTT -down-> WSURL : 连接
  
  XHS -down-> Status : 订阅
  XHS -down-> Heartbeat : 订阅
  
  Task -down-> Status : 订阅
  Task -down-> Heartbeat : 订阅
  Task -down-> Report : 订阅
  
  CLT -down-> Status : 订阅
  CLT -down-> Heartbeat : 订阅
  
  note right of XHS
    文件: src/pages/XiaohongshuAgent/index.tsx
    方法: connectMQTT()
    参数: clientId=`web_${uuidv4()}`
  end note
  
  note right of Task
    文件: src/pages/TaskDetailPage/index.tsx
    方法: connectMQTT()
    参数: 访问特定任务数据
  end note
  
  note right of CLT
    文件: src/pages/CustomerLeadsTool/index.tsx
    方法: connectMQTT()
    参数: clientId=`customerleads_${Date.now()}`
  end note
  
  note right of MQTT
    import mqtt from 'mqtt';
    const client = mqtt.connect(url, options);
  end note
}

@enduml
```

基于对代码的分析，我得出以下结论：

1. 项目前端使用MQTT WebSocket连接来实现实时数据同步，主要在以下页面中实现：
   - XiaohongshuAgent (小红书代理)
   - TaskDetailPage (任务详情页)
   - CustomerLeadsTool (客户线索工具)

2. MQTT连接流程：
   - 初始化配置（服务器地址、凭证等）
   - 获取终端列表（通过HTTP API）
   - 建立WebSocket MQTT连接
   - 订阅终端状态和心跳主题
   - 处理接收到的消息（更新状态、设置在线状态）
   - 实现断线重连机制

3. MQTT主题结构：
   - 终端状态：`/msg/reply/terminal/{tenantId}/{userId}/{agentId}/{terminalId}/status`
   - 终端心跳：`/msg/reply/terminal/{tenantId}/{userId}/{agentId}/{terminalId}/heart_beat`
   - 终端报告：`/msg/reply/terminal/{tenantId}/{userId}/{agentId}/{terminalId}/report`

4. 主要处理函数：
   - `connectMQTT()`: 建立MQTT连接
   - `handleHeartbeat()`: 处理心跳消息
   - `subscribeToTerminals()`: 订阅终端主题

5. 重连机制：
   - 设置最大重试次数
   - 重连间隔时间
   - 组件卸载时清理连接

这个时序图完整表达了前端如何通过MQTT与后端系统和终端设备进行实时通信的流程。
