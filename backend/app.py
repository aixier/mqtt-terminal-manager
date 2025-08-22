import time
import re
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Depends, HTTPException, status, Header, Query, Body, Path, BackgroundTasks
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.middleware.cors import CORSMiddleware
import jwt
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, not_, text, func, distinct
import pytz

from config import (
    env_manager, RabbitMQEnvironment, JWT_SECRET_KEY, 
    JWT_ALGORITHM, JWT_EXPIRATION_TIME_MINUTES, CORS_ORIGINS, API_PREFIX, NODE_PATH_PARAM, TOPIC_ID_PARAM, TOPIC_PATH_PARAM
)
from models import (
    ApiResponse, LoginRequest, TokenResponse, 
    EnvironmentResponse, EnvironmentCreate, EnvironmentListResponse,
    QueueInfo, QueueResponse, QueueListResponse,
    ExchangeInfo, ExchangeResponse, ExchangeListResponse,
    BindingInfo, BindingResponse, BindingListResponse,
    PublishMessageRequest, MessageResponse, MessageListResponse,
    OverviewStats, TopicCreate, TopicUpdate, TopicResponse, TopicListResponse,
    TopicStatusResponse, TopicStatusListResponse, TopicMessageResponse, 
    TopicMessageListResponse
)
from api import RabbitMQClient, topic_message_router, topic_status_router
from database import get_db, Topic, TopicStatus, TopicMessage, create_tables
from topic_status_service import start_topic_status_service
from all_topic_monitoring_service import start_all_topic_monitoring_service
from routes.statistics import router as statistics_router

# 定义严格匹配四段路径的正则表达式
STRICT_TOPIC_PATTERN = r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)$'

# 在app创建之前添加OpenAPI/Documentation配置
# 创建FastAPI应用
app = FastAPI(
    title="MQTT Terminal 后端API",
    description="MQTT消息终端管理系统后端API接口",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=[
        {
            "name": "RabbitMQ管理",
            "description": "RabbitMQ服务器资源管理相关接口"
        },
        {
            "name": "主题管理",
            "description": "主题管理相关接口"
        },
        {
            "name": "消息管理",
            "description": "消息发布/订阅/查询相关接口"
        }
    ]
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*", "Authorization", "Content-Type"],
    expose_headers=["*"],
    max_age=86400,  # 预检请求缓存时间（秒）
)

# 认证相关
security = HTTPBasic()

def create_token(data: dict):
    to_encode = data.copy()
    # 使用中国标准时间设置过期时间
    china_tz = pytz.timezone('Asia/Shanghai')
    expire = datetime.now(china_tz) + timedelta(minutes=JWT_EXPIRATION_TIME_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def get_current_environment(authorization: str = Header(None)) -> RabbitMQEnvironment:
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        token_type, token = authorization.split()
        if token_type.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token type",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        env_name = payload.get("env_name")
        if env_name is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        environment = env_manager.get_environment(env_name)
        if environment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Environment not found",
            )
        
        return environment
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

# 后台任务：清理不符合标准格式的主题状态记录
def cleanup_invalid_topic_statuses(db: Session):
    try:
        # 查找不符合标准格式的记录
        invalid_topics = []
        all_topics = db.query(TopicStatus).all()
        for topic in all_topics:
            if not re.match(STRICT_TOPIC_PATTERN, topic.topic_path):
                invalid_topics.append(topic.id)
        
        if invalid_topics:
            print(f"发现 {len(invalid_topics)} 条不符合标准格式的主题状态记录，准备清理...")
            # 删除这些记录
            db.query(TopicStatus).filter(TopicStatus.id.in_(invalid_topics)).delete(synchronize_session='fetch')
            db.commit()
            print(f"已清理 {len(invalid_topics)} 条不符合标准格式的主题状态记录")
    except Exception as e:
        print(f"清理不符合标准格式的主题状态记录时出错: {str(e)}")
        db.rollback()

# API路由
@app.get("/")
def root():
    return {"message": "RabbitMQ管理系统API"}

