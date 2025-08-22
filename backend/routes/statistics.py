from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import FileResponse, StreamingResponse
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, text, and_, or_
import pandas as pd
from io import StringIO, BytesIO
import json
import csv
from datetime import datetime, timedelta
import pytz

from database import get_db, TopicMessage
from schemas.statistics import (
    ActivityStatisticsRequest,
    AggregationStatisticsRequest,
    TopicTypeStatisticsRequest,
    TopicPatternStatisticsRequest,
    MultiDimensionStatisticsRequest,
    HierarchyStatisticsRequest,
    DimensionListRequest,
    DimensionRelationsRequest,
    ExportMessagesRequest,
    TaskReplyTrendRequest
)

router = APIRouter()

# 获取中国标准时间
def get_china_time():
    """返回中国标准时间 (UTC+8)"""
    china_tz = pytz.timezone('Asia/Shanghai')
    return datetime.now(china_tz)

# 构建时间粒度SQL片段
def get_time_granularity_sql(granularity: str) -> str:
    """
    根据时间粒度构建SQL日期格式化表达式
    """
    try:
        if granularity == 'hour':
            return "DATE_FORMAT(created_at, '%Y-%m-%d %H:00:00')"
        elif granularity == 'day':
            return "DATE(created_at)"
        elif granularity == 'week':
            return "DATE(DATE_SUB(created_at, INTERVAL WEEKDAY(created_at) DAY))" 
        elif granularity == 'month':
            return "DATE_FORMAT(created_at, '%Y-%m-01')"
        else:
            # 默认按天
            return "DATE(created_at)"
    except Exception as e:
        print(f"生成时间粒度SQL时出错: {str(e)}")
        # 出错时使用基本的日期格式
        return "DATE(created_at)"

# 1. 活跃度统计接口
@router.get("/activity")
async def get_activity_statistics(
    request: ActivityStatisticsRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    获取指定维度下的MQTT消息活跃数量统计
    """
    dimension = request.dimension
    if dimension not in ['tenant_id', 'user_id', 'agent_id', 'terminal_id']:
        raise HTTPException(status_code=400, detail="无效的维度参数")
        
    granularity_sql = get_time_granularity_sql(request.granularity)
    
    # 构建基础查询
    query = (
        db.query(
            text(f"{granularity_sql} AS time_point"),
            getattr(TopicMessage, dimension).label("dimension_value"),
            func.count().label("count")
        )
        .filter(TopicMessage.created_at.between(request.start_time, request.end_time))
    )
    
    # 如果指定了维度值，则添加过滤条件
    if request.dimension_value:
        query = query.filter(getattr(TopicMessage, dimension) == request.dimension_value)
    
    # 分组并排序
    query = (
        query.group_by(text("time_point"), "dimension_value")
        .order_by(text("time_point DESC"), text("count DESC"))
        .limit(request.limit)
    )
    
    results = query.all()
    
    # 组织结果数据
    time_points = {}
    total_count = 0
    
    for time_point, dimension_value, count in results:
        if time_point not in time_points:
            time_points[time_point] = []
            
        time_points[time_point].append({
            "dimension_value": dimension_value,
            "count": count
        })
        total_count += count
    
    # 格式化输出
    statistics = [
        {"time_point": str(time_point), "items": items}
        for time_point, items in time_points.items()
    ]
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "dimension": dimension,
            "granularity": request.granularity,
            "total": total_count,
            "statistics": statistics
        }
    }

# 2. 聚合统计接口
@router.get("/aggregation")
async def get_aggregation_statistics(
    request: AggregationStatisticsRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    获取多个维度组合的聚合统计数据
    """
    dimensions = [d.strip() for d in request.dimensions.split(',')]
    for dim in dimensions:
        if dim not in ['tenant_id', 'user_id', 'agent_id', 'terminal_id', 'topic_type']:
            raise HTTPException(status_code=400, detail=f"无效的维度参数: {dim}")
    
    granularity_sql = get_time_granularity_sql(request.granularity)
    filters = request.get_filters_dict()
    
    # 构建查询
    dimension_cols = [getattr(TopicMessage, dim).label(dim) for dim in dimensions]
    query = (
        db.query(
            text(f"{granularity_sql} AS time_point"),
            *dimension_cols,
            func.count().label("count")
        )
        .filter(TopicMessage.created_at.between(request.start_time, request.end_time))
    )
    
    # 添加过滤条件
    for filter_key, filter_value in filters.items():
        if hasattr(TopicMessage, filter_key):
            query = query.filter(getattr(TopicMessage, filter_key) == filter_value)
    
    # 分组并排序
    group_by_cols = [text("time_point")] + dimensions
    query = (
        query.group_by(*group_by_cols)
        .order_by(text("time_point DESC"), text("count DESC"))
        .limit(request.limit)
    )
    
    results = query.all()
    
    # 组织结果数据
    time_points = {}
    total_count = 0
    
    for row in results:
        time_point = str(row.time_point)
        if time_point not in time_points:
            time_points[time_point] = []
        
        dimension_values = {}
        for dim in dimensions:
            dimension_values[dim] = getattr(row, dim)
        
        time_points[time_point].append({
            "dimension_values": dimension_values,
            "count": row.count
        })
        
        total_count += row.count
    
    # 格式化输出
    statistics = [
        {"time_point": time_point, "items": items}
        for time_point, items in time_points.items()
    ]
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "dimensions": dimensions,
            "granularity": request.granularity,
            "total": total_count,
            "statistics": statistics
        }
    }

