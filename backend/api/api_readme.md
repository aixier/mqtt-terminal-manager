根据OpenAPI文档和后端代码，以下是MQTT Terminal后端API列表:

# MQTT Terminal 后端API文档

## 认证相关接口

| 接口路径            | 方法 | 描述               |
|-------------------|------|-------------------|
| /api/auth/login   | POST | 用户登录获取认证令牌   |

## 环境管理接口

| 接口路径                    | 方法   | 描述             |
|---------------------------|-------|-----------------|
| /api/environments         | GET   | 获取所有环境配置    |
| /api/environments         | POST  | 创建新的环境配置    |
| /api/environments/{name}  | DELETE| 删除指定的环境配置  |

## RabbitMQ管理接口

| 接口路径                            | 方法   | 描述                |
|-----------------------------------|-------|---------------------|
| /api/overview                     | GET   | 获取RabbitMQ系统总览  |
| /api/nodes                        | GET   | 获取所有节点          |
| /api/nodes/{name}                 | GET   | 获取特定节点信息       |
| /api/queues                       | GET   | 获取所有队列          |
| /api/queues/{name}                | GET   | 获取特定队列信息       |
| /api/queues/{queue_name}/bindings | GET   | 获取队列的绑定关系     |
| /api/exchanges                    | GET   | 获取所有交换机        |
| /api/exchanges                    | POST  | 创建新的交换机        |
| /api/exchanges/{name}             | GET   | 获取特定交换机信息     |
| /api/exchanges/{name}             | DELETE| 删除特定交换机        |
| /api/bindings                     | GET   | 获取所有绑定          |
| /api/bindings                     | POST  | 创建新的绑定关系      |
| /api/bindings                     | DELETE| 删除绑定关系         |

## 主题管理接口

| 接口路径                   | 方法   | 描述               |
|--------------------------|-------|-------------------|
| /api/topics              | GET   | 获取所有主题        |
| /api/topics              | POST  | 创建新主题          |
| /api/topics/{topic_id}   | GET   | 获取特定主题        |
| /api/topics/{topic_id}   | PUT   | 更新特定主题        |
| /api/topics/{topic_id}   | DELETE| 删除特定主题        |
| /api/unique-topics       | GET   | 获取所有唯一的主题路径（简化版）|

## 消息管理接口

| 接口路径                   | 方法   | 描述                  |
|--------------------------|-------|----------------------|
| /api/messages/publish    | POST  | 发布消息到交换机         |
| /api/messages/{queue}    | GET   | 从队列中获取消息         |

## MQTT操作接口

| 接口路径                   | 方法   | 描述              |
|--------------------------|-------|------------------|
| /api/mqtt/publish        | POST  | 发布MQTT消息       |
| /api/mqtt/subscribe      | POST  | 订阅MQTT主题       |
| /api/mqtt/unsubscribe    | POST  | 取消订阅MQTT主题    |

## 主题状态管理接口

| 接口路径                                | 方法   | 描述                      |
|---------------------------------------|-------|--------------------------|
| /api/topic-statuses                   | GET   | 获取主题状态列表，支持多种过滤条件 |
| /api/topic-statuses/{task_id}         | GET   | 根据taskId获取主题状态      |
| /api/topic-statuses/terminal/{terminal_id} | GET | 根据终端ID获取主题状态列表  |
| /api/topic-statuses/agent/{agent_id}  | GET   | 根据代理ID获取主题状态列表    |
| /api/cleanup-invalid-topics           | POST  | 清理不符合标准格式的主题状态记录 |

## 主题消息接口

| 接口路径                           | 方法   | 描述                      |
|----------------------------------|-------|--------------------------|
| /api/topic-messages              | GET   | 获取主题消息列表，支持过滤和分页  |
| /api/topic-messages/types        | GET   | 获取所有消息类型             |
| /api/topic-messages/unique-topics| GET   | 获取唯一主题路径，支持过滤和分页 |
| /api/topic-messages/{message_id} | GET   | 获取特定主题消息             |

## 统计数据接口

| 接口路径                                 | 方法   | 描述                     |
|----------------------------------------|-------|--------------------------|
| /api/statistics/multi-dimension        | POST  | 获取多维度统计数据          |
| /api/statistics/activity               | GET   | 获取活动统计数据            |
| /api/statistics/aggregation            | GET   | 获取聚合统计数据            |
| /api/statistics/topic_type             | GET   | 获取主题类型统计数据         |
| /api/statistics/topic_pattern          | GET   | 获取主题模式统计数据         |
| /api/statistics/hierarchy              | GET   | 获取层次结构统计数据         |
| /api/statistics/dimensions/list        | GET   | 获取可用维度列表            |
| /api/statistics/dimensions/relations   | GET   | 获取维度间关系              |
| /api/statistics/export/messages        | GET   | 导出消息数据                |
| /api/statistics/task_reply_trend       | GET   | 获取任务回复趋势统计数据      |

## 其他接口

| 接口路径                       | 方法   | 描述                |
|------------------------------|-------|---------------------|
| /                            | GET   | 根路径，返回API信息    |
| /{full_path}                 | OPTIONS| 处理预检请求，支持CORS |