# 处理预检请求
@app.options("/{full_path:path}")
async def options_route(full_path: str):
    return {}  # 返回空响应，FastAPI会自动添加CORS头

# 认证API
@app.post(f"{API_PREFIX}/auth/login", response_model=TokenResponse)
def login(login_data: LoginRequest):
    try:
        # 简化认证：仅检查环境配置中是否包含相应的凭据
        for env in env_manager.get_all_environments():
            if env.username == login_data.username and env.password == login_data.password:
                access_token = create_token({"env_name": env.name})
                return TokenResponse(access_token=access_token)
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"},
        )
    except Exception as e:
        print(f"Login error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}",
        )

# 环境管理API
@app.get(f"{API_PREFIX}/environments", response_model=EnvironmentListResponse)
def get_environments():
    """获取所有环境配置"""
    environments = env_manager.get_all_environments()
    env_responses = []
    for env in environments:
        env_responses.append(
            EnvironmentResponse(
                name=env.name,
                host=env.host,
                management_port=env.management_port,
                amqp_port=env.amqp_port,
                mqtt_port=env.mqtt_port,
                mqtt_ws_port=env.mqtt_ws_port,
                stomp_ws_port=env.stomp_ws_port,
                username=env.username
            )
        )
    return EnvironmentListResponse(environments=env_responses)

@app.post(f"{API_PREFIX}/environments", response_model=ApiResponse)
def create_environment(env_data: EnvironmentCreate):
    """创建新的环境配置"""
    try:
        new_env = RabbitMQEnvironment(
            name=env_data.name,
            host=env_data.host,
            management_port=env_data.management_port,
            amqp_port=env_data.amqp_port,
            mqtt_port=env_data.mqtt_port,
            mqtt_ws_port=env_data.mqtt_ws_port,
            stomp_ws_port=env_data.stomp_ws_port,
            username=env_data.username,
            password=env_data.password
        )
        env_manager.add_environment(new_env)
        return ApiResponse(success=True, message=f"环境 {env_data.name} 创建成功")
    except Exception as e:
        return ApiResponse(success=False, message=f"创建环境失败: {str(e)}")

@app.delete(f"{API_PREFIX}/environments/{{name}}", response_model=ApiResponse)
def delete_environment(name: str):
    """删除指定的环境配置"""
    try:
        env_manager.remove_environment(name)
        return ApiResponse(success=True, message=f"环境 {name} 删除成功")
    except Exception as e:
        return ApiResponse(success=False, message=f"删除环境失败: {str(e)}")

# RabbitMQ管理API
@app.get(f"{API_PREFIX}/topics", response_model=TopicListResponse)
def get_topics(db: Session = Depends(get_db)):
    """获取所有主题"""
    topics = db.query(Topic).all()
    result = []
    for topic in topics:
        result.append(
            TopicResponse(
                id=topic.id,
                name=topic.name,
                topic_path=topic.topic_path,
                description=topic.description,
                qos=topic.qos,
                retain=topic.retain,
                created_at=topic.created_at.isoformat()
            )
        )
    return TopicListResponse(topics=result)

@app.post(f"{API_PREFIX}/topics", response_model=ApiResponse)
def create_topic(topic_data: TopicCreate, db: Session = Depends(get_db)):
    """创建新主题"""
    try:
        # 检查主题是否已存在
        existing_topic = db.query(Topic).filter(
            or_(
                Topic.name == topic_data.name,
                Topic.topic_path == topic_data.topic_path
            )
        ).first()
        
        if existing_topic:
            return ApiResponse(success=False, message="主题名称或路径已存在")
        
        # 创建新主题
        new_topic = Topic(
            name=topic_data.name,
            topic_path=topic_data.topic_path,
            description=topic_data.description,
            qos=topic_data.qos,
            retain=topic_data.retain
        )
        
        db.add(new_topic)
        db.commit()
        db.refresh(new_topic)
        
        return ApiResponse(
            success=True, 
            message="主题创建成功",
            data=TopicResponse(
                id=new_topic.id,
                name=new_topic.name,
                topic_path=new_topic.topic_path,
                description=new_topic.description,
                qos=new_topic.qos,
                retain=new_topic.retain,
                created_at=new_topic.created_at.isoformat()
            )
        )
    except Exception as e:
        db.rollback()
        return ApiResponse(success=False, message=f"创建主题失败: {str(e)}")