# 3. 主题类型活跃度统计
@router.get("/topic_type")
async def get_topic_type_statistics(
    request: TopicTypeStatisticsRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    按主题类型统计活跃消息数量
    """
    granularity_sql = get_time_granularity_sql(request.granularity)
    topic_types = request.get_topic_types_list()
    
    # 构建查询
    query = (
        db.query(
            text(f"{granularity_sql} AS time_point"),
            TopicMessage.topic_type,
            func.count().label("count")
        )
        .filter(TopicMessage.created_at.between(request.start_time, request.end_time))
    )
    
    # 添加过滤条件
    if request.tenant_id:
        query = query.filter(TopicMessage.tenant_id == request.tenant_id)
    if request.user_id:
        query = query.filter(TopicMessage.user_id == request.user_id)
    if request.agent_id:
        query = query.filter(TopicMessage.agent_id == request.agent_id)
    if request.terminal_id:
        query = query.filter(TopicMessage.terminal_id == request.terminal_id)
    if topic_types:
        query = query.filter(TopicMessage.topic_type.in_(topic_types))
    
    # 分组并排序
    query = (
        query.group_by(text("time_point"), TopicMessage.topic_type)
        .order_by(text("time_point DESC"), text("count DESC"))
    )
    
    results = query.all()
    
    # 组织结果数据
    time_points = {}
    total_count = 0
    
    for row in results:
        time_point = str(row.time_point)
        if time_point not in time_points:
            time_points[time_point] = []
            
        time_points[time_point].append({
            "topic_type": row.topic_type,
            "count": row.count
        })
        
        total_count += row.count
    
    # 格式化输出
    statistics = [
        {"time_point": time_point, "items": items}
        for time_point, items in time_points.items()
    ]
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "granularity": request.granularity,
            "total": total_count,
            "statistics": statistics
        }
    }

# 4. 主题路径模式活跃度
@router.get("/topic_pattern")
async def get_topic_pattern_statistics(
    request: TopicPatternStatisticsRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    基于主题路径模式统计活跃数量
    """
    granularity_sql = get_time_granularity_sql(request.granularity)
    
    # 构建查询
    query = (
        db.query(
            text(f"{granularity_sql} AS time_point"),
            func.count().label("count")
        )
        .filter(TopicMessage.created_at.between(request.start_time, request.end_time))
    )
    
    # 添加过滤条件
    if request.topic_pattern:
        pattern = request.topic_pattern.replace('%', '%%')  # 转义SQL通配符
        query = query.filter(TopicMessage.topic_path.like(pattern))
    if request.tenant_id:
        query = query.filter(TopicMessage.tenant_id == request.tenant_id)
    if request.user_id:
        query = query.filter(TopicMessage.user_id == request.user_id)
    if request.agent_id:
        query = query.filter(TopicMessage.agent_id == request.agent_id)
    if request.terminal_id:
        query = query.filter(TopicMessage.terminal_id == request.terminal_id)
    
    # 分组并排序
    query = (
        query.group_by(text("time_point"))
        .order_by(text("time_point DESC"))
    )
    
    results = query.all()
    
    # 组织结果数据
    statistics = []
    total_count = 0
    
    for row in results:
        statistics.append({
            "time_point": str(row.time_point),
            "count": row.count
        })
        total_count += row.count
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "granularity": request.granularity,
            "topic_pattern": request.topic_pattern,
            "total": total_count,
            "statistics": statistics
        }
    }

