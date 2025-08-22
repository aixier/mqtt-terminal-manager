import pika
import re
import json
import os
import sys
import logging
import time
import datetime
import pytz
from dotenv import load_dotenv
from typing import List, Dict, Any, Tuple
import paho.mqtt.client as mqtt

# 设置时区为中国标准时间
china_tz = pytz.timezone('Asia/Shanghai')

# 配置日志
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S %z')
logger = logging.getLogger('task_reply_topics_checker')

# 设置日志处理器的formatter以使用中国时区
for handler in logger.handlers:
    if not handler.formatter:
        handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s', 
                                            '%Y-%m-%d %H:%M:%S %z'))
    handler.formatter.converter = lambda *args: datetime.datetime.now(china_tz).timetuple()

# 加载环境变量
load_dotenv()

# RabbitMQ连接参数
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "8.130.13.226")
RABBITMQ_USERNAME = os.getenv("RABBITMQ_USERNAME", "admin")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "admin20250110")
RABBITMQ_AMQP_PORT = int(os.getenv("RABBITMQ_AMQP_PORT", "8842"))
RABBITMQ_API_PORT = int(os.getenv("RABBITMQ_API_PORT", "8841"))
RABBITMQ_MQTT_PORT = int(os.getenv("RABBITMQ_MQTT_PORT", "8843"))

# 放宽正则表达式匹配条件，匹配多种可能的格式
TOPIC_PATTERN = r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)'
# 另一种可能的模式，不包含msg前缀
ALT_TOPIC_PATTERN = r'(?i)^/?reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)'

# 存储接收到的MQTT消息
received_topics = set()

def get_all_bindings() -> List[Dict[str, Any]]:
    """使用RabbitMQ HTTP API获取所有绑定"""
    import requests
    from requests.auth import HTTPBasicAuth
    
    url = f"http://{RABBITMQ_HOST}:{RABBITMQ_API_PORT}/api/bindings"
    auth = HTTPBasicAuth(RABBITMQ_USERNAME, RABBITMQ_PASSWORD)
    
    try:
        response = requests.get(url, auth=auth)
        response.raise_for_status()
        bindings = response.json()
        logger.info(f"获取到 {len(bindings)} 个绑定")
        return bindings
    except Exception as e:
        logger.error(f"获取绑定失败: {str(e)}")
        return []

def get_all_exchanges() -> List[Dict[str, Any]]:
    """获取所有交换机"""
    import requests
    from requests.auth import HTTPBasicAuth
    
    url = f"http://{RABBITMQ_HOST}:{RABBITMQ_API_PORT}/api/exchanges"
    auth = HTTPBasicAuth(RABBITMQ_USERNAME, RABBITMQ_PASSWORD)
    
    try:
        response = requests.get(url, auth=auth)
        response.raise_for_status()
        exchanges = response.json()
        logger.info(f"获取到 {len(exchanges)} 个交换机")
        return exchanges
    except Exception as e:
        logger.error(f"获取交换机失败: {str(e)}")
        return []

def get_task_reply_topics() -> List[Tuple[str, Dict[str, str]]]:
    """从所有绑定中筛选出符合模式的task_reply_topics并提取参数"""
    bindings = get_all_bindings()
    task_reply_topics = []
    
    # 显示所有绑定信息用于调试
    logger.info("所有绑定信息:")
    for i, binding in enumerate(bindings, 1):
        source = binding.get('source', '')
        destination = binding.get('destination', '')
        routing_key = binding.get('routing_key', '')
        logger.info(f"绑定 {i}: 源={source}, 目标={destination}, 路由键={routing_key}")
        
        # 尝试两种模式匹配
        match = re.match(TOPIC_PATTERN, routing_key)
        if not match:
            match = re.match(ALT_TOPIC_PATTERN, routing_key)
            
        if match:
            # 提取匹配组
            tenant_id, user_id, agent_id, terminal_id = match.groups()
            params = {
                "租户id": tenant_id,
                "用户id": user_id, 
                "agentid": agent_id,
                "终端id": terminal_id
            }
            task_reply_topics.append((routing_key, params))
    
    # 去重 (基于routing_key)
    unique_topics = {}
    for topic, params in task_reply_topics:
        if topic not in unique_topics:
            unique_topics[topic] = params
    
    return [(k, v) for k, v in unique_topics.items()]