@app.get(f"{API_PREFIX}/topics/{{topic_id}}", response_model=TopicResponse)
def get_topic(topic_id: int, db: Session = Depends(get_db)):
    """根据ID获取特定主题"""
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="主题不存在")
    
    return TopicResponse(
        id=topic.id,
        name=topic.name,
        topic_path=topic.topic_path,
        description=topic.description,
        qos=topic.qos,
        retain=topic.retain,
        created_at=topic.created_at.isoformat()
    )

@app.put(f"{API_PREFIX}/topics/{{topic_id}}", response_model=ApiResponse)
def update_topic(topic_id: int, topic_data: TopicUpdate, db: Session = Depends(get_db)):
    """更新特定主题"""
    try:
        topic = db.query(Topic).filter(Topic.id == topic_id).first()
        if not topic:
            raise HTTPException(status_code=404, detail="主题不存在")
        
        # 检查主题名称和路径是否已被其他主题使用
        existing_topic = db.query(Topic).filter(
            and_(
                or_(
                    Topic.name == topic_data.name,
                    Topic.topic_path == topic_data.topic_path
                ),
                Topic.id != topic_id
            )
        ).first()
        
        if existing_topic:
            return ApiResponse(success=False, message="主题名称或路径已被其他主题使用")
        
        # 更新主题
        topic.name = topic_data.name
        topic.topic_path = topic_data.topic_path
        topic.description = topic_data.description
        topic.qos = topic_data.qos
        topic.retain = topic_data.retain
        
        db.commit()
        db.refresh(topic)
        
        return ApiResponse(
            success=True, 
            message="主题更新成功",
            data=TopicResponse(
                id=topic.id,
                name=topic.name,
                topic_path=topic.topic_path,
                description=topic.description,
                qos=topic.qos,
                retain=topic.retain,
                created_at=topic.created_at.isoformat()
            )
        )
    except Exception as e:
        db.rollback()
        return ApiResponse(success=False, message=f"更新主题失败: {str(e)}")

@app.delete(f"{API_PREFIX}/topics/{{topic_id}}", response_model=ApiResponse)
def delete_topic(topic_id: int, db: Session = Depends(get_db)):
    """删除特定主题"""
    try:
        topic = db.query(Topic).filter(Topic.id == topic_id).first()
        if not topic:
            raise HTTPException(status_code=404, detail="主题不存在")
        
        db.delete(topic)
        db.commit()
        
        return ApiResponse(success=True, message="主题删除成功")
    except Exception as e:
        db.rollback()
        return ApiResponse(success=False, message=f"删除主题失败: {str(e)}")

@app.get(f"{API_PREFIX}/queues/{{name}}", response_model=ApiResponse)
def get_queue(name: str, vhost: str = "/", authorization: str = Header(None)):
    """获取特定队列信息"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            queue = client.get_queue(name, vhost)
            return ApiResponse(success=True, data=queue)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取队列信息失败: {str(e)}")

@app.get(f"{API_PREFIX}/exchanges/{{name}}", response_model=ApiResponse)
def get_exchange(name: str, vhost: str = "/", authorization: str = Header(None)):
    """获取特定交换机信息"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            exchange = client.get_exchange(name, vhost)
            return ApiResponse(success=True, data=exchange)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取交换机信息失败: {str(e)}")