# 5. 多维度组合筛选统计
@router.post("/multi_dimension")
async def get_multi_dimension_statistics(
    request: MultiDimensionStatisticsRequest,
    db: Session = Depends(get_db)
):
    """
    提供更灵活的多维度组合统计
    """
    for dim in request.dimensions:
        if dim not in ['tenant_id', 'user_id', 'agent_id', 'terminal_id', 'topic_type', 'task_id']:
            raise HTTPException(status_code=400, detail=f"无效的维度参数: {dim}")
    
    granularity_sql = get_time_granularity_sql(request.granularity)
    group_by = request.group_by or request.dimensions
    
    # 构建查询
    dimension_cols = [getattr(TopicMessage, dim).label(dim) for dim in request.dimensions]
    query = (
        db.query(
            text(f"{granularity_sql} AS time_point"),
            *dimension_cols,
            func.count().label("count")
        )
        .filter(TopicMessage.created_at.between(request.start_time, request.end_time))
    )
    
    # 添加过滤条件
    for filter_key, filter_value in request.filters.items():
        if filter_key == "topic_type" and isinstance(filter_value, list):
            query = query.filter(TopicMessage.topic_type.in_(filter_value))
        elif filter_key == "topic_path_like" and isinstance(filter_value, str):
            pattern = filter_value.replace('%', '%%')  # 转义SQL通配符
            query = query.filter(TopicMessage.topic_path.like(pattern))
        elif hasattr(TopicMessage, filter_key):
            query = query.filter(getattr(TopicMessage, filter_key) == filter_value)
    
    # 分组并排序
    group_by_cols = [text("time_point")] + [getattr(TopicMessage, dim) for dim in group_by]
    query = (
        query.group_by(*group_by_cols)
        .order_by(text("time_point DESC"), text("count DESC"))
        .limit(request.limit)
    )
    
    results = query.all()
    
    # 组织结果数据
    time_points = {}
    total_count = 0
    
    for row in results:
        time_point = str(row.time_point)
        if time_point not in time_points:
            time_points[time_point] = []
        
        dimensions_dict = {}
        for dim in group_by:
            dimensions_dict[dim] = getattr(row, dim)
        
        time_points[time_point].append({
            "dimensions": dimensions_dict,
            "count": row.count
        })
        
        total_count += row.count
    
    # 格式化输出
    statistics = [
        {"time_point": time_point, "groups": groups}
        for time_point, groups in time_points.items()
    ]
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "total": total_count,
            "statistics": statistics
        }
    }

# 6. 层级关系统计
@router.get("/hierarchy")
async def get_hierarchy_statistics(
    request: HierarchyStatisticsRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    获取租户-用户-Agent-终端的层级关系统计
    """
    if request.level not in ['tenant_id', 'user_id', 'agent_id', 'terminal_id']:
        raise HTTPException(status_code=400, detail="无效的层级参数")
    
    # 定义层级顺序
    hierarchy_levels = ['tenant_id', 'user_id', 'agent_id', 'terminal_id']
    level_index = hierarchy_levels.index(request.level)
    
    # 确定需要查询的下级层级
    next_levels = hierarchy_levels[level_index+1:level_index+1+request.depth]
    if not next_levels:
        raise HTTPException(status_code=400, detail="没有更深的层级可查询")
    
    # 构建基础查询条件
    conditions = [
        TopicMessage.created_at.between(request.start_time, request.end_time)
    ]
    
    if request.value:
        conditions.append(getattr(TopicMessage, request.level) == request.value)
    
    if request.topic_type:
        conditions.append(TopicMessage.topic_type == request.topic_type)
    
    # 递归构建层级数据
    def build_hierarchy_level(current_level, current_value, remaining_depth, parent_conditions):
        if remaining_depth <= 0 or current_level >= len(hierarchy_levels):
            return None
        
        next_level = hierarchy_levels[current_level]
        level_conditions = parent_conditions.copy()
        
        if current_value:
            level_conditions.append(getattr(TopicMessage, hierarchy_levels[current_level-1]) == current_value)
        
        # 查询当前层级的数据
        query = (
            db.query(
                getattr(TopicMessage, next_level).label("value"),
                func.count().label("count")
            )
            .filter(*level_conditions)
            .group_by(getattr(TopicMessage, next_level))
            .order_by(text("count DESC"))
        )
        
        results = query.all()
        child_items = []
        
        for row in results:
            if not row.value:  # 跳过空值
                continue
                
            child_data = {
                "level": next_level,
                "value": row.value,
                "count": row.count
            }
            
            # 如果还有更深层级，递归查询
            if remaining_depth > 1 and current_level + 1 < len(hierarchy_levels):
                children = build_hierarchy_level(
                    current_level + 1, 
                    row.value,
                    remaining_depth - 1,
                    level_conditions
                )
                if children:
                    child_data["children"] = children
            
            child_items.append(child_data)
        
        return child_items
    
    # 开始构建层级数据
    hierarchy_data = {
        "level": request.level,
        "value": request.value
    }
    
    children = build_hierarchy_level(level_index + 1, request.value, request.depth, conditions)
    if children:
        hierarchy_data["children"] = children
    
    return {
        "code": 0,
        "message": "success",
        "data": hierarchy_data
    }

# 7. 维度列表
@router.get("/dimensions/list")
async def get_dimension_list(
    request: DimensionListRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    获取指定维度的唯一值列表
    """
    if request.dimension not in ['tenant_id', 'user_id', 'agent_id', 'terminal_id', 'topic_type']:
        raise HTTPException(status_code=400, detail="无效的维度参数")
    
    filters = request.get_filters_dict()
    
    # 构建查询
    query = (
        db.query(getattr(TopicMessage, request.dimension))
        .filter(getattr(TopicMessage, request.dimension) != None)
        .distinct()
    )
    
    # 添加过滤条件
    for filter_key, filter_value in filters.items():
        if hasattr(TopicMessage, filter_key):
            query = query.filter(getattr(TopicMessage, filter_key) == filter_value)
    
    # 获取总数
    total_count = query.count()
    
    # 分页查询
    results = (
        query.order_by(getattr(TopicMessage, request.dimension))
        .offset(request.offset)
        .limit(request.limit)
        .all()
    )
    
    # 提取值列表
    items = [getattr(r, request.dimension) for r in results if getattr(r, request.dimension)]
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "dimension": request.dimension,
            "total": total_count,
            "items": items,
            "limit": request.limit,
            "offset": request.offset
        }
    }