def verify_topic_with_amqp(topic: str):
    """使用AMQP连接验证指定的topic"""
    try:
        # 建立连接
        credentials = pika.PlainCredentials(RABBITMQ_USERNAME, RABBITMQ_PASSWORD)
        parameters = pika.ConnectionParameters(
            host=RABBITMQ_HOST,
            port=RABBITMQ_AMQP_PORT,
            credentials=credentials
        )
        
        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()
        logger.info(f"✅ AMQP连接成功")
        
        # 声明一个临时队列
        result = channel.queue_declare(queue='', exclusive=True)
        queue_name = result.method.queue
        
        # 声明topic交换机并绑定队列
        exchange_name = 'amq.topic'  # RabbitMQ默认的topic交换机
        channel.queue_bind(
            exchange=exchange_name,
            queue=queue_name,
            routing_key=topic
        )
        
        logger.info(f"成功绑定队列到topic: {topic}")
        
        # 尝试发送一条测试消息
        test_message = json.dumps({
            "test": True,
            "timestamp": "__TIMESTAMP__",
            "topic": topic
        })
        
        channel.basic_publish(
            exchange=exchange_name,
            routing_key=topic,
            body=test_message
        )
        
        logger.info(f"已发送测试消息到topic: {topic}")
        
        # 尝试接收消息，有些情况下可能需要等待
        method_frame, header_frame, body = channel.basic_get(queue=queue_name, auto_ack=True)
        if method_frame:
            logger.info(f"成功接收到消息: {body.decode()}")
            return True
        else:
            logger.warning(f"未接收到消息，但topic创建成功")
            return True
        
        connection.close()
    except Exception as e:
        logger.error(f"验证topic时出错: {str(e)}")
        return False

def format_topic_output(topic: str, params: Dict[str, str]) -> str:
    """将topic格式化为指定输出格式"""
    return f"/msg/reply/terminal/{params['租户id']}/{params['用户id']}/{params['agentid']}/{params['终端id']}"

# MQTT回调函数
def on_connect(client, userdata, flags, rc):
    logger.info(f"MQTT已连接，状态码: {rc}")
    if rc == 0:
        logger.info("订阅主题: #")  # 订阅所有主题
        client.subscribe("#", qos=0)
    else:
        logger.error(f"MQTT连接失败，返回码: {rc}")

def on_message(client, userdata, msg):
    """处理接收到的MQTT消息"""
    topic = msg.topic
    received_topics.add(topic)
    # 检查是否匹配我们的模式
    match = re.match(TOPIC_PATTERN, topic)
    if not match:
        match = re.match(ALT_TOPIC_PATTERN, topic)
    
    if match:
        tenant_id, user_id, agent_id, terminal_id = match.groups()
        logger.info(f"找到匹配主题: {topic}")
        logger.info(f"租户ID: {tenant_id}, 用户ID: {user_id}, AgentID: {agent_id}, 终端ID: {terminal_id}")

def scan_mqtt_topics():
    """使用MQTT协议扫描所有活跃主题"""
    logger.info("开始通过MQTT扫描主题...")
    client = mqtt.Client()
    client.username_pw_set(RABBITMQ_USERNAME, RABBITMQ_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    
    try:
        client.connect(RABBITMQ_HOST, RABBITMQ_MQTT_PORT, 60)
        client.loop_start()
        
        # 让程序运行一段时间以接收消息
        logger.info("等待10秒钟收集主题...")
        time.sleep(10)
        
        client.loop_stop()
        client.disconnect()
        
        logger.info(f"收集到 {len(received_topics)} 个唯一主题")
        return received_topics
    except Exception as e:
        logger.error(f"MQTT扫描出错: {str(e)}")
        return set()

def main():
    logger.info("开始获取符合模式的task_reply_topics...")
    
    # 获取交换机信息
    exchanges = get_all_exchanges()
    
    # 获取所有符合模式的topics
    topics_with_params = get_task_reply_topics()
    
    if not topics_with_params:
        logger.warning("通过API未找到符合模式的task_reply_topics，尝试MQTT扫描...")
        mqtt_topics = scan_mqtt_topics()
        
        # 从MQTT扫描的主题中筛选
        mqtt_matched_topics = []
        for topic in mqtt_topics:
            match = re.match(TOPIC_PATTERN, topic)
            if not match:
                match = re.match(ALT_TOPIC_PATTERN, topic)
                
            if match:
                tenant_id, user_id, agent_id, terminal_id = match.groups()
                params = {
                    "租户id": tenant_id,
                    "用户id": user_id, 
                    "agentid": agent_id,
                    "终端id": terminal_id
                }
                mqtt_matched_topics.append((topic, params))
        
        if mqtt_matched_topics:
            logger.info(f"通过MQTT找到 {len(mqtt_matched_topics)} 个符合模式的topics")
            print("\n以下是符合格式的topics:")
            for topic, params in mqtt_matched_topics:
                formatted_output = format_topic_output(topic, params)
                print(f"{formatted_output}")
        else:
            logger.warning("MQTT扫描也未找到符合模式的topics")
            print("\n未找到任何符合格式 /msg/reply/terminal/{租户id}/{用户id}/{agentid}/{终端id} 的主题")
            print("请确认RabbitMQ中是否存在此类主题，或者检查主题格式是否与预期不同")
    else:
        logger.info(f"找到 {len(topics_with_params)} 个符合模式的task_reply_topics:")
        print("\n以下是符合格式的topics:")
        for i, (topic, params) in enumerate(topics_with_params, 1):
            formatted_output = format_topic_output(topic, params)
            print(f"{formatted_output}")
    
    logger.info("任务完成")

if __name__ == "__main__":
    main()