@app.delete(f"{API_PREFIX}/exchanges/{{name}}", response_model=ApiResponse)
def delete_exchange(name: str, vhost: str = "/", authorization: str = Header(None)):
    """删除特定交换机"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            client.delete_exchange(name, vhost)
            return ApiResponse(success=True, message=f"交换机 {name} 已删除")
    except Exception as e:
        return ApiResponse(success=False, message=f"删除交换机失败: {str(e)}")

@app.get(f"{API_PREFIX}/queues/{{queue_name}}/bindings", response_model=ApiResponse)
def get_queue_bindings(queue_name: str, vhost: str = "/", authorization: str = Header(None)):
    """获取队列的绑定关系"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            bindings = client.get_queue_bindings(queue_name, vhost)
            return ApiResponse(success=True, data=bindings)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取队列绑定失败: {str(e)}")

@app.post(f"{API_PREFIX}/bindings", response_model=ApiResponse)
def create_binding(binding_data: BindingInfo, authorization: str = Header(None)):
    """创建新的绑定关系"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            # 提取参数
            source = binding_data.source
            destination = binding_data.destination
            destination_type = binding_data.destination_type
            routing_key = binding_data.routing_key
            arguments = binding_data.arguments
            vhost = binding_data.vhost
            
            # 根据目标类型进行不同的绑定操作
            if destination_type == "queue":
                success = client.bind_queue(
                    queue_name=destination,
                    exchange_name=source,
                    routing_key=routing_key,
                    arguments=arguments,
                    vhost=vhost
                )
            else:
                return ApiResponse(success=False, message=f"不支持的目标类型: {destination_type}")
            
            if success:
                return ApiResponse(success=True, message="绑定创建成功")
            else:
                return ApiResponse(success=False, message="绑定创建失败")
    except Exception as e:
        return ApiResponse(success=False, message=f"创建绑定失败: {str(e)}")

@app.delete(f"{API_PREFIX}/bindings", response_model=ApiResponse)
def delete_binding(
    source: str, 
    destination: str, 
    routing_key: str = "", 
    destination_type: str = "queue",
    vhost: str = "/", 
    authorization: str = Header(None)
):
    """删除绑定关系"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            if destination_type == "queue":
                success = client.unbind_queue(
                    queue_name=destination,
                    exchange_name=source,
                    routing_key=routing_key,
                    vhost=vhost
                )
            else:
                return ApiResponse(success=False, message=f"不支持的目标类型: {destination_type}")
            
            if success:
                return ApiResponse(success=True, message="绑定删除成功")
            else:
                return ApiResponse(success=False, message="绑定删除失败")
    except Exception as e:
        return ApiResponse(success=False, message=f"删除绑定失败: {str(e)}")

@app.get(f"{API_PREFIX}/overview", response_model=ApiResponse)
def get_overview(authorization: str = Header(None)):
    """获取RabbitMQ系统总览信息"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            overview = client.get_overview()
            return ApiResponse(success=True, data=overview)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取总览信息失败: {str(e)}")

@app.get(f"{API_PREFIX}/queues", response_model=ApiResponse)
def get_queues(vhost: str = "/", authorization: str = Header(None)):
    """获取所有队列"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            queues = client.get_queues(vhost)
            return ApiResponse(success=True, data=queues)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取队列列表失败: {str(e)}")

@app.get(f"{API_PREFIX}/exchanges", response_model=ApiResponse)
def get_exchanges(vhost: str = "/", authorization: str = Header(None)):
    """获取所有交换机"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            exchanges = client.get_exchanges(vhost)
            return ApiResponse(success=True, data=exchanges)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取交换机列表失败: {str(e)}")

@app.post(f"{API_PREFIX}/exchanges", response_model=ApiResponse)
def create_exchange(exchange_info: ExchangeInfo, authorization: str = Header(None)):
    """创建新的交换机"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            exchange = client.create_exchange(
                name=exchange_info.name,
                type=exchange_info.type,
                vhost=exchange_info.vhost,
                durable=exchange_info.durable,
                auto_delete=exchange_info.auto_delete,
                internal=exchange_info.internal,
                arguments=exchange_info.arguments
            )
            return ApiResponse(success=True, data=exchange, message="交换机创建成功")
    except Exception as e:
        return ApiResponse(success=False, message=f"创建交换机失败: {str(e)}")