# 8. 维度关系统计
@router.get("/dimensions/relations")
async def get_dimension_relations(
    request: DimensionRelationsRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    获取两个维度之间的关系统计
    """
    if request.primary_dimension not in ['tenant_id', 'user_id', 'agent_id', 'terminal_id']:
        raise HTTPException(status_code=400, detail="无效的主维度参数")
    
    if request.related_dimension not in ['tenant_id', 'user_id', 'agent_id', 'terminal_id']:
        raise HTTPException(status_code=400, detail="无效的关联维度参数")
    
    if request.primary_dimension == request.related_dimension:
        raise HTTPException(status_code=400, detail="主维度和关联维度不能相同")
    
    # 构建查询条件
    conditions = []
    
    if request.primary_value:
        conditions.append(getattr(TopicMessage, request.primary_dimension) == request.primary_value)
    
    if request.start_time and request.end_time:
        conditions.append(TopicMessage.created_at.between(request.start_time, request.end_time))
    
    # 构建查询
    query = (
        db.query(
            getattr(TopicMessage, request.primary_dimension).label("primary_value"),
            getattr(TopicMessage, request.related_dimension).label("related_value"),
            func.count().label("count")
        )
        .filter(getattr(TopicMessage, request.primary_dimension) != None)
        .filter(getattr(TopicMessage, request.related_dimension) != None)
    )
    
    if conditions:
        query = query.filter(*conditions)
    
    # 分组并排序
    query = (
        query.group_by(
            getattr(TopicMessage, request.primary_dimension),
            getattr(TopicMessage, request.related_dimension)
        )
        .order_by(text("primary_value"), text("count DESC"))
    )
    
    results = query.all()
    
    # 组织结果数据
    primary_values = {}
    
    for row in results:
        primary_value = row.primary_value
        related_value = row.related_value
        count = row.count
        
        if not primary_value or not related_value:
            continue
        
        if primary_value not in primary_values:
            primary_values[primary_value] = []
        
        primary_values[primary_value].append({
            "value": related_value,
            "count": count
        })
    
    # 限制每个主维度下关联维度的数量
    for primary_value in primary_values:
        primary_values[primary_value] = primary_values[primary_value][:request.limit]
    
    # 格式化输出
    relations = [
        {
            "primary_value": primary_value,
            "related_values": related_values
        }
        for primary_value, related_values in primary_values.items()
    ]
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "primary_dimension": request.primary_dimension,
            "related_dimension": request.related_dimension,
            "relations": relations
        }
    }

# 9. 导出消息数据
@router.get("/export/messages")
async def export_messages(
    request: ExportMessagesRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    导出符合条件的topic_messages数据
    """
    # 构建查询
    query = db.query(TopicMessage).filter(
        TopicMessage.created_at.between(request.start_time, request.end_time)
    )
    
    # 添加过滤条件
    if request.tenant_id:
        query = query.filter(TopicMessage.tenant_id == request.tenant_id)
    if request.user_id:
        query = query.filter(TopicMessage.user_id == request.user_id)
    if request.agent_id:
        query = query.filter(TopicMessage.agent_id == request.agent_id)
    if request.terminal_id:
        query = query.filter(TopicMessage.terminal_id == request.terminal_id)
    if request.topic_type:
        query = query.filter(TopicMessage.topic_type == request.topic_type)
    if request.task_id:
        query = query.filter(TopicMessage.task_id == request.task_id)
    
    # 执行查询
    results = query.order_by(TopicMessage.created_at.desc()).all()
    
    # 生成文件名
    timestamp = get_china_time().strftime("%Y%m%d_%H%M%S")
    filename = f"topic_messages_{timestamp}.{request.format}"
    
    # 准备数据字段
    fields = [
        "id", "topic_path", "topic_type", "tenant_id", "user_id", 
        "agent_id", "terminal_id", "task_id", "created_at"
    ]
    
    if request.include_payload:
        fields.append("payload")
    
    if request.include_raw:
        fields.append("raw_message")
    
    # 导出CSV格式
    if request.format == "csv":
        output = StringIO()
        writer = csv.writer(output)
        
        # 写入表头
        writer.writerow(fields)
        
        # 写入数据行
        for row in results:
            data_row = [getattr(row, field) for field in fields if field != "payload"]
            
            # 特殊处理JSON字段
            if request.include_payload and row.payload:
                data_row.append(json.dumps(row.payload, ensure_ascii=False))
            
            writer.writerow(data_row)
        
        # 生成响应
        output.seek(0)
        
        response = StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv"
        )
        response.headers["Content-Disposition"] = f"attachment; filename={filename}"
        return response
    
    # 导出JSON格式
    elif request.format == "json":
        result_data = []
        
        for row in results:
            row_dict = {}
            
            for field in fields:
                if field == "created_at":
                    row_dict[field] = str(getattr(row, field))
                elif field == "payload" and row.payload:
                    row_dict[field] = row.payload
                else:
                    row_dict[field] = getattr(row, field)
            
            result_data.append(row_dict)
        
        # 生成响应
        response = Response(
            content=json.dumps(result_data, ensure_ascii=False),
            media_type="application/json"
        )
        response.headers["Content-Disposition"] = f"attachment; filename={filename}"
        return response
    
    else:
        raise HTTPException(status_code=400, detail="不支持的导出格式，支持的格式：csv、json")

