import os
from typing import Dict, List, Optional
from pydantic import BaseModel
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# JWT配置
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_TIME_MINUTES = 30

# 数据库配置
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://chenyang:mRA9ycdvj8NW71qG5Dnajq@rm-bp13t8tx0697ewx4wpo.mysql.rds.aliyuncs.com:3306/agentnet_topic")

# 环境选择 - 默认为生产环境，可通过环境变量修改
ENVIRONMENT = os.getenv("ENVIRONMENT", "production")

# 环境配置模型
class RabbitMQEnvironment(BaseModel):
    name: str
    host: str
    management_port: int
    amqp_port: int
    mqtt_port: int
    mqtt_ws_port: int
    stomp_ws_port: int
    username: str
    password: str

# 从环境变量读取配置
RABBITMQ_HOST = os.getenv("RABBITMQ_HOST", "8.130.13.226")
RABBITMQ_USERNAME = os.getenv("RABBITMQ_USERNAME", "admin")
RABBITMQ_PASSWORD = os.getenv("RABBITMQ_PASSWORD", "admin20250110")
RABBITMQ_TEST_MGMT_PORT = int(os.getenv("RABBITMQ_TEST_MGMT_PORT", "8841"))
RABBITMQ_PROD_MGMT_PORT = int(os.getenv("RABBITMQ_PROD_MGMT_PORT", "8941"))

# 生产环境专用配置（如果未设置则使用默认值）
PROD_RABBITMQ_HOST = os.getenv("PROD_RABBITMQ_HOST", RABBITMQ_HOST)
PROD_RABBITMQ_USERNAME = os.getenv("PROD_RABBITMQ_USERNAME", RABBITMQ_USERNAME)
PROD_RABBITMQ_PASSWORD = os.getenv("PROD_RABBITMQ_PASSWORD", RABBITMQ_PASSWORD)
PROD_RABBITMQ_AMQP_PORT = int(os.getenv("PROD_RABBITMQ_AMQP_PORT", "8942"))
PROD_RABBITMQ_MQTT_PORT = int(os.getenv("PROD_RABBITMQ_MQTT_PORT", "8943"))
PROD_RABBITMQ_MQTT_WS_PORT = int(os.getenv("PROD_RABBITMQ_MQTT_WS_PORT", "8945"))
PROD_RABBITMQ_STOMP_WS_PORT = int(os.getenv("PROD_RABBITMQ_STOMP_WS_PORT", "8945"))

# 默认环境配置
DEFAULT_ENVIRONMENTS = [
    RabbitMQEnvironment(
        name="test",
        host=RABBITMQ_HOST,
        management_port=RABBITMQ_TEST_MGMT_PORT,
        amqp_port=8842,
        mqtt_port=8843,
        mqtt_ws_port=8845,
        stomp_ws_port=8845,
        username=RABBITMQ_USERNAME,
        password=RABBITMQ_PASSWORD
    ),
    RabbitMQEnvironment(
        name="production",
        host=PROD_RABBITMQ_HOST,
        management_port=RABBITMQ_PROD_MGMT_PORT,
        amqp_port=PROD_RABBITMQ_AMQP_PORT,
        mqtt_port=PROD_RABBITMQ_MQTT_PORT,
        mqtt_ws_port=PROD_RABBITMQ_MQTT_WS_PORT,
        stomp_ws_port=PROD_RABBITMQ_STOMP_WS_PORT,
        username=PROD_RABBITMQ_USERNAME,
        password=PROD_RABBITMQ_PASSWORD
    )
]

# 环境管理类
class EnvironmentManager:
    def __init__(self):
        self.environments: List[RabbitMQEnvironment] = DEFAULT_ENVIRONMENTS
        self.default_environment_name = ENVIRONMENT
    
    def get_environment(self, name: str = None) -> Optional[RabbitMQEnvironment]:
        # 如果没有指定名称，使用默认环境
        if name is None:
            name = self.default_environment_name
            
        for env in self.environments:
            if env.name == name:
                return env
        
        # 如果找不到指定的环境，回退到第一个环境
        if self.environments:
            return self.environments[0]
        return None
    
    def get_default_environment(self) -> Optional[RabbitMQEnvironment]:
        """获取默认环境配置"""
        return self.get_environment(self.default_environment_name)
    
    def get_all_environments(self) -> List[RabbitMQEnvironment]:
        return self.environments
    
    def add_environment(self, environment: RabbitMQEnvironment) -> None:
        # 检查是否已存在
        for i, env in enumerate(self.environments):
            if env.name == environment.name:
                # 更新已存在的环境
                self.environments[i] = environment
                return
        # 添加新环境
        self.environments.append(environment)
    
    def delete_environment(self, name: str) -> bool:
        for i, env in enumerate(self.environments):
            if env.name == name:
                self.environments.pop(i)
                return True
        return False

# 创建环境管理器实例
env_manager = EnvironmentManager()

# 其他全局配置
CORS_ORIGINS = [
    "http://localhost:3000",  
    "http://127.0.0.1:3000",
    "http://localhost:80",
    "http://127.0.0.1:80",
    "http://mqtt-manager-frontend.paitongai.com",
    "*"  # 允许所有来源，生产环境中应删除此项并仅允许特定域名
]

API_PREFIX = "/api" 

# 路径参数
NODE_PATH_PARAM = "node_name"
TOPIC_ID_PARAM = "topic_id"
TOPIC_PATH_PARAM = "topic_path"

# 打印当前环境配置（用于调试）
current_env = env_manager.get_default_environment()
if current_env:
    print(f"当前使用的环境: {current_env.name}")
    print(f"MQTT主机: {current_env.host}")
    print(f"MQTT端口: {current_env.mqtt_port}")
    print(f"MQTT WebSocket端口: {current_env.mqtt_ws_port}") 