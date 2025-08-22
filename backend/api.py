import os
import json
import requests
import paho.mqtt.client as mqtt
import time
import threading
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Dict, Any, Optional
import logging
from pydantic import BaseModel
from sqlalchemy.orm import Session
from database import get_db, TopicMessage, TopicStatus
from models import TopicMessageResponse, TopicMessageListResponse, ApiResponse, TopicStatusResponse, TopicStatusListResponse
from datetime import datetime, timedelta
import httpx
import base64
from config import RabbitMQEnvironment

class RabbitMQClient:
    def __init__(self, environment: RabbitMQEnvironment):
        self.environment = environment
        self.base_url = f"http://{environment.host}:{environment.management_port}/api"
        self.auth = (environment.username, environment.password)
        self.client = httpx.Client(auth=self.auth, timeout=30.0)
        self.headers = {"Content-Type": "application/json"}
        self.mqtt_client = None
        self.mqtt_connected = False
    
    def close(self):
        self.client.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
    
    def _make_request(self, method: str, path: str, data: Any = None) -> httpx.Response:
        url = f"{self.base_url}{path}"
        headers = {"Content-Type": "application/json"}
        
        try:
            if method == "GET":
                response = self.client.get(url, headers=headers)
            elif method == "POST":
                response = self.client.post(url, json=data, headers=headers)
            elif method == "PUT":
                response = self.client.put(url, json=data, headers=headers)
            elif method == "DELETE":
                response = self.client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            error_msg = f"HTTP error: {e.response.status_code} - {e.response.text}"
            raise Exception(error_msg)
        except httpx.RequestError as e:
            raise Exception(f"Request error: {str(e)}")
    
    # 总览信息
    def get_overview(self) -> Dict[str, Any]:
        response = self._make_request("GET", "/overview")
        return response.json()
    
    # 队列管理
    def get_queues(self, vhost: str = "/") -> List[Dict[str, Any]]:
        vhost_encoded = self._encode_vhost(vhost)
        response = self._make_request("GET", f"/queues/{vhost_encoded}")
        return response.json()
    
    def get_queue(self, name: str, vhost: str = "/") -> Dict[str, Any]:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(name)
        response = self._make_request("GET", f"/queues/{vhost_encoded}/{name_encoded}")
        return response.json()
    
    def create_queue(self, name: str, vhost: str = "/", durable: bool = True, 
                     auto_delete: bool = False, arguments: Dict[str, Any] = None) -> Dict[str, Any]:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(name)
        data = {
            "durable": durable,
            "auto_delete": auto_delete,
            "arguments": arguments or {}
        }
        self._make_request("PUT", f"/queues/{vhost_encoded}/{name_encoded}", data)
        return self.get_queue(name, vhost)
    
    def delete_queue(self, name: str, vhost: str = "/") -> bool:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(name)
        self._make_request("DELETE", f"/queues/{vhost_encoded}/{name_encoded}")
        return True
    
    # 交换机管理
    def get_exchanges(self, vhost: str = "/") -> List[Dict[str, Any]]:
        vhost_encoded = self._encode_vhost(vhost)
        response = self._make_request("GET", f"/exchanges/{vhost_encoded}")
        return response.json()
    
    def get_exchange(self, name: str, vhost: str = "/") -> Dict[str, Any]:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(name)
        response = self._make_request("GET", f"/exchanges/{vhost_encoded}/{name_encoded}")
        return response.json()
    
    def create_exchange(self, name: str, type: str, vhost: str = "/", 
                        durable: bool = True, auto_delete: bool = False, 
                        internal: bool = False, arguments: Dict[str, Any] = None) -> Dict[str, Any]:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(name)
        data = {
            "type": type,
            "durable": durable,
            "auto_delete": auto_delete,
            "internal": internal,
            "arguments": arguments or {}
        }
        self._make_request("PUT", f"/exchanges/{vhost_encoded}/{name_encoded}", data)
        return self.get_exchange(name, vhost)
    
    def delete_exchange(self, name: str, vhost: str = "/") -> bool:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(name)
        self._make_request("DELETE", f"/exchanges/{vhost_encoded}/{name_encoded}")
        return True
    
    # 绑定管理
    def get_bindings(self, vhost: str = "/") -> List[Dict[str, Any]]:
        vhost_encoded = self._encode_vhost(vhost)
        response = self._make_request("GET", f"/bindings/{vhost_encoded}")
        return response.json()
    
    def get_queue_bindings(self, queue_name: str, vhost: str = "/") -> List[Dict[str, Any]]:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(queue_name)
        response = self._make_request("GET", f"/queues/{vhost_encoded}/{name_encoded}/bindings")
        return response.json()
    
    def bind_queue(self, queue_name: str, exchange_name: str, routing_key: str = "", 
                   arguments: Dict[str, Any] = None, vhost: str = "/") -> bool:
        vhost_encoded = self._encode_vhost(vhost)
        queue_encoded = self._encode_name(queue_name)
        exchange_encoded = self._encode_name(exchange_name)
        data = {
            "routing_key": routing_key,
            "arguments": arguments or {}
        }
        self._make_request("POST", 
                           f"/bindings/{vhost_encoded}/e/{exchange_encoded}/q/{queue_encoded}", 
                           data)
        return True
    
    def unbind_queue(self, queue_name: str, exchange_name: str, routing_key: str, 
                     vhost: str = "/") -> bool:
        vhost_encoded = self._encode_vhost(vhost)
        queue_encoded = self._encode_name(queue_name)
        exchange_encoded = self._encode_name(exchange_name)
        prop_key = self._encode_name(routing_key)
        self._make_request("DELETE", 
                           f"/bindings/{vhost_encoded}/e/{exchange_encoded}/q/{queue_encoded}/{prop_key}")
        return True
    
    # 消息管理
    def publish_message(self, exchange: str, routing_key: str, payload: str, 
                        properties: Dict[str, Any] = None, vhost: str = "/") -> Dict[str, Any]:
        vhost_encoded = self._encode_vhost(vhost)
        data = {
            "properties": properties or {},
            "routing_key": routing_key,
            "payload": base64.b64encode(payload.encode()).decode(),
            "payload_encoding": "base64"
        }
        response = self._make_request("POST", f"/exchanges/{vhost_encoded}/{exchange}/publish", data)
        return response.json()
    
    def get_messages(self, queue: str, count: int = 5, requeue: bool = True, 
                     encoding: str = "auto", truncate: int = 50000, vhost: str = "/") -> List[Dict[str, Any]]:
        vhost_encoded = self._encode_vhost(vhost)
        name_encoded = self._encode_name(queue)
        
        # 检查是否为MQTT订阅队列
        if queue.startswith("mqtt-subscription-"):
            # MQTT订阅队列是独占的，无法通过HTTP API获取消息
            return [{
                "payload": "MQTT订阅队列是独占的，无法通过HTTP API获取其中的消息。请使用MQTT客户端查看消息流。",
                "payload_bytes": 0,
                "payload_encoding": "string",
                "redelivered": False,
                "exchange": "",
                "routing_key": queue,
                "message_count": 0,
                "properties": {
                    "content_type": "text/plain",
                    "delivery_mode": 1,
                    "headers": {
                        "x-explanation": "MQTT独占队列限制"
                    }
                }
            }]
            
        data = {
            "count": count,
            "requeue": requeue,
            "encoding": encoding,
            "truncate": truncate,
            "ackmode": "reject_requeue_true" if requeue else "ack_requeue_false"
        }
        response = self._make_request("POST", f"/queues/{vhost_encoded}/{name_encoded}/get", data)
        return response.json()
    
    # 节点监控
    def get_nodes(self) -> List[Dict[str, Any]]:
        response = self._make_request("GET", "/nodes")
        return response.json()
    
    def get_node(self, name: str) -> Dict[str, Any]:
        response = self._make_request("GET", f"/nodes/{name}")
        return response.json()
    
    # 用户管理
    def get_users(self) -> List[Dict[str, Any]]:
        response = self._make_request("GET", "/users")
        return response.json()
    
    # 工具方法
    def _encode_vhost(self, vhost: str) -> str:
        if vhost == "/":
            return "%2F"
        return vhost
    
    def _encode_name(self, name: str) -> str:
        return name
    
    # MQTT客户端操作
    def connect_mqtt(self):
        """连接到MQTT代理"""
        if self.mqtt_client is not None:
            return
        
        # 设置MQTT客户端ID
        client_id = f"backend_{uuid.uuid4().hex[:8]}"
        
        # 创建MQTT客户端
        self.mqtt_client = mqtt.Client(client_id=client_id)
        self.mqtt_client.username_pw_set(self.environment.username, self.environment.password)
        
        # 设置回调函数
        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
        self.mqtt_client.on_message = self._on_mqtt_message
        
        # 连接到MQTT代理
        try:
            self.mqtt_client.connect(self.environment.host, self.environment.mqtt_port, 60)
            
            # 在新线程中启动循环
            self.mqtt_client.loop_start()
            
            # 等待连接成功
            retry_count = 0
            while not self.mqtt_connected and retry_count < 5:
                time.sleep(1)
                retry_count += 1
            
            if not self.mqtt_connected:
                raise Exception("MQTT连接超时")
                
        except Exception as e:
            print(f"MQTT连接失败: {str(e)}")
            self.mqtt_client = None
            raise
    
    def disconnect_mqtt(self):
        """断开MQTT连接"""
        if self.mqtt_client is not None:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
            self.mqtt_client = None
            self.mqtt_connected = False
    
    def publish_mqtt_message(self, topic: str, payload: Any, qos: int = 0, retain: bool = False):
        """发布MQTT消息"""
        if self.mqtt_client is None:
            self.connect_mqtt()
        
        # 转换payload为字符串
        if isinstance(payload, (dict, list)):
            payload = json.dumps(payload)
        else:
            payload = str(payload)
        
        # 发布消息
        result = self.mqtt_client.publish(topic, payload, qos=qos, retain=retain)
        
        # 检查发布结果
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            raise Exception(f"消息发布失败，错误码: {result.rc}")
        
        return result
    
    def subscribe_mqtt_topic(self, topic: str, qos: int = 0):
        """订阅MQTT主题"""
        if self.mqtt_client is None:
            self.connect_mqtt()
        
        result = self.mqtt_client.subscribe(topic, qos)
        
        # 检查订阅结果
        if result[0] != mqtt.MQTT_ERR_SUCCESS:
            raise Exception(f"主题订阅失败，错误码: {result[0]}")
        
        return result
    
    def unsubscribe_mqtt_topic(self, topic: str):
        """取消订阅MQTT主题"""
        if self.mqtt_client is None:
            return
        
        result = self.mqtt_client.unsubscribe(topic)
        
        # 检查取消订阅结果
        if result[0] != mqtt.MQTT_ERR_SUCCESS:
            raise Exception(f"取消订阅失败，错误码: {result[0]}")
        
        return result
    
    # MQTT回调函数
    def _on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT连接成功回调"""
        if rc == 0:
            print("MQTT连接成功")
            self.mqtt_connected = True
        else:
            print(f"MQTT连接失败，返回码: {rc}")
            self.mqtt_connected = False
    
    def _on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT断开连接回调"""
        print(f"MQTT连接已断开，返回码: {rc}")
        self.mqtt_connected = False
    
    def _on_mqtt_message(self, client, userdata, message):
        """MQTT消息接收回调"""
        print(f"收到MQTT消息: topic={message.topic}, qos={message.qos}, retain={message.retain}")
        try:
            # 尝试将消息解析为JSON
            payload = json.loads(message.payload.decode())
        except:
            # 解析失败，作为字符串处理
            payload = message.payload.decode()
        
        # 在这里可以处理消息，例如保存到数据库
        print(f"消息内容: {payload}")


