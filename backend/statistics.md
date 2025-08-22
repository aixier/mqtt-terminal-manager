# MQTT终端管理系统 - 统计分析接口文档

本文档描述了MQTT终端管理系统中与统计分析相关的API接口。这些接口用于查询各个维度（租户、用户、Agent、终端）的活跃度统计以及导出主题消息数据。

## 基础URL

所有API请求的基础URL为：`/api`

## 认证

所有接口调用需要使用JWT令牌进行认证，请在HTTP头部中添加：
```
Authorization: Bearer <token>
```

## 一、活跃度统计接口

### 1.1 获取维度活跃统计数据

**请求路径:** `/statistics/activity`

**方法:** GET

**功能描述:** 获取指定维度下的MQTT消息活跃数量统计，支持不同时间粒度

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| dimension | String | 是 | 统计维度，可选值：tenant_id、user_id、agent_id、terminal_id |
| granularity | String | 是 | 时间粒度，可选值：month、week、day、hour |
| start_time | String | 是 | 开始时间，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 是 | 结束时间，格式：YYYY-MM-DD HH:MM:SS |
| dimension_value | String | 否 | 特定维度值，用于筛选特定维度的数据 |
| limit | Integer | 否 | 返回结果数量限制，默认为10 |

**示例请求:**
```
GET /api/statistics/activity?dimension=tenant_id&granularity=day&start_time=2023-06-01%2000:00:00&end_time=2023-06-07%2023:59:59
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "dimension": "tenant_id",
    "granularity": "day",
    "total": 120,
    "statistics": [
      {
        "time_point": "2023-06-01",
        "items": [
          {
            "dimension_value": "tenant_123",
            "count": 56
          },
          {
            "dimension_value": "tenant_456",
            "count": 23
          }
        ]
      }
    ]
  }
}
```

### 1.2 获取多维度聚合统计

**请求路径:** `/statistics/aggregation`

**方法:** GET

**功能描述:** 获取多个维度组合的聚合统计数据

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| dimensions | String | 是 | 多个统计维度，逗号分隔，如：tenant_id,user_id |
| granularity | String | 是 | 时间粒度，可选值：month、week、day、hour |
| start_time | String | 是 | 开始时间，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 是 | 结束时间，格式：YYYY-MM-DD HH:MM:SS |
| filters | JSON | 否 | 维度筛选条件，格式：{"tenant_id": "tenant_123"} |
| limit | Integer | 否 | 返回结果数量限制，默认为10 |

**示例请求:**
```
GET /api/statistics/aggregation?dimensions=tenant_id,user_id&granularity=day&start_time=2023-06-01%2000:00:00&end_time=2023-06-07%2023:59:59&filters=%7B%22tenant_id%22%3A%22tenant_123%22%7D
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "dimensions": ["tenant_id", "user_id"],
    "granularity": "day",
    "total": 120,
    "statistics": [
      {
        "time_point": "2023-06-01",
        "items": [
          {
            "dimension_values": {
              "tenant_id": "tenant_123",
              "user_id": "user_456"
            },
            "count": 42
          }
        ]
      }
    ]
  }
}
```

### 1.3 获取主题类型活跃度统计

**请求路径:** `/statistics/topic_type`

**方法:** GET

**功能描述:** 按主题类型统计活跃消息数量，支持多维度筛选

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| granularity | String | 是 | 时间粒度，可选值：month、week、day、hour |
| start_time | String | 是 | 开始时间，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 是 | 结束时间，格式：YYYY-MM-DD HH:MM:SS |
| tenant_id | String | 否 | 租户ID筛选 |
| user_id | String | 否 | 用户ID筛选 |
| agent_id | String | 否 | AgentID筛选 |
| terminal_id | String | 否 | 终端ID筛选 |
| topic_types | String | 否 | 主题类型，多个类型用逗号分隔，如：task,task_reply |

