import paho.mqtt.client as mqtt
import pika
import time
import json
import websocket
import requests
import logging
import os
from dotenv import load_dotenv

# 设置日志
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('rabbitmq_protocol_tester')

# 配置信息
HOST = "8.130.13.226"
USERNAME = "admin"
PASSWORD = "admin20250110"

# 端口配置
MQTT_PORT = 8843          # MQTT直连
MQTT_WS_PORT = 8845       # MQTT WebSocket
AMQP_PORT = 8842          # AMQP
MANAGEMENT_PORT = 8841    # 管理界面
STOMP_WS_PORT = 8845      # STOMP WebSocket

# MQTT直连测试
def test_mqtt_direct():
    logger.info("===== 测试MQTT直连协议 (端口: %s) =====", MQTT_PORT)
    
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            logger.info("✅ MQTT直连成功")
            client.subscribe("test/topic")
            # 发送测试消息
            client.publish("test/topic", json.dumps({"message": "测试消息", "time": time.time()}))
        else:
            logger.error("❌ MQTT直连失败，返回码: %s", rc)
    
    def on_message(client, userdata, msg):
        logger.info("收到消息: %s => %s", msg.topic, msg.payload.decode())
    
    client = mqtt.Client()
    client.username_pw_set(USERNAME, PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    
    try:
        client.connect(HOST, MQTT_PORT, 60)
        client.loop_start()
        time.sleep(3)  # 等待消息
    except Exception as e:
        logger.error("MQTT直连异常: %s", str(e))
    finally:
        client.loop_stop()
        client.disconnect()

# WebSocket直接测试
def test_raw_websocket():
    logger.info("===== 测试原始WebSocket连接 (端口: %s) =====", MQTT_WS_PORT)
    
    # 测试不同的WebSocket路径
    paths = ["/ws", "/mqtt"]
    
    for path in paths:
        url = f"ws://{HOST}:{MQTT_WS_PORT}{path}"
        logger.info("尝试连接 WebSocket URL: %s", url)
        
        try:
            ws = websocket.create_connection(url, timeout=5)
            logger.info("✅ WebSocket基础连接成功: %s", path)
            
            # 发送简单的WebSocket消息
            ws.send("PING")
            logger.info("WebSocket消息已发送")
            
            try:
                response = ws.recv()
                logger.info("收到WebSocket响应: %s", response)
            except websocket.WebSocketTimeoutException:
                logger.warning("没有收到WebSocket响应")
            
            ws.close()
        except Exception as e:
            logger.error("❌ WebSocket连接失败 %s: %s", path, str(e))

# MQTT Over WebSocket测试
def test_mqtt_websocket():
    logger.info("===== 测试MQTT over WebSocket (端口: %s) =====", MQTT_WS_PORT)
    
    # 测试不同路径
    paths = ["/ws", "/mqtt"]
    
    for path in paths:
        logger.info("尝试路径: %s", path)
        
        def on_connect(client, userdata, flags, rc):
            if rc == 0:
                logger.info("✅ MQTT WebSocket连接成功: %s", path)
                try:
                    client.subscribe("test/websocket/topic")
                    client.publish("test/websocket/topic", 
                                   json.dumps({"message": "WebSocket测试", "time": time.time()}))
                except Exception as e:
                    logger.error("操作失败: %s", str(e))
            else:
                logger.error("❌ MQTT WebSocket连接失败，返回码: %s", rc)
        
        def on_message(client, userdata, msg):
            logger.info("WebSocket收到消息: %s => %s", msg.topic, msg.payload.decode())
        
        client = mqtt.Client(transport="websockets")
        client.ws_set_options(path=path)
        client.username_pw_set(USERNAME, PASSWORD)
        client.on_connect = on_connect
        client.on_message = on_message
        
        try:
            client.connect(HOST, MQTT_WS_PORT, 60)
            client.loop_start()
            time.sleep(3)
        except Exception as e:
            logger.error("MQTT WebSocket异常: %s", str(e))
        finally:
            client.loop_stop()
            client.disconnect()

# AMQP协议测试
def test_amqp():
    logger.info("===== 测试AMQP协议 (端口: %s) =====", AMQP_PORT)
    
    try:
        # 建立连接
        credentials = pika.PlainCredentials(USERNAME, PASSWORD)
        parameters = pika.ConnectionParameters(
            host=HOST,
            port=AMQP_PORT,
            credentials=credentials
        )
        
        connection = pika.BlockingConnection(parameters)
        channel = connection.channel()
        logger.info("✅ AMQP连接成功")
        
        # 声明一个测试队列
        queue_name = "test_queue"
        channel.queue_declare(queue=queue_name, durable=True)
        
        # 发送消息
        message = json.dumps({"text": "AMQP测试消息", "timestamp": time.time()})
        channel.basic_publish(
            exchange='',
            routing_key=queue_name,
            body=message
        )
        logger.info("消息已发送到队列: %s", queue_name)
        
        # 消费消息
        method_frame, header_frame, body = channel.basic_get(queue=queue_name, auto_ack=True)
        if method_frame:
            logger.info("收到消息: %s", body.decode())
        else:
            logger.warning("没有收到消息")
        
        connection.close()
    except Exception as e:
        logger.error("❌ AMQP测试异常: %s", str(e))

# 检查RabbitMQ插件状态
def check_rabbitmq_plugins():
    logger.info("===== 检查RabbitMQ插件状态 =====")
    
    url = f"http://{HOST}:{MANAGEMENT_PORT}/api/plugins"
    try:
        response = requests.get(url, auth=(USERNAME, PASSWORD))
        if response.status_code == 200:
            plugins = response.json()
            enabled_plugins = [p for p in plugins if p.get("enabled")]
            
            logger.info("已启用的插件:")
            for plugin in enabled_plugins:
                logger.info("- %s", plugin.get("name"))
                
            # 检查关键插件
            important_plugins = ["rabbitmq_mqtt", "rabbitmq_web_mqtt"]
            for plugin_name in important_plugins:
                enabled = any(p.get("name") == plugin_name for p in enabled_plugins)
                status = "✅ 已启用" if enabled else "❌ 未启用"
                logger.info("%s: %s", plugin_name, status)
        else:
            logger.error("无法获取插件信息: HTTP %s", response.status_code)
    except Exception as e:
        logger.error("检查插件异常: %s", str(e))

if __name__ == "__main__":
    logger.info("开始RabbitMQ多协议测试")
    
    # 测试MQTT直连
    test_mqtt_direct()
    
    # 测试原始WebSocket
    test_raw_websocket()
    
    # 测试MQTT WebSocket
    test_mqtt_websocket()
    
    # 测试AMQP
    test_amqp()
    
    # 检查插件
    check_rabbitmq_plugins()
    
    logger.info("测试完成")