@router.get("/task_reply_trend")
async def get_task_reply_trend(
    request: TaskReplyTrendRequest = Depends(),
    db: Session = Depends(get_db)
):
    """
    获取指定租户在时间范围内的task_reply活动趋势统计
    
    参数:
    - start_time: 开始时间
    - end_time: 结束时间
    - tenant_id: 租户ID（可选）
    - granularity: 时间粒度，可选值：month、week、day、hour，默认为day
    
    返回:
    - 按时间轴统计的task_reply消息数量趋势
    """
    # 检查时间粒度参数
    if request.granularity not in ['month', 'week', 'day', 'hour']:
        raise HTTPException(status_code=400, detail="无效的时间粒度参数，有效值为：month、week、day、hour")
    
    # 获取时间粒度SQL
    granularity_sql = get_time_granularity_sql(request.granularity)
    
    # 构建基础查询
    query = (
        db.query(
            text(f"{granularity_sql} AS time_point"),
            func.count().label("count")
        )
        .filter(TopicMessage.topic_type == "task_reply")
        .filter(TopicMessage.created_at.between(request.start_time, request.end_time))
    )
    
    # 添加租户过滤条件
    if request.tenant_id:
        query = query.filter(TopicMessage.tenant_id == request.tenant_id)
    
    # 分组并排序
    query = (
        query.group_by(text("time_point"))
        .order_by(text("time_point ASC"))
    )
    
    results = query.all()
    
    # 格式化结果数据
    trend_data = []
    total_count = 0
    
    for row in results:
        time_point, count = row
        trend_data.append({
            "time_point": str(time_point),
            "count": count
        })
        total_count += count
    
    return {
        "code": 0,
        "message": "success",
        "data": {
            "tenant_id": request.tenant_id,
            "granularity": request.granularity,
            "total": total_count,
            "trend": trend_data
        }
    }