**示例请求:**
```
GET /api/statistics/topic_type?granularity=day&start_time=2023-06-01%2000:00:00&end_time=2023-06-07%2023:59:59&tenant_id=tenant_123
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "granularity": "day",
    "total": 450,
    "statistics": [
      {
        "time_point": "2023-06-01",
        "items": [
          {
            "topic_type": "task",
            "count": 120
          },
          {
            "topic_type": "task_reply",
            "count": 80
          }
        ]
      }
    ]
  }
}
```

### 1.4 获取主题路径模式活跃度

**请求路径:** `/statistics/topic_pattern`

**方法:** GET

**功能描述:** 基于主题路径模式统计活跃数量

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| granularity | String | 是 | 时间粒度，可选值：month、week、day、hour |
| start_time | String | 是 | 开始时间，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 是 | 结束时间，格式：YYYY-MM-DD HH:MM:SS |
| topic_pattern | String | 否 | 主题路径模式，支持%通配符，如：/msg/reply/terminal/%/% |
| tenant_id | String | 否 | 租户ID筛选 |
| user_id | String | 否 | 用户ID筛选 |
| agent_id | String | 否 | AgentID筛选 |
| terminal_id | String | 否 | 终端ID筛选 |

**示例请求:**
```
GET /api/statistics/topic_pattern?granularity=day&start_time=2023-06-01%2000:00:00&end_time=2023-06-07%2023:59:59&topic_pattern=/msg/reply/terminal/%/%
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "granularity": "day",
    "topic_pattern": "/msg/reply/terminal/%/%",
    "total": 350,
    "statistics": [
      {
        "time_point": "2023-06-01",
        "count": 180
      },
      {
        "time_point": "2023-06-02",
        "count": 170
      }
    ]
  }
}
```

### 1.5 多维度组合筛选统计

**请求路径:** `/statistics/multi_dimension`

**方法:** POST

**功能描述:** 提供更灵活的多维度组合统计，支持主题类型和路径筛选

**请求体:**
```json
{
  "dimensions": ["tenant_id", "user_id"],
  "granularity": "day",
  "start_time": "2023-06-01 00:00:00",
  "end_time": "2023-06-07 23:59:59",
  "filters": {
    "tenant_id": "tenant_123",
    "topic_type": ["task", "task_reply"],
    "topic_path_like": "/msg/reply/terminal/%/%"
  },
  "limit": 20,
  "group_by": ["tenant_id", "topic_type"]
}
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "total": 320,
    "statistics": [
      {
        "time_point": "2023-06-01",
        "groups": [
          {
            "dimensions": {
              "tenant_id": "tenant_123",
              "topic_type": "task"
            },
            "count": 85
          }
        ]
      }
    ]
  }
}
```

### 1.6 获取Task Reply活动趋势统计

**请求路径:** `/statistics/task_reply_trend`

**方法:** GET

**功能描述:** 根据时间轴统计指定租户的task_reply类型消息活动趋势

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| start_time | String | 是 | 开始时间，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 是 | 结束时间，格式：YYYY-MM-DD HH:MM:SS |
| tenant_id | String | 否 | 租户ID筛选 |
| granularity | String | 否 | 时间粒度，可选值：month、week、day、hour，默认为day |

**示例请求:**
```
GET /api/statistics/task_reply_trend?start_time=2023-06-01%2000:00:00&end_time=2023-06-30%2023:59:59&tenant_id=tenant_123&granularity=day
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "tenant_id": "tenant_123",
    "granularity": "day",
    "total": 450,
    "trend": [
      {
        "time_point": "2023-06-01",
        "count": 45
      },
      {
        "time_point": "2023-06-02",
        "count": 53
      },
      {
        "time_point": "2023-06-03",
        "count": 62
      }
    ]
  }
}
```

## 二、层级关系接口

### 2.1 获取层级关系统计

**请求路径:** `/statistics/hierarchy`

**方法:** GET

**功能描述:** 获取租户-用户-Agent-终端的层级关系统计

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| level | String | 是 | 起始层级，可选值：tenant_id、user_id、agent_id、terminal_id |
| value | String | 否 | 层级值，如指定则只返回该值下级层级的统计 |
| start_time | String | 是 | 开始时间，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 是 | 结束时间，格式：YYYY-MM-DD HH:MM:SS |
| topic_type | String | 否 | 按主题类型筛选 |
| depth | Integer | 否 | 层级深度，默认为1 |