@app.get(f"{API_PREFIX}/bindings", response_model=ApiResponse)
def get_bindings(vhost: str = "/", authorization: str = Header(None)):
    """获取所有绑定"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            bindings = client.get_bindings(vhost)
            return ApiResponse(success=True, data=bindings)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取绑定列表失败: {str(e)}")

@app.post(f"{API_PREFIX}/messages/publish", response_model=ApiResponse)
def publish_message(publish_request: PublishMessageRequest, authorization: str = Header(None)):
    """发布消息到交换机"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            result = client.publish_message(
                exchange=publish_request.exchange,
                routing_key=publish_request.routing_key,
                payload=publish_request.message.payload,
                properties=publish_request.message.properties
            )
            return ApiResponse(success=True, data=result, message="消息发布成功")
    except Exception as e:
        return ApiResponse(success=False, message=f"发布消息失败: {str(e)}")

@app.get(f"{API_PREFIX}/messages/{{queue}}", response_model=ApiResponse)
def get_messages(
    queue: str, 
    count: int = 5, 
    requeue: bool = True, 
    vhost: str = "/", 
    authorization: str = Header(None)
):
    """从队列中获取消息"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            messages = client.get_messages(queue, count, requeue, vhost=vhost)
            return ApiResponse(success=True, data=messages)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取消息失败: {str(e)}")

@app.get(f"{API_PREFIX}/nodes", response_model=ApiResponse)
def get_nodes(authorization: str = Header(None)):
    """获取所有节点"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            nodes = client.get_nodes()
            return ApiResponse(success=True, data=nodes)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取节点列表失败: {str(e)}")

@app.post(f"{API_PREFIX}/mqtt/publish", response_model=ApiResponse)
def publish_mqtt_message(
    data: Dict[str, Any], 
    authorization: str = Header(None)
):
    """发布MQTT消息"""
    try:
        env = get_current_environment(authorization)
        topic = data.get("topic")
        payload = data.get("payload")
        qos = data.get("qos", 0)
        retain = data.get("retain", False)
        
        if not topic:
            return ApiResponse(success=False, message="缺少主题(topic)参数")
        
        with RabbitMQClient(env) as client:
            client.connect_mqtt()
            result = client.publish_mqtt_message(topic, payload, qos, retain)
            return ApiResponse(success=True, message="MQTT消息发布成功")
    except Exception as e:
        return ApiResponse(success=False, message=f"发布MQTT消息失败: {str(e)}")

@app.post(f"{API_PREFIX}/mqtt/subscribe", response_model=ApiResponse)
def subscribe_mqtt_topic(
    data: Dict[str, Any], 
    authorization: str = Header(None)
):
    """订阅MQTT主题"""
    try:
        env = get_current_environment(authorization)
        topic = data.get("topic")
        qos = data.get("qos", 0)
        
        if not topic:
            return ApiResponse(success=False, message="缺少主题(topic)参数")
        
        with RabbitMQClient(env) as client:
            client.connect_mqtt()
            result = client.subscribe_mqtt_topic(topic, qos)
            return ApiResponse(success=True, message=f"成功订阅MQTT主题: {topic}")
    except Exception as e:
        return ApiResponse(success=False, message=f"订阅MQTT主题失败: {str(e)}")

@app.post(f"{API_PREFIX}/mqtt/unsubscribe", response_model=ApiResponse)
def unsubscribe_mqtt_topic(
    data: Dict[str, Any], 
    authorization: str = Header(None)
):
    """取消订阅MQTT主题"""
    try:
        env = get_current_environment(authorization)
        topic = data.get("topic")
        
        if not topic:
            return ApiResponse(success=False, message="缺少主题(topic)参数")
        
        with RabbitMQClient(env) as client:
            client.connect_mqtt()
            result = client.unsubscribe_mqtt_topic(topic)
            return ApiResponse(success=True, message=f"成功取消订阅MQTT主题: {topic}")
    except Exception as e:
        return ApiResponse(success=False, message=f"取消订阅MQTT主题失败: {str(e)}")

