from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import json

# 活跃度统计请求模型
class ActivityStatisticsRequest(BaseModel):
    dimension: str = Field(..., description="统计维度，可选值：tenant_id、user_id、agent_id、terminal_id")
    granularity: str = Field(..., description="时间粒度，可选值：month、week、day、hour")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    dimension_value: Optional[str] = Field(None, description="特定维度值，用于筛选特定维度的数据")
    limit: Optional[int] = Field(10, description="返回结果数量限制")

# 聚合统计请求模型
class AggregationStatisticsRequest(BaseModel):
    dimensions: str = Field(..., description="多个统计维度，逗号分隔")
    granularity: str = Field(..., description="时间粒度，可选值：month、week、day、hour")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    filters: Optional[str] = Field(None, description="维度筛选条件，JSON字符串")
    limit: Optional[int] = Field(10, description="返回结果数量限制")
    
    def get_filters_dict(self) -> Dict[str, Any]:
        """将filters字符串转换为字典"""
        if not self.filters:
            return {}
        try:
            return json.loads(self.filters)
        except:
            return {}

# 主题类型统计请求模型
class TopicTypeStatisticsRequest(BaseModel):
    granularity: str = Field(..., description="时间粒度，可选值：month、week、day、hour")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    tenant_id: Optional[str] = Field(None, description="租户ID筛选")
    user_id: Optional[str] = Field(None, description="用户ID筛选")
    agent_id: Optional[str] = Field(None, description="AgentID筛选")
    terminal_id: Optional[str] = Field(None, description="终端ID筛选")
    topic_types: Optional[str] = Field(None, description="主题类型，多个类型用逗号分隔")
    
    def get_topic_types_list(self) -> List[str]:
        """将topic_types字符串转换为列表"""
        if not self.topic_types:
            return []
        return [t.strip() for t in self.topic_types.split(',') if t.strip()]

# 主题路径模式统计请求模型
class TopicPatternStatisticsRequest(BaseModel):
    granularity: str = Field(..., description="时间粒度，可选值：month、week、day、hour")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    topic_pattern: Optional[str] = Field(None, description="主题路径模式，支持%通配符")
    tenant_id: Optional[str] = Field(None, description="租户ID筛选")
    user_id: Optional[str] = Field(None, description="用户ID筛选")
    agent_id: Optional[str] = Field(None, description="AgentID筛选")
    terminal_id: Optional[str] = Field(None, description="终端ID筛选")

# 多维度组合筛选统计请求模型
class MultiDimensionStatisticsRequest(BaseModel):
    dimensions: List[str] = Field(..., description="统计维度列表")
    granularity: str = Field(..., description="时间粒度，可选值：month、week、day、hour")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    filters: Dict[str, Any] = Field(default_factory=dict, description="维度筛选条件")
    limit: Optional[int] = Field(20, description="返回结果数量限制")
    group_by: Optional[List[str]] = Field(None, description="分组字段")

# 层级关系统计请求模型
class HierarchyStatisticsRequest(BaseModel):
    level: str = Field(..., description="起始层级，可选值：tenant_id、user_id、agent_id、terminal_id")
    value: Optional[str] = Field(None, description="层级值")
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    topic_type: Optional[str] = Field(None, description="按主题类型筛选")
    depth: Optional[int] = Field(1, description="层级深度")

# 维度列表请求模型
class DimensionListRequest(BaseModel):
    dimension: str = Field(..., description="需要获取的维度")
    filters: Optional[str] = Field(None, description="其他维度过滤条件，JSON字符串")
    limit: Optional[int] = Field(100, description="返回结果数量限制")
    offset: Optional[int] = Field(0, description="分页偏移量")
    
    def get_filters_dict(self) -> Dict[str, Any]:
        """将filters字符串转换为字典"""
        if not self.filters:
            return {}
        try:
            return json.loads(self.filters)
        except:
            return {}

# 维度关系统计请求模型
class DimensionRelationsRequest(BaseModel):
    primary_dimension: str = Field(..., description="主维度")
    related_dimension: str = Field(..., description="关联维度")
    primary_value: Optional[str] = Field(None, description="主维度值")
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    limit: Optional[int] = Field(10, description="返回结果数量限制")

# 导出消息数据请求模型
class ExportMessagesRequest(BaseModel):
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    tenant_id: Optional[str] = Field(None, description="租户ID筛选")
    user_id: Optional[str] = Field(None, description="用户ID筛选")
    agent_id: Optional[str] = Field(None, description="AgentID筛选")
    terminal_id: Optional[str] = Field(None, description="终端ID筛选")
    topic_type: Optional[str] = Field(None, description="主题类型筛选")
    task_id: Optional[str] = Field(None, description="任务ID筛选")
    format: Optional[str] = Field("csv", description="导出格式，可选值：csv、json")
    include_payload: Optional[bool] = Field(False, description="是否包含payload字段")
    include_raw: Optional[bool] = Field(False, description="是否包含raw_message字段")

# Task Reply趋势统计请求模型
class TaskReplyTrendRequest(BaseModel):
    start_time: datetime = Field(..., description="开始时间")
    end_time: datetime = Field(..., description="结束时间")
    tenant_id: Optional[str] = Field(None, description="租户ID筛选")
    granularity: str = Field("day", description="时间粒度，可选值：month、week、day、hour")