# 测试代码
if __name__ == "__main__":
    from config import RabbitMQEnvironment
    
    # 测试环境
    env = RabbitMQEnvironment(
        name="test",
        host="localhost",
        management_port=15672,
        amqp_port=5672,
        mqtt_port=1883,
        mqtt_ws_port=9001,
        stomp_ws_port=15674,
        username="guest",
        password="guest"
    )
    
    # 创建客户端
    client = RabbitMQClient(env)
    
    # 测试API
    overview = client.get_overview()
    print(json.dumps(overview, indent=2))

    # 测试MQTT
    client.connect_mqtt()
    client.publish_mqtt_message("test/topic", {"message": "Hello, MQTT!"})
    client.disconnect_mqtt()

# 定义TopicMessage路由
topic_message_router = APIRouter(
    prefix="/topic-messages",
    tags=["topic_messages"],
    responses={404: {"description": "Not found"}},
)

@topic_message_router.get("/", response_model=TopicMessageListResponse)
async def get_topic_messages(
    topic_type: Optional[str] = None,
    topic_path: Optional[str] = None,
    tenant_id: Optional[str] = None,
    user_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    terminal_id: Optional[str] = None,
    task_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """获取主题消息列表"""
    query = db.query(TopicMessage)
    
    # 应用过滤条件
    if topic_type:
        query = query.filter(TopicMessage.topic_type == topic_type)
    if topic_path:
        query = query.filter(TopicMessage.topic_path.like(f"%{topic_path}%"))
    if tenant_id:
        query = query.filter(TopicMessage.tenant_id == tenant_id)
    if user_id:
        query = query.filter(TopicMessage.user_id == user_id)
    if agent_id:
        query = query.filter(TopicMessage.agent_id == agent_id)
    if terminal_id:
        query = query.filter(TopicMessage.terminal_id == terminal_id)
    if task_id:
        query = query.filter(TopicMessage.task_id == task_id)
    
    # 按时间倒序排序并分页
    messages = query.order_by(TopicMessage.created_at.desc()).offset(offset).limit(limit).all()
    
    # 转换为响应格式
    result = []
    for message in messages:
        result.append(
            TopicMessageResponse(
                id=message.id,
                topic_path=message.topic_path,
                topic_type=message.topic_type,
                tenant_id=message.tenant_id,
                user_id=message.user_id,
                agent_id=message.agent_id,
                terminal_id=message.terminal_id,
                task_id=message.task_id,
                payload=message.payload,
                raw_message=message.raw_message,
                created_at=message.created_at.isoformat()
            )
        )
    
    return TopicMessageListResponse(messages=result)

@topic_message_router.get("/types", response_model=List[str])
async def get_topic_types(db: Session = Depends(get_db)):
    """获取所有主题类型"""
    result = db.query(TopicMessage.topic_type).distinct().all()
    return [r[0] for r in result if r[0]]

@topic_message_router.get("/unique-topics", response_model=ApiResponse)
async def get_unique_topic_paths(
    topic_type: Optional[str] = None,
    search: Optional[str] = None,
    tenant_id: Optional[str] = None,
    user_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    terminal_id: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db)
):
    """获取所有唯一的主题路径，支持分页"""
    try:
        from sqlalchemy import func, distinct, text
        import time
        
        start_time = time.time()
        
        # 构建基础查询 - 使用子查询优化
        if search:
            # 模糊搜索时使用索引提示来优化搜索性能
            search_pattern = f"%{search}%"
            base_query = db.query(
                TopicMessage.topic_path,
                TopicMessage.topic_type,
                TopicMessage.tenant_id,
                TopicMessage.user_id,
                TopicMessage.agent_id,
                TopicMessage.terminal_id
            ).with_hint(TopicMessage, 'USE INDEX (ix_topic_messages_topic_path)', 'mysql')
        else:
            base_query = db.query(
                TopicMessage.topic_path,
                TopicMessage.topic_type,
                TopicMessage.tenant_id,
                TopicMessage.user_id,
                TopicMessage.agent_id,
                TopicMessage.terminal_id
            )
        
        # 应用过滤条件
        if topic_type:
            base_query = base_query.filter(TopicMessage.topic_type == topic_type)
        if search:
            base_query = base_query.filter(TopicMessage.topic_path.ilike(search_pattern))
        if tenant_id:
            base_query = base_query.filter(TopicMessage.tenant_id == tenant_id)
        if user_id:
            base_query = base_query.filter(TopicMessage.user_id == user_id)
        if agent_id:
            base_query = base_query.filter(TopicMessage.agent_id == agent_id)
        if terminal_id:
            base_query = base_query.filter(TopicMessage.terminal_id == terminal_id)
        
        # 计算总数的子查询 - 直接统计不同的主题路径数量
        count_query = db.query(
            func.count(distinct(TopicMessage.topic_path))
        )
        
        # 应用与主查询相同的过滤条件
        if topic_type:
            count_query = count_query.filter(TopicMessage.topic_type == topic_type)
        if search:
            count_query = count_query.filter(TopicMessage.topic_path.ilike(search_pattern))
        if tenant_id:
            count_query = count_query.filter(TopicMessage.tenant_id == tenant_id)
        if user_id:
            count_query = count_query.filter(TopicMessage.user_id == user_id)
        if agent_id:
            count_query = count_query.filter(TopicMessage.agent_id == agent_id)
        if terminal_id:
            count_query = count_query.filter(TopicMessage.terminal_id == terminal_id)
        
        # 获取总数
        total_count = count_query.scalar()
        
        # 应用DISTINCT和排序
        base_query = base_query.distinct().order_by(TopicMessage.topic_path)
        
        # 应用分页
        query = base_query.offset((page - 1) * page_size).limit(page_size)
        
        # 执行查询
        results = query.all()
        
        # 提取唯一的过滤器值
        unique_tenant_ids = set()
        unique_user_ids = set()
        unique_agent_ids = set()
        unique_terminal_ids = set()
        
        # 格式化结果为字典列表
        topics = []
        for row in results:
            topic_path, topic_type, tenant_id, user_id, agent_id, terminal_id = row
            
            # 添加到唯一标识符集合
            if tenant_id:
                unique_tenant_ids.add(tenant_id)
            if user_id:
                unique_user_ids.add(user_id)
            if agent_id:
                unique_agent_ids.add(agent_id)
            if terminal_id:
                unique_terminal_ids.add(terminal_id)
            
            # 添加到主题列表
            topics.append({
                "topic_path": topic_path,
                "topic_type": topic_type,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "agent_id": agent_id,
                "terminal_id": terminal_id
            })
        
        # 获取所有可用的主题类型 - 优化查询
        topic_types_query = db.query(distinct(TopicMessage.topic_type))
        topic_types = [t[0] for t in topic_types_query.all() if t[0]]
        
        end_time = time.time()
        query_time = end_time - start_time
        
        # 构建响应
        response_data = {
            "topics": topics,
            "total": total_count,
            "page": page,
            "page_size": page_size,
            "query_time_ms": round(query_time * 1000, 2),
            "filters": {
                "tenant_ids": list(unique_tenant_ids),
                "user_ids": list(unique_user_ids),
                "agent_ids": list(unique_agent_ids),
                "terminal_ids": list(unique_terminal_ids),
                "topic_types": topic_types
            }
        }
        
        return ApiResponse(success=True, data=response_data)
    except Exception as e:
        logging.error(f"获取唯一主题路径失败: {str(e)}")
        return ApiResponse(success=False, message=f"获取唯一主题路径失败: {str(e)}")

