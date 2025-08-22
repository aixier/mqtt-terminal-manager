import paho.mqtt.client as mqtt
import websocket
import time
import json
import logging
import sys

# 设置日志
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('websocket_validator')

# 配置信息
HOST = "8.130.13.226"
USERNAME = "admin"
PASSWORD = "admin20250110"
MQTT_PORT = 8843
MQTT_WS_PORT = 8845  # 已更新的MQTT WebSocket端口

def validate_websocket_connection(host, port, path="/ws"):
    """测试WebSocket连接"""
    url = f"ws://{host}:{port}{path}"
    logger.info(f"测试WebSocket连接: {url}")
    
    try:
        # 启用WebSocket调试
        websocket.enableTrace(True)
        ws = websocket.create_connection(url, timeout=5)
        logger.info(f"✅ WebSocket基础连接成功: {url}")
        
        # 尝试发送消息
        ws.send("PING")
        logger.info("WebSocket消息已发送")
        
        try:
            response = ws.recv(timeout=5)
            logger.info(f"收到WebSocket响应: {response}")
        except websocket.WebSocketTimeoutException:
            logger.warning("没有收到WebSocket响应 (这是预期的行为，因为我们没有实现PING的响应)")
        
        ws.close()
        return True
    except Exception as e:
        logger.error(f"❌ WebSocket连接失败: {str(e)}")
        return False

def test_mqtt_over_websocket(host, port, path="/ws"):
    """测试MQTT over WebSocket"""
    logger.info(f"测试MQTT over WebSocket: {host}:{port}{path}")
    
    # MQTT客户端ID
    client_id = f"validator_{int(time.time())}"
    
    # 连接回调
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"✅ MQTT WebSocket连接成功")
            client.subscribe("test/validator/#")
            message = {
                "message": "验证测试消息",
                "timestamp": time.time(),
                "client_id": client_id
            }
            client.publish("test/validator/message", json.dumps(message))
        else:
            logger.error(f"❌ MQTT WebSocket连接失败，返回码: {rc}")
    
    # 消息回调
    def on_message(client, userdata, msg):
        logger.info(f"收到消息: {msg.topic} => {msg.payload.decode()}")
    
    try:
        # 创建MQTT客户端，使用WebSocket传输
        client = mqtt.Client(client_id=client_id, transport="websockets")
        client.ws_set_options(path=path)
        client.username_pw_set(USERNAME, PASSWORD)
        client.on_connect = on_connect
        client.on_message = on_message
        
        # 连接
        client.connect(host, port, 60)
        client.loop_start()
        
        # 等待消息
        time.sleep(5)
        
        client.loop_stop()
        client.disconnect()
        return True
    except Exception as e:
        logger.error(f"MQTT WebSocket测试失败: {str(e)}")
        return False

def test_mqtt_direct(host, port):
    """测试MQTT直连，用作对照"""
    logger.info(f"测试MQTT直连: {host}:{port}")
    
    # 客户端ID
    client_id = f"direct_{int(time.time())}"
    
    # 连接回调
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"✅ MQTT直连成功")
            client.subscribe("test/direct/#")
            message = {
                "message": "直连测试消息",
                "timestamp": time.time(),
                "client_id": client_id
            }
            client.publish("test/direct/message", json.dumps(message))
        else:
            logger.error(f"❌ MQTT直连失败，返回码: {rc}")
    
    # 消息回调
    def on_message(client, userdata, msg):
        logger.info(f"收到消息: {msg.topic} => {msg.payload.decode()}")
    
    try:
        # 创建MQTT客户端
        client = mqtt.Client(client_id=client_id)
        client.username_pw_set(USERNAME, PASSWORD)
        client.on_connect = on_connect
        client.on_message = on_message
        
        # 连接
        client.connect(host, port, 60)
        client.loop_start()
        
        # 等待消息
        time.sleep(5)
        
        client.loop_stop()
        client.disconnect()
        return True
    except Exception as e:
        logger.error(f"MQTT直连测试失败: {str(e)}")
        return False

def run_all_tests():
    """运行所有测试"""
    logger.info("=== 开始端口验证测试 ===")
    
    # 测试MQTT直连 (应该成功)
    direct_result = test_mqtt_direct(HOST, MQTT_PORT)
    logger.info(f"MQTT直连测试结果: {'成功' if direct_result else '失败'}")
    
    # 测试WebSocket基础连接
    ws_result = validate_websocket_connection(HOST, MQTT_WS_PORT)
    logger.info(f"WebSocket基础连接测试结果: {'成功' if ws_result else '失败'}")
    
    # 测试MQTT over WebSocket
    mqtt_ws_result = test_mqtt_over_websocket(HOST, MQTT_WS_PORT)
    logger.info(f"MQTT over WebSocket测试结果: {'成功' if mqtt_ws_result else '失败'}")
    
    # 总结
    logger.info("=== 测试结果摘要 ===")
    logger.info(f"1. MQTT直连 (端口{MQTT_PORT}): {'✅ 成功' if direct_result else '❌ 失败'}")
    logger.info(f"2. WebSocket连接 (端口{MQTT_WS_PORT}): {'✅ 成功' if ws_result else '❌ 失败'}")
    logger.info(f"3. MQTT over WebSocket (端口{MQTT_WS_PORT}): {'✅ 成功' if mqtt_ws_result else '❌ 失败'}")
    
    # 最终结论
    if direct_result and ws_result and mqtt_ws_result:
        logger.info("✅ 所有测试通过！配置正确。")
        return True
    else:
        logger.warning("⚠️ 部分测试失败，请查看详细日志。")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1) 