@app.get(f"{API_PREFIX}/nodes/{{name}}", response_model=ApiResponse)
def get_node(name: str, authorization: str = Header(None)):
    """获取特定节点信息"""
    try:
        env = get_current_environment(authorization)
        with RabbitMQClient(env) as client:
            node = client.get_node(name)
            return ApiResponse(success=True, data=node)
    except Exception as e:
        return ApiResponse(success=False, message=f"获取节点信息失败: {str(e)}")

# 在应用启动时启动topic状态监控服务
@app.on_event("startup")
async def startup_event():
    # 创建数据库表
    create_tables()
    
    # 清理过期的MQTT订阅队列
    try:
        from clean_stale_queues import find_stale_queues, list_queues, list_connections, delete_queue
        # 使用生产环境配置
        environment = env_manager.get_environment('production')
        if not environment:
            environment = env_manager.get_default_environment()
            print("未找到生产环境配置，使用默认环境")
        
        print(f"正在检查过期队列 - MQTT主机: {environment.host}, 管理端口: {environment.management_port}")
        
        # 获取队列和连接信息
        all_queues = list_queues(
            environment.host, 
            environment.management_port, 
            "/", 
            environment.username, 
            environment.password
        )
        all_connections = list_connections(
            environment.host, 
            environment.management_port, 
            environment.username, 
            environment.password
        )
        
        # 查找过期队列
        stale_queues = find_stale_queues(all_queues, all_connections)
        print(f"发现 {len(stale_queues)} 个过期的MQTT订阅队列")
        
        # 删除过期队列
        for queue in stale_queues:
            queue_name = queue.get('name', '')
            delete_queue(
                environment.host, 
                environment.management_port, 
                "/", 
                queue_name, 
                environment.username, 
                environment.password
            )
        print(f"已清理过期的MQTT订阅队列")
    except Exception as e:
        print(f"清理过期队列时出错: {str(e)}")
    
    # 检查环境变量，控制是否启动Topic状态监控服务
    enable_topic_status_service = os.environ.get("ENABLE_TOPIC_STATUS_SERVICE", "true").lower() == "true"
    enable_all_topic_monitoring = os.environ.get("ENABLE_ALL_TOPIC_MONITORING", "true").lower() == "true"
    
    if enable_topic_status_service:
        # 启动Topic状态监控服务
        topic_status_service = start_topic_status_service()
        print("已启动Topic状态监控服务")
    else:
        print("Topic状态监控服务已禁用")
    
    if enable_all_topic_monitoring:
        # 启动全部Topic监控服务
        all_topic_service = start_all_topic_monitoring_service()
        print("已启动全部Topic监控服务")
    else:
        print("全部Topic监控服务已禁用")
    
    # 注册API路由
    app.include_router(topic_message_router, prefix=API_PREFIX)
    app.include_router(topic_status_router, prefix=API_PREFIX)
    app.include_router(statistics_router, prefix=f"{API_PREFIX}/statistics")
    
    print("应用启动完成")

# 清理不符合标准格式的主题状态记录
@app.post(f"{API_PREFIX}/cleanup-invalid-topics", response_model=ApiResponse)
def cleanup_invalid_topics(background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    """清理数据库中不符合标准格式的主题状态记录"""
    background_tasks.add_task(cleanup_invalid_topic_statuses, db)
    return ApiResponse(success=True, message="已开始清理不符合标准格式的主题状态记录")

@app.get(f"{API_PREFIX}/unique-topics", response_model=ApiResponse)
def get_unique_topic_paths(db: Session = Depends(get_db)):
    """获取所有唯一的主题路径"""
    try:
        # 优化查询：直接使用distinct查询避免子查询
        topic_paths = db.query(distinct(TopicMessage.topic_path)).all()
        
        # 提取结果
        unique_topics = [path[0] for path in topic_paths]
        
        # 按字母顺序排序
        unique_topics.sort()
        
        return ApiResponse(success=True, data=unique_topics)
    except Exception as e:
        print(f"获取唯一主题路径失败: {str(e)}")
        return ApiResponse(success=False, message=f"获取唯一主题路径失败: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 