@topic_message_router.get("/{message_id}", response_model=TopicMessageResponse)
async def get_topic_message(message_id: int, db: Session = Depends(get_db)):
    """根据ID获取特定主题消息"""
    message = db.query(TopicMessage).filter(TopicMessage.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="消息不存在")
    
    return TopicMessageResponse(
        id=message.id,
        topic_path=message.topic_path,
        topic_type=message.topic_type,
        tenant_id=message.tenant_id,
        user_id=message.user_id,
        agent_id=message.agent_id,
        terminal_id=message.terminal_id,
        task_id=message.task_id,
        payload=message.payload,
        raw_message=message.raw_message,
        created_at=message.created_at.isoformat()
    )

# 定义TopicStatus路由
topic_status_router = APIRouter(
    prefix="/topic-statuses",
    tags=["topic_statuses"],
    responses={404: {"description": "Not found"}},
)

@topic_status_router.get("/", response_model=TopicStatusListResponse)
async def get_topic_statuses(
    topic_path: Optional[str] = None,
    tenant_id: Optional[str] = None,
    user_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    terminal_id: Optional[str] = None,
    task_id: Optional[str] = None,
    execute_id: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """获取主题状态列表，支持多种过滤条件"""
    query = db.query(TopicStatus)
    
    # 应用过滤条件
    if topic_path:
        query = query.filter(TopicStatus.topic_path.like(f"%{topic_path}%"))
    if tenant_id:
        query = query.filter(TopicStatus.tenant_id == tenant_id)
    if user_id:
        query = query.filter(TopicStatus.user_id == user_id)
    if agent_id:
        query = query.filter(TopicStatus.agent_id == agent_id)
    if terminal_id:
        query = query.filter(TopicStatus.terminal_id == terminal_id)
    if task_id:
        query = query.filter(TopicStatus.task_id == task_id)
    if execute_id:
        query = query.filter(TopicStatus.execute_id == execute_id)
    if status:
        query = query.filter(TopicStatus.status == status)
    
    # 按更新时间倒序排序
    statuses = query.order_by(TopicStatus.updated_at.desc()).all()
    
    # 转换为响应格式
    result = []
    for status_item in statuses:
        result.append(
            TopicStatusResponse(
                id=status_item.id,
                topic_path=status_item.topic_path,
                tenant_id=status_item.tenant_id,
                user_id=status_item.user_id,
                agent_id=status_item.agent_id,
                terminal_id=status_item.terminal_id,
                task_id=status_item.task_id,
                execute_id=status_item.execute_id,
                status=status_item.status,
                meta=status_item.meta,
                message=status_item.message,
                updated_at=status_item.updated_at.isoformat()
            )
        )
    
    return TopicStatusListResponse(statuses=result)

@topic_status_router.get("/{task_id}", response_model=TopicStatusListResponse)
async def get_topic_status_by_task_id(task_id: str, db: Session = Depends(get_db)):
    """根据任务ID获取主题状态"""
    statuses = db.query(TopicStatus).filter(TopicStatus.task_id == task_id).order_by(TopicStatus.updated_at.desc()).all()
    
    if not statuses:
        raise HTTPException(status_code=404, detail="未找到相关主题状态")
    
    # 转换为响应格式
    result = []
    for status_item in statuses:
        result.append(
            TopicStatusResponse(
                id=status_item.id,
                topic_path=status_item.topic_path,
                tenant_id=status_item.tenant_id,
                user_id=status_item.user_id,
                agent_id=status_item.agent_id,
                terminal_id=status_item.terminal_id,
                task_id=status_item.task_id,
                execute_id=status_item.execute_id,
                status=status_item.status,
                meta=status_item.meta,
                message=status_item.message,
                updated_at=status_item.updated_at.isoformat()
            )
        )
    
    return TopicStatusListResponse(statuses=result)

@topic_status_router.get("/terminal/{terminal_id}", response_model=TopicStatusListResponse)
async def get_topic_statuses_by_terminal_id(terminal_id: str, db: Session = Depends(get_db)):
    """根据终端ID获取主题状态"""
    statuses = db.query(TopicStatus).filter(TopicStatus.terminal_id == terminal_id).order_by(TopicStatus.updated_at.desc()).all()
    
    if not statuses:
        raise HTTPException(status_code=404, detail="未找到相关主题状态")
    
    # 转换为响应格式
    result = []
    for status_item in statuses:
        result.append(
            TopicStatusResponse(
                id=status_item.id,
                topic_path=status_item.topic_path,
                tenant_id=status_item.tenant_id,
                user_id=status_item.user_id,
                agent_id=status_item.agent_id,
                terminal_id=status_item.terminal_id,
                task_id=status_item.task_id,
                execute_id=status_item.execute_id,
                status=status_item.status,
                meta=status_item.meta,
                message=status_item.message,
                updated_at=status_item.updated_at.isoformat()
            )
        )
    
    return TopicStatusListResponse(statuses=result)

@topic_status_router.get("/agent/{agent_id}", response_model=TopicStatusListResponse)
async def get_topic_statuses_by_agent_id(agent_id: str, db: Session = Depends(get_db)):
    """根据代理ID获取主题状态"""
    statuses = db.query(TopicStatus).filter(TopicStatus.agent_id == agent_id).order_by(TopicStatus.updated_at.desc()).all()
    
    if not statuses:
        raise HTTPException(status_code=404, detail="未找到相关主题状态")
    
    # 转换为响应格式
    result = []
    for status_item in statuses:
        result.append(
            TopicStatusResponse(
                id=status_item.id,
                topic_path=status_item.topic_path,
                tenant_id=status_item.tenant_id,
                user_id=status_item.user_id,
                agent_id=status_item.agent_id,
                terminal_id=status_item.terminal_id,
                task_id=status_item.task_id,
                execute_id=status_item.execute_id,
                status=status_item.status,
                meta=status_item.meta,
                message=status_item.message,
                updated_at=status_item.updated_at.isoformat()
            )
        )
    
    return TopicStatusListResponse(statuses=result) 