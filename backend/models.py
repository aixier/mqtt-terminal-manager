from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field


# 认证相关模型
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# 环境相关模型
class EnvironmentBase(BaseModel):
    name: str
    host: str
    management_port: int
    amqp_port: int
    mqtt_port: int
    mqtt_ws_port: int
    stomp_ws_port: int
    username: str


class EnvironmentCreate(EnvironmentBase):
    password: str


class EnvironmentResponse(EnvironmentBase):
    pass


class EnvironmentListResponse(BaseModel):
    environments: List[EnvironmentResponse]


# 队列相关模型
class QueueInfo(BaseModel):
    name: str
    vhost: str = "/"
    durable: bool = True
    auto_delete: bool = False
    arguments: Dict[str, Any] = Field(default_factory=dict)


class QueueStats(BaseModel):
    messages: int
    messages_ready: int
    messages_unacknowledged: int
    consumers: int


class QueueResponse(QueueInfo):
    stats: QueueStats


class QueueListResponse(BaseModel):
    queues: List[QueueResponse]


# 交换机相关模型
class ExchangeInfo(BaseModel):
    name: str
    vhost: str = "/"
    type: str
    durable: bool = True
    auto_delete: bool = False
    internal: bool = False
    arguments: Dict[str, Any] = Field(default_factory=dict)


class ExchangeResponse(ExchangeInfo):
    pass


class ExchangeListResponse(BaseModel):
    exchanges: List[ExchangeResponse]


# 绑定相关模型
class BindingInfo(BaseModel):
    source: str
    destination: str
    destination_type: str = "queue"  # queue或exchange
    routing_key: str = ""
    arguments: Dict[str, Any] = Field(default_factory=dict)
    vhost: str = "/"


class BindingResponse(BindingInfo):
    pass


class BindingListResponse(BaseModel):
    bindings: List[BindingResponse]


# 消息相关模型
class MessageContent(BaseModel):
    payload: str
    properties: Dict[str, Any] = Field(default_factory=dict)


class PublishMessageRequest(BaseModel):
    exchange: str
    routing_key: str
    message: MessageContent


class MessageResponse(BaseModel):
    payload: str
    properties: Dict[str, Any]
    routing_key: str
    exchange: str
    message_count: int
    redelivered: bool


class MessageListResponse(BaseModel):
    messages: List[MessageResponse]


# 监控相关模型
class NodeStats(BaseModel):
    name: str
    type: str
    uptime: int
    memory_used: int
    disk_free: int
    proc_used: int
    proc_total: int
    fd_used: int
    fd_total: int


class OverviewStats(BaseModel):
    queue_totals: Dict[str, int]
    message_stats: Dict[str, int]
    object_totals: Dict[str, int]
    node_stats: NodeStats


# 响应基类
class ApiResponse(BaseModel):
    success: bool
    message: str = ""
    data: Optional[Any] = None


# Topic管理相关模型
class TopicCreate(BaseModel):
    name: str
    topic_path: str
    description: str = ""
    qos: int = 0
    retain: bool = False


class TopicUpdate(BaseModel):
    name: str
    topic_path: str
    description: str = ""
    qos: int = 0
    retain: bool = False


class TopicResponse(BaseModel):
    id: int
    name: str
    topic_path: str
    description: str
    qos: int
    retain: bool
    created_at: str


class TopicListResponse(BaseModel):
    topics: List[TopicResponse]


# Topic状态相关模型
class TaskMeta(BaseModel):
    id: str
    running: bool
    paused: bool
    started: bool
    process: int = 0
    total_num: int = 0
    executed_num: int = 0


class TopicStatusCreate(BaseModel):
    topic_path: str
    tenant_id: str
    user_id: str
    agent_id: str
    terminal_id: str
    task_id: str
    execute_id: str
    status: str
    meta: TaskMeta
    message: str


class TopicStatusResponse(BaseModel):
    id: int
    topic_path: str
    tenant_id: str
    user_id: str
    agent_id: str
    terminal_id: str
    task_id: str
    execute_id: str
    status: str
    meta: Dict[str, Any]
    message: str
    updated_at: str


class TopicStatusListResponse(BaseModel):
    statuses: List[TopicStatusResponse]


# 所有主题消息相关模型
class TopicMessageResponse(BaseModel):
    id: int
    topic_path: str
    topic_type: str
    tenant_id: Optional[str] = None
    user_id: Optional[str] = None
    agent_id: Optional[str] = None
    terminal_id: Optional[str] = None
    task_id: Optional[str] = None
    payload: Optional[Dict[str, Any]] = None
    raw_message: str
    created_at: str


class TopicMessageListResponse(BaseModel):
    messages: List[TopicMessageResponse] 