**示例请求:**
```
GET /api/statistics/hierarchy?level=tenant_id&value=tenant_123&depth=2&start_time=2023-06-01%2000:00:00&end_time=2023-06-07%2023:59:59
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "level": "tenant_id",
    "value": "tenant_123",
    "children": [
      {
        "level": "user_id",
        "value": "user_456",
        "count": 120,
        "children": [
          {
            "level": "agent_id",
            "value": "agent_789",
            "count": 80
          }
        ]
      }
    ]
  }
}
```

## 三、维度详情接口

### 3.1 获取维度列表

**请求路径:** `/dimensions/list`

**方法:** GET

**功能描述:** 获取指定维度的唯一值列表

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| dimension | String | 是 | 需要获取的维度，可选值：tenant_id、user_id、agent_id、terminal_id |
| filters | JSON | 否 | 其他维度过滤条件，格式：{"tenant_id": "tenant_123"} |
| limit | Integer | 否 | 返回结果数量限制，默认为100 |
| offset | Integer | 否 | 分页偏移量，默认为0 |

**示例请求:**
```
GET /api/dimensions/list?dimension=user_id&filters=%7B%22tenant_id%22%3A%22tenant_123%22%7D
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "dimension": "user_id",
    "total": 25,
    "items": ["user_123", "user_456", "user_789"],
    "limit": 100,
    "offset": 0
  }
}
```

### 3.2 获取维度关系统计

**请求路径:** `/dimensions/relations`

**方法:** GET

**功能描述:** 获取两个维度之间的关系统计

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| primary_dimension | String | 是 | 主维度，可选值：tenant_id、user_id、agent_id、terminal_id |
| related_dimension | String | 是 | 关联维度，可选值：tenant_id、user_id、agent_id、terminal_id |
| primary_value | String | 否 | 主维度值，如果指定则只返回该值的关联统计 |
| start_time | String | 否 | 开始时间过滤，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 否 | 结束时间过滤，格式：YYYY-MM-DD HH:MM:SS |
| limit | Integer | 否 | 返回结果数量限制，默认为10 |

**示例请求:**
```
GET /api/dimensions/relations?primary_dimension=tenant_id&related_dimension=user_id&primary_value=tenant_123
```

**响应:**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "primary_dimension": "tenant_id",
    "related_dimension": "user_id",
    "relations": [
      {
        "primary_value": "tenant_123",
        "related_values": [
          {
            "value": "user_456",
            "count": 42
          }
        ]
      }
    ]
  }
}
```

## 四、数据导出接口

### 4.1 导出消息数据

**请求路径:** `/export/messages`

**方法:** GET

**功能描述:** 导出符合条件的topic_messages数据

**请求参数:**

| 参数名 | 类型 | 必填 | 描述 |
|--------|------|------|------|
| start_time | String | 是 | 开始时间，格式：YYYY-MM-DD HH:MM:SS |
| end_time | String | 是 | 结束时间，格式：YYYY-MM-DD HH:MM:SS |
| tenant_id | String | 否 | 租户ID筛选 |
| user_id | String | 否 | 用户ID筛选 |
| agent_id | String | 否 | AgentID筛选 |
| terminal_id | String | 否 | 终端ID筛选 |
| topic_type | String | 否 | 主题类型筛选 |
| task_id | String | 否 | 任务ID筛选 |
| format | String | 否 | 导出格式，可选值：csv、json，默认为csv |
| include_payload | Boolean | 否 | 是否包含payload字段，默认为false |
| include_raw | Boolean | 否 | 是否包含raw_message字段，默认为false |

**示例请求:**
```
GET /api/export/messages?tenant_id=tenant_123&start_time=2023-06-01%2000:00:00&end_time=2023-06-07%2023:59:59&format=csv
```

**响应:**
直接返回文件下载流，文件名格式：`topic_messages_YYYYMMDD_HHMMSS.csv` 或 `topic_messages_YYYYMMDD_HHMMSS.json`