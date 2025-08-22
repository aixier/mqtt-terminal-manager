import os
import datetime
import pytz
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, JSON, Boolean, ForeignKey, func, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import Engine
from typing import Dict, Any, Optional
from config import DATABASE_URL

# MySQL数据库连接
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=300,
    pool_size=20,
    max_overflow=10,
    echo=False,
    connect_args={"connect_timeout": 30}  # 连接超时设置为30秒
)

# 创建数据库基类
Base = declarative_base()

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 获取中国时间
def get_china_time():
    china_tz = pytz.timezone('Asia/Shanghai')
    return datetime.datetime.now(china_tz).replace(tzinfo=None)

# 获取数据库会话
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 主题模型
class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True)
    topic_path = Column(String(255), unique=True, index=True)
    description = Column(Text, nullable=True)
    qos = Column(Integer, default=0)
    retain = Column(Boolean, default=False)
    created_at = Column(DateTime, default=get_china_time)
    updated_at = Column(DateTime, default=get_china_time, onupdate=get_china_time)

# 主题状态模型
class TopicStatus(Base):
    __tablename__ = "topic_status"

    id = Column(Integer, primary_key=True, index=True)
    topic_path = Column(String(255), index=True)
    tenant_id = Column(String(100), index=True)
    user_id = Column(String(100), index=True)
    agent_id = Column(String(100), index=True)
    terminal_id = Column(String(100), index=True)
    task_id = Column(String(100), index=True)
    execute_id = Column(String(100), index=True)
    status = Column(String(50))
    meta = Column(JSON)
    message = Column(Text)
    created_at = Column(DateTime, default=get_china_time)
    updated_at = Column(DateTime, default=get_china_time, onupdate=get_china_time)

# 所有主题消息模型
class TopicMessage(Base):
    __tablename__ = "topic_messages"

    id = Column(Integer, primary_key=True, index=True)
    topic_path = Column(String(255), index=True)
    topic_type = Column(String(50), index=True)  # task, task_reply, status_reply, run_logs_reply, heart_beat, report
    tenant_id = Column(String(100), index=True, nullable=True)
    user_id = Column(String(100), index=True, nullable=True)
    agent_id = Column(String(100), index=True, nullable=True)
    terminal_id = Column(String(100), index=True, nullable=True)
    task_id = Column(String(100), index=True, nullable=True)
    payload = Column(JSON, nullable=True)
    raw_message = Column(Text)
    created_at = Column(DateTime, default=get_china_time)

# 创建数据库表
def create_tables():
    Base.metadata.create_all(bind=engine)

# 添加时区设置事件监听器 
@event.listens_for(Engine, "connect")
def set_timezone(dbapi_connection, connection_record):
    if hasattr(dbapi_connection, "execute"):
        try:
            dbapi_connection.execute("SET time_zone = '+08:00'")
        except:
            # 如果不支持此命令，忽略错误
            pass 