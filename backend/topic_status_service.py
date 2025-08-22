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
from sqlalchemy import create_engine, or_, and_
from sqlalchemy.orm import sessionmaker

from database import TopicStatus, Base
from config import env_manager

# 设置时区为中国标准时间
china_tz = pytz.timezone('Asia/Shanghai')

# 配置日志
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S %z')
logger = logging.getLogger('topic_status_service')

# 设置日志处理器的formatter以使用中国时区
for handler in logger.handlers:
    if not handler.formatter:
        handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s', 
                                            '%Y-%m-%d %H:%M:%S %z'))
    handler.formatter.converter = lambda *args: datetime.datetime.now(china_tz).timetuple()

# 加载环境变量
load_dotenv()

# 定义task_reply_topics模式的正则表达式 - 添加结束符$确保严格匹配四段路径
TOPIC_PATTERN = r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)$'

# 配置参数
MQTT_QOS_LEVEL = 0  # 消息质量等级设置为0，降低服务器负载
MQTT_CONNECTION_TIMEOUT = 30  # 连接超时（秒）
# 状态记录保留天数
STATUS_RETENTION_DAYS = 30  # 保留最近30天的状态记录

def generate_consistent_client_id(prefix):
    """生成一致的客户端ID，基于主机名和进程ID"""
    hostname = socket.gethostname()
    pid = os.getpid()
    hash_input = f"{hostname}_{pid}_{prefix}"
    short_hash = hashlib.md5(hash_input.encode()).hexdigest()[:8]
    return f"{prefix}_{hostname}_{pid}_{short_hash}"

class TopicStatusService:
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
        self.cleanup_thread = None
        self.subscribed_topics = []  # 跟踪已订阅的主题
        
        # 生成固定的客户端ID
        self.client_id = generate_consistent_client_id("topic_status_service")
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
        
        # 启动定期清理旧状态记录的线程
        self.cleanup_thread = Thread(target=self._cleanup_service)
        self.cleanup_thread.daemon = True
        self.cleanup_thread.start()
        
        logger.info("Topic状态监控服务已启动")
    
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
        
        logger.info("Topic状态监控服务已停止")
    
    def _run_service(self):
        """运行服务的主循环"""
        self._connect_mqtt()
        
        # 保持服务运行
        while self.running:
            if not self.mqtt_connected:
                logger.warning("MQTT连接断开，尝试重新连接...")
                self._connect_mqtt()
            time.sleep(1)
    
    def _cleanup_service(self):
        """定期清理旧状态记录的服务"""
        while self.running:
            try:
                self._cleanup_old_status(STATUS_RETENTION_DAYS)
                # 每天执行一次清理
                time.sleep(86400)  # 24小时
            except Exception as e:
                logger.error(f"清理旧状态记录时出错: {str(e)}")
                time.sleep(3600)  # 出错后1小时后重试
    
    def _cleanup_old_status(self, days_to_keep=30):
        """清理旧的状态记录"""
        try:
            db = self.SessionLocal()
            # 计算截止日期
            cutoff_date = datetime.datetime.now(china_tz) - datetime.timedelta(days=days_to_keep)
            cutoff_date = cutoff_date.replace(tzinfo=None)
            
            # 删除旧记录
            result = db.query(TopicStatus).filter(TopicStatus.updated_at < cutoff_date).delete()
            db.commit()
            
            logger.info(f"已清理 {result} 条过期状态记录")
            db.close()
        except Exception as e:
            logger.error(f"清理旧状态记录失败: {str(e)}")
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
            
            # 订阅所有task_reply_topics，使用QoS=0减少消息确认开销
            topic_filter = "/msg/reply/terminal/#"
            client.subscribe(topic_filter, qos=MQTT_QOS_LEVEL)
            self.subscribed_topics = [topic_filter]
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
            
            # 检查是否为符合格式的task_reply_topic (严格匹配四段路径)
            match = re.match(TOPIC_PATTERN, topic)
            if match:
                tenant_id, user_id, agent_id, terminal_id = match.groups()
                
                # 解析消息内容
                try:
                    data = json.loads(payload)
                    task_id = data.get('taskId', '')
                    execute_id = data.get('executeId', '')
                    status = data.get('status', '')
                    meta = data.get('meta', {})
                    message = data.get('message', '')
                    
                    logger.info(f"收到状态更新 - Topic: {topic}, 状态: {status}")
                    
                    # 更新数据库
                    self._update_topic_status(
                        topic, 
                        tenant_id, 
                        user_id, 
                        agent_id, 
                        terminal_id, 
                        task_id, 
                        execute_id, 
                        status, 
                        meta, 
                        message
                    )
                except json.JSONDecodeError:
                    logger.error(f"消息格式错误，不是有效的JSON: {payload}")
                except Exception as e:
                    logger.error(f"处理消息时出错: {str(e)}")
            else:
                # 记录不匹配的主题，方便调试
                logger.warning(f"收到不符合标准格式的主题: {topic} - 忽略")
            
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
    
    def _update_topic_status(self, topic_path, tenant_id, user_id, agent_id, terminal_id, 
                             task_id, execute_id, status, meta, message):
        """更新topic状态到数据库"""
        try:
            db = self.SessionLocal()
            
            # 查找是否已有记录
            topic_status = db.query(TopicStatus).filter(
                and_(
                    TopicStatus.topic_path == topic_path,
                    TopicStatus.task_id == task_id
                )
            ).first()
            
            if topic_status:
                # 更新现有记录
                topic_status.status = status
                topic_status.meta = meta
                topic_status.message = message
                topic_status.execute_id = execute_id
                db.commit()
                logger.info(f"更新状态记录 ID: {topic_status.id}")
            else:
                # 创建新记录
                new_status = TopicStatus(
                    topic_path=topic_path,
                    tenant_id=tenant_id,
                    user_id=user_id,
                    agent_id=agent_id,
                    terminal_id=terminal_id,
                    task_id=task_id,
                    execute_id=execute_id,
                    status=status,
                    meta=meta,
                    message=message
                )
                db.add(new_status)
                db.commit()
                logger.info(f"创建新状态记录 ID: {new_status.id}")
            
            db.close()
            return True
        except Exception as e:
            logger.error(f"更新数据库时出错: {str(e)}")
            if db:
                db.rollback()
                db.close()
            return False

# 服务单例
_service_instance = None

def get_topic_status_service():
    """获取服务单例"""
    global _service_instance
    if _service_instance is None:
        # 获取环境配置
        environment = env_manager.get_default_environment()
        
        # 从配置中读取连接信息
        from config import DATABASE_URL
        
        _service_instance = TopicStatusService(
            db_url=DATABASE_URL,
            mqtt_host=environment.host,
            mqtt_port=environment.mqtt_port,
            mqtt_username=environment.username,
            mqtt_password=environment.password
        )
    
    return _service_instance

# 启动服务的函数
def start_topic_status_service():
    """启动主题状态监控服务"""
    service = get_topic_status_service()
    service.start()
    return service 