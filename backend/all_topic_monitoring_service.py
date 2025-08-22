import paho.mqtt.client as mqtt
import time
import json
import logging
import re
import os
import datetime
import pytz
import socket
import hashlib
from dotenv import load_dotenv
from threading import Thread
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import TopicMessage, Base
from config import env_manager

# 设置时区为中国标准时间
china_tz = pytz.timezone('Asia/Shanghai')

# 配置日志
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S %z')
logger = logging.getLogger('all_topic_monitoring_service')

# 设置日志处理器的formatter以使用中国时区
for handler in logger.handlers:
    if not handler.formatter:
        handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s', 
                                            '%Y-%m-%d %H:%M:%S %z'))
    handler.formatter.converter = lambda *args: datetime.datetime.now(china_tz).timetuple()

# 加载环境变量
load_dotenv()

# 定义各种主题模式的正则表达式
TOPIC_PATTERNS = {
    'task': r'(?i)^/?msg/task/([^/]+)/[^/]+/([^/]+)/([^/]+)$',
    'task_reply': r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)$',
    'status_reply': r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)/status$',
    'run_logs_reply': r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)/run_logs$',
    'heart_beat': r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)/heart_beat$',
    'report': r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)/report$'
}

# 配置MQTT客户端重连和消息订阅的参数
MQTT_RECONNECT_DELAY = 5  # 重连延迟（秒）
MQTT_MAX_RECONNECT_ATTEMPTS = 12  # 最大重连尝试次数
MQTT_QOS_LEVEL = 0  # 消息质量等级 (0=最多一次, 1=至少一次, 2=只有一次)
MQTT_CONNECTION_TIMEOUT = 30  # 连接超时（秒）
# 消息保留天数
MESSAGE_RETENTION_DAYS = 14  # 保留最近14天的消息

def generate_consistent_client_id(prefix):
    """生成一致的客户端ID，基于主机名和进程ID"""
    hostname = socket.gethostname()
    pid = os.getpid()
    hash_input = f"{hostname}_{pid}_{prefix}"
    short_hash = hashlib.md5(hash_input.encode()).hexdigest()[:8]
    return f"{prefix}_{hostname}_{pid}_{short_hash}"

