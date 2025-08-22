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
from sqlalchemy import and_, or_, not_, text, func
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
    TopicStatusResponse, TopicStatusListResponse
)
from api import RabbitMQClient, topic_message_router, topic_status_router
from database import get_db, Topic, TopicStatus, TopicMessage, create_tables
from topic_status_service import start_topic_status_service
from all_topic_monitoring_service import start_all_topic_monitoring_service
from routes.statistics import router as statistics_router

# 定义严格匹配四段路径的正则表达式
STRICT_TOPIC_PATTERN = r'(?i)^/?msg/reply/terminal/([^/]+)/([^/]+)/([^/]+)/([^/]+)$'

# 创建FastAPI应用
app = FastAPI(title="RabbitMQ管理系统API", version="1.0.0")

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

# 获取中国标准时间
def get_china_time():
    """返回中国标准时间 (UTC+8)"""
    china_tz = pytz.timezone('Asia/Shanghai')
    return datetime.now(china_tz)

def create_token(data: dict):
    to_encode = data.copy()
    # 使用中国标准时间设置过期时间
    expire = get_china_time() + timedelta(minutes=JWT_EXPIRATION_TIME_MINUTES)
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

# 在应用启动时启动topic状态监控服务
@app.on_event("startup")
async def startup_event():
    # 创建数据库表
    create_tables()
    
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000) 