class AllTopicMonitoringService:
    def __init__(self, db_url, mqtt_host, mqtt_port, mqtt_username, mqtt_password):
        self.db_url = db_url
        self.mqtt_host = mqtt_host
        self.mqtt_port = mqtt_port
        self.mqtt_username = mqtt_username
        self.mqtt_password = mqtt_password
        
        # 创建数据库连接
        connect_args = {}
        
        # 根据数据库类型设置不同的连接参数
        if 'sqlite' in db_url:
            connect_args = {"check_same_thread": False, "timeout": 15}
        elif 'mysql' in db_url:
            connect_args = {"charset": "utf8mb4"}
                
        self.engine = create_engine(
            self.db_url,
            connect_args=connect_args
        )
        
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        
        # 确保表已创建
        Base.metadata.create_all(bind=self.engine)
        
        # 初始化MQTT客户端
        self.mqtt_client = None
        self.mqtt_connected = False
        self.running = False
        self.thread = None
        self.cleanup_thread = None  # 清理线程
        self.reconnect_count = 0
        self.subscribed_topics = []  # 跟踪已订阅的主题
        
        # 生成固定的客户端ID
        self.client_id = generate_consistent_client_id("all_topic_monitoring_service")
        logger.info(f"使用固定客户端ID: {self.client_id}")
    
    def start(self):
        """启动服务"""
        if self.running:
            logger.warning("服务已在运行中")
            return
        
        self.running = True
        self.thread = Thread(target=self._run_service)
        self.thread.daemon = True
        self.thread.start()
        
        # 启动定期清理旧消息的线程
        self.cleanup_thread = Thread(target=self._cleanup_service)
        self.cleanup_thread.daemon = True
        self.cleanup_thread.start()
        
        logger.info("全部Topic监控服务已启动")
    
    def stop(self):
        """停止服务"""
        if not self.running:
            logger.warning("服务未运行")
            return
        
        self.running = False
        if self.mqtt_client and self.mqtt_connected:
            try:
                # 先取消所有订阅
                for topic in self.subscribed_topics:
                    logger.info(f"取消订阅主题: {topic}")
                    self.mqtt_client.unsubscribe(topic)
                
                # 发送DISCONNECT消息并等待处理完成
                logger.info("正在断开MQTT连接...")
                self.mqtt_client.disconnect()
                
                # 给一些时间让断开连接完成
                time.sleep(0.5)
                
                # 停止网络循环
                self.mqtt_client.loop_stop()
                logger.info("MQTT网络循环已停止")
            except Exception as e:
                logger.error(f"关闭MQTT连接时发生错误: {str(e)}")
        
        logger.info("全部Topic监控服务已停止")
    
    def _run_service(self):
        """运行服务的主循环"""
        self._connect_mqtt()
        
        # 保持服务运行
        while self.running:
            if not self.mqtt_connected:
                logger.warning("MQTT连接断开，尝试重新连接...")
                # 指数退避重连
                if self.reconnect_count < MQTT_MAX_RECONNECT_ATTEMPTS:
                    delay = min(MQTT_RECONNECT_DELAY * (2 ** self.reconnect_count), 300)  # 最大延迟5分钟
                    logger.info(f"等待 {delay} 秒后尝试重新连接 (尝试次数: {self.reconnect_count + 1})")
                    time.sleep(delay)
                    self.reconnect_count += 1
                    self._connect_mqtt()
                else:
                    logger.error(f"达到最大重连尝试次数 {MQTT_MAX_RECONNECT_ATTEMPTS}")
                    time.sleep(60)  # 等待1分钟后重置重连计数
                    self.reconnect_count = 0
            else:
                # 连接正常，重置重连计数
                self.reconnect_count = 0
            time.sleep(1)
    
    def _cleanup_service(self):
        """定期清理旧消息的服务"""
        while self.running:
            try:
                self._cleanup_old_messages(MESSAGE_RETENTION_DAYS)
                # 每天执行一次清理
                time.sleep(86400)  # 24小时
            except Exception as e:
                logger.error(f"清理旧消息时出错: {str(e)}")
                time.sleep(3600)  # 出错后1小时后重试
    
    def _cleanup_old_messages(self, days_to_keep=14):
        """清理旧的消息记录"""
        try:
            db = self.SessionLocal()
            # 计算截止日期
            cutoff_date = datetime.datetime.now(china_tz) - datetime.timedelta(days=days_to_keep)
            cutoff_date = cutoff_date.replace(tzinfo=None)
            
            # 删除旧记录
            result = db.query(TopicMessage).filter(TopicMessage.created_at < cutoff_date).delete()
            db.commit()
            
            logger.info(f"已清理 {result} 条过期消息记录")
            db.close()
        except Exception as e:
            logger.error(f"清理旧消息记录失败: {str(e)}")
            if 'db' in locals():
                db.rollback()
                db.close()
    
    def _connect_mqtt(self):
        """连接到MQTT服务器并订阅主题"""
        try:
            # 如果已有客户端，尝试停止并清理
            if self.mqtt_client:
                try:
                    # 清理之前的订阅
                    for topic in self.subscribed_topics:
                        try:
                            self.mqtt_client.unsubscribe(topic)
                        except:
                            pass
                    self.subscribed_topics = []
                    
                    self.mqtt_client.loop_stop()
                    self.mqtt_client.disconnect()
                except:
                    pass
            
            # 创建MQTT客户端，使用固定客户端ID
            self.mqtt_client = mqtt.Client(client_id=self.client_id, clean_session=True)
            self.mqtt_client.username_pw_set(self.mqtt_username, self.mqtt_password)
            
            # 设置回调
            self.mqtt_client.on_connect = self._on_connect
            self.mqtt_client.on_message = self._on_message
            self.mqtt_client.on_disconnect = self._on_disconnect
            
            # 启用自动重连
            self.mqtt_client.reconnect_delay_set(min_delay=1, max_delay=120)
            
            # 连接到服务器
            self.mqtt_client.connect(self.mqtt_host, self.mqtt_port, MQTT_CONNECTION_TIMEOUT)
            
            # 开始循环
            self.mqtt_client.loop_start()
            
            # 等待连接成功
            timeout = MQTT_CONNECTION_TIMEOUT
            while not self.mqtt_connected and timeout > 0 and self.running:
                time.sleep(1)
                timeout -= 1
            
            if not self.mqtt_connected:
                logger.error("MQTT连接超时")
                return False
                
            return True
        except Exception as e:
            logger.error(f"MQTT连接错误: {str(e)}")
            return False
    
    def _on_connect(self, client, userdata, flags, rc):
        """MQTT连接成功回调"""
        if rc == 0:
            self.mqtt_connected = True
            logger.info("已连接到MQTT服务器")
            
            # 订阅多个主题，使用QoS=0以减少消息确认开销
            topic_filters = [
                "/msg/task/#",             # 任务主题
                "/msg/reply/terminal/#",   # 回复主题和其子主题
                "msg/task/#",              # 不带前导斜杠的任务主题
                "msg/reply/terminal/#",    # 不带前导斜杠的回复主题
                "/reply/terminal/#",       # 无msg前缀的回复主题
                "reply/terminal/#"         # 无msg前缀且无前导斜杠的回复主题
            ]
            self.subscribed_topics = []  # 重置订阅列表
            for topic_filter in topic_filters:
                client.subscribe(topic_filter, qos=MQTT_QOS_LEVEL)
                self.subscribed_topics.append(topic_filter)
                logger.info(f"已订阅主题: {topic_filter} (QoS={MQTT_QOS_LEVEL})")
        else:
            self.mqtt_connected = False
            rc_codes = {
                1: "连接被拒绝 - 协议版本不正确",
                2: "连接被拒绝 - 无效的客户端标识符",
                3: "连接被拒绝 - 服务器不可用",
                4: "连接被拒绝 - 用户名或密码错误",
                5: "连接被拒绝 - 未授权"
            }
            error_msg = rc_codes.get(rc, f"未知错误码: {rc}")
            logger.error(f"MQTT连接失败: {error_msg}")
    
    def _on_disconnect(self, client, userdata, rc):
        """MQTT断开连接回调"""
        self.mqtt_connected = False
        if rc != 0:
            logger.warning(f"MQTT意外断开连接，返回码: {rc}")
        else:
            logger.info("MQTT已断开连接")
    
    def _on_message(self, client, userdata, msg):
        """处理接收到的MQTT消息"""
        try:
            topic = msg.topic
            payload = msg.payload.decode('utf-8')
            
            # 记录收到的所有消息，方便调试
            logger.debug(f"收到消息 - Topic: {topic}")
            
            # 确定主题类型
            topic_type = self._determine_topic_type(topic)
            if topic_type:
                # 提取主题路径中的信息
                topic_info = self._extract_topic_info(topic, topic_type)
                
                # 解析消息内容
                try:
                    data = json.loads(payload) if payload.strip() else {}
                    
                    # 获取task_id (如果存在)
                    task_id = None
                    if topic_type == 'task':
                        task_id = topic_info.get('tenant_id')  # 在task主题中，第一个分段通常是task_id
                    elif 'taskId' in data:
                        task_id = data.get('taskId')
                    
                    logger.info(f"收到消息 - Topic类型: {topic_type}, Topic: {topic}")
                    
                    # 存储到数据库
                    self._store_topic_message(
                        topic,
                        topic_type,
                        topic_info.get('tenant_id'),
                        topic_info.get('user_id'),
                        topic_info.get('agent_id'),
                        topic_info.get('terminal_id'),
                        task_id,
                        data,
                        payload
                    )
                except json.JSONDecodeError:
                    logger.warning(f"消息格式错误，不是有效的JSON: {payload}")
                    # 即使不是JSON，也保存原始消息
                    self._store_topic_message(
                        topic,
                        topic_type,
                        topic_info.get('tenant_id'),
                        topic_info.get('user_id'),
                        topic_info.get('agent_id'),
                        topic_info.get('terminal_id'),
                        None,
                        None,
                        payload
                    )
                except Exception as e:
                    logger.error(f"处理消息时出错: {str(e)}")
            else:
                # 尝试以宽松模式匹配，处理格式可能有变化的主题
                alt_topic_type = self._determine_alt_topic_type(topic)
                if alt_topic_type:
                    topic_info = self._extract_alt_topic_info(topic, alt_topic_type)
                    logger.info(f"收到消息 - 备用匹配 - Topic: {topic}")
                    
                    try:
                        data = json.loads(payload) if payload.strip() else {}
                        task_id = data.get('taskId') if 'taskId' in data else None
                        
                        self._store_topic_message(
                            topic,
                            alt_topic_type,
                            topic_info.get('tenant_id'),
                            topic_info.get('user_id'),
                            topic_info.get('agent_id'),
                            topic_info.get('terminal_id'),
                            task_id,
                            data,
                            payload
                        )
                    except json.JSONDecodeError:
                        self._store_topic_message(
                            topic,
                            alt_topic_type,
                            topic_info.get('tenant_id'),
                            topic_info.get('user_id'),
                            topic_info.get('agent_id'),
                            topic_info.get('terminal_id'),
                            None,
                            None,
                            payload
                        )
                    except Exception as e:
                        logger.error(f"处理备用匹配消息时出错: {str(e)}")
                else:
                    # 记录不匹配的主题，方便调试
                    logger.warning(f"未识别的主题格式: {topic} - 仍然保存")
                    # 保存未识别的主题消息
                    self._store_topic_message(
                        topic,
                        "unknown",
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        payload
                    )
            
            # 向broker发送消息处理完成的确认
            # QoS为1或2的消息已由MQTT客户端自动确认，为QoS=0的情况添加额外确认
            if msg.qos > 0:
                # QoS > 0的消息会自动确认，此处不需要额外操作
                pass
            else:
                # 可以通过发布一个空消息到确认主题来让broker知道消息已处理
                try:
                    self.mqtt_client.publish(f"$SYS/broker/ack/{msg.topic}", "", qos=0)
                except Exception as e:
                    logger.warning(f"发送消息确认时出错: {str(e)}")
                
        except Exception as e:
            logger.error(f"消息处理异常: {str(e)}")
    
    def _determine_topic_type(self, topic):
        """确定主题类型"""
        for topic_type, pattern in TOPIC_PATTERNS.items():
            if re.match(pattern, topic):
                return topic_type
        return None
    
    def _determine_alt_topic_type(self, topic):
        """使用宽松的模式确定主题类型"""
        # 检测是否符合回复主题格式，但可能格式略有不同
        if re.search(r'(?i)reply/terminal/[^/]+/[^/]+/[^/]+/[^/]+', topic):
            return 'task_reply'
        return None
    
    def _extract_topic_info(self, topic, topic_type):
        """从主题路径中提取信息"""
        info = {
            'tenant_id': None,
            'user_id': None,
            'agent_id': None,
            'terminal_id': None
        }
        
        match = re.match(TOPIC_PATTERNS[topic_type], topic)
        if match:
            if topic_type == 'task':
                # /msg/task/tenant_id/+/agent_id/terminal_id
                info['tenant_id'] = match.group(1)
                info['agent_id'] = match.group(2)
                info['terminal_id'] = match.group(3)
            else:
                # /msg/reply/terminal/tenant_id/user_id/agent_id/terminal_id/...
                info['tenant_id'] = match.group(1)
                info['user_id'] = match.group(2)
                info['agent_id'] = match.group(3)
                info['terminal_id'] = match.group(4)
        
        return info
    
    def _extract_alt_topic_info(self, topic, topic_type):
        """从替代主题格式中提取信息"""
        info = {
            'tenant_id': None,
            'user_id': None,
            'agent_id': None,
            'terminal_id': None
        }
        
        # 尝试匹配回复主题格式，忽略前缀差异
        if topic_type == 'task_reply':
            match = re.search(r'(?i)reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)', topic)
            if match:
                info['tenant_id'] = match.group(1)
                info['user_id'] = match.group(2)
                info['agent_id'] = match.group(3)
                info['terminal_id'] = match.group(4)
        
        return info
    
    def _store_topic_message(self, topic_path, topic_type, tenant_id, user_id, agent_id, terminal_id, task_id, payload, raw_message):
        """将主题消息存储到数据库"""
        try:
            db = self.SessionLocal()
            
            # 创建新记录
            new_message = TopicMessage(
                topic_path=topic_path,
                topic_type=topic_type,
                tenant_id=tenant_id,
                user_id=user_id,
                agent_id=agent_id,
                terminal_id=terminal_id,
                task_id=task_id,
                payload=payload,
                raw_message=raw_message
            )
            db.add(new_message)
            db.commit()
            logger.debug(f"已保存主题消息记录 ID: {new_message.id}")
            
            db.close()
            return True
        except Exception as e:
            logger.error(f"保存数据库时出错: {str(e)}")
            if db:
                db.rollback()
                db.close()
            return False

# 服务单例
_service_instance = None

def get_all_topic_monitoring_service():
    """获取服务单例"""
    global _service_instance
    if _service_instance is None:
        # 获取环境配置
        environment = env_manager.get_default_environment()
        
        # 从配置中读取连接信息
        from config import DATABASE_URL
        
        _service_instance = AllTopicMonitoringService(
            db_url=DATABASE_URL,
            mqtt_host=environment.host,
            mqtt_port=environment.mqtt_port,
            mqtt_username=environment.username,
            mqtt_password=environment.password
        )
    
    return _service_instance

# 启动服务的函数
def start_all_topic_monitoring_service():
    """启动全部主题监控服务"""
    service = get_all_topic_monitoring_service()
    service.start()
    return service 