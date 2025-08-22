#!/usr/bin/env python3
import requests
import json
import re
import time
import argparse
import logging
from config import env_manager

# 配置日志
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    datefmt='%Y-%m-%d %H:%M:%S')
logger = logging.getLogger('queue_cleaner')

# MQTT订阅队列的前缀模式
MQTT_SUBSCRIPTION_PATTERN = r'mqtt-subscription-all_topic_monitoring_service_\d+qos\d+'

def get_auth_headers(username, password):
    """获取RabbitMQ API的认证头"""
    import base64
    auth_string = f"{username}:{password}"
    encoded_auth = base64.b64encode(auth_string.encode()).decode()
    return {"Authorization": f"Basic {encoded_auth}"}

def list_queues(host, port, vhost, username, password):
    """获取所有队列列表"""
    # 确保vhost正确编码，避免URL路径问题
    import urllib.parse
    encoded_vhost = urllib.parse.quote(vhost, safe='')
    # 修复URL格式，避免多余的斜杠
    url = f"http://{host}:{port}/api/queues/{encoded_vhost}"
    headers = get_auth_headers(username, password)
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"获取队列列表失败: {str(e)}")
        return []

def delete_queue(host, port, vhost, queue_name, username, password):
    """删除指定队列"""
    import urllib.parse
    encoded_vhost = urllib.parse.quote(vhost, safe='')
    encoded_queue = urllib.parse.quote(queue_name, safe='')
    # 修复URL格式，确保没有多余斜杠
    url = f"http://{host}:{port}/api/queues/{encoded_vhost}/{encoded_queue}"
    headers = get_auth_headers(username, password)
    
    try:
        response = requests.delete(url, headers=headers, timeout=10)
        response.raise_for_status()
        logger.info(f"成功删除队列: {queue_name}")
        return True
    except requests.exceptions.RequestException as e:
        logger.error(f"删除队列 {queue_name} 失败: {str(e)}")
        return False

def purge_queue(host, port, vhost, queue_name, username, password):
    """清空指定队列的所有消息"""
    import urllib.parse
    encoded_vhost = urllib.parse.quote(vhost, safe='')
    encoded_queue = urllib.parse.quote(queue_name, safe='')
    # 修复URL格式，确保没有多余斜杠
    url = f"http://{host}:{port}/api/queues/{encoded_vhost}/{encoded_queue}/contents"
    headers = get_auth_headers(username, password)
    headers["Content-Type"] = "application/json"
    
    try:
        # 空的请求体表示清空所有消息
        response = requests.delete(url, headers=headers, json={}, timeout=10)
        response.raise_for_status()
        logger.info(f"成功清空队列: {queue_name}")
        return True
    except requests.exceptions.RequestException as e:
        logger.error(f"清空队列 {queue_name} 失败: {str(e)}")
        return False

def list_connections(host, port, username, password):
    """获取所有客户端连接"""
    url = f"http://{host}:{port}/api/connections"
    headers = get_auth_headers(username, password)
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"获取连接列表失败: {str(e)}")
        return []

def find_stale_queues(queues, connections, pattern=MQTT_SUBSCRIPTION_PATTERN):
    """查找没有对应消费者的过期队列"""
    # 获取所有活动的客户端ID
    active_client_ids = []
    for conn in connections:
        client_id = conn.get('client_properties', {}).get('connection_name', '')
        if client_id:
            active_client_ids.append(client_id)
    
    logger.info(f"找到 {len(active_client_ids)} 个活动连接")
    
    # 查找匹配模式但没有活动消费者的队列
    stale_queues = []
    for queue in queues:
        queue_name = queue.get('name', '')
        if re.match(pattern, queue_name):
            # 从队列名称中提取客户端ID部分
            client_id_match = re.search(r'mqtt-subscription-(.+?)qos\d+', queue_name)
            if client_id_match:
                client_id = client_id_match.group(1)
                # 检查该客户端ID是否仍然活动
                if not any(client_id in active_id for active_id in active_client_ids):
                    stale_queues.append(queue)
    
    return stale_queues

def test_connection(host, port, username, password):
    """测试RabbitMQ管理API连接"""
    url = f"http://{host}:{port}/api/overview"
    headers = get_auth_headers(username, password)
    
    try:
        response = requests.get(url, headers=headers, timeout=5)
        response.raise_for_status()
        logger.info("RabbitMQ管理API连接测试成功")
        return True
    except requests.exceptions.ConnectionError:
        logger.error(f"无法连接到RabbitMQ管理API，请检查主机和端口是否正确: {host}:{port}")
        return False
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            logger.error("认证失败，请检查用户名和密码")
        else:
            logger.error(f"HTTP错误: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"连接测试失败: {str(e)}")
        return False

def delete_queues_aggressively(host, port, vhost, pattern, username, password, max_iterations=3, delay=2):
    """积极模式删除队列，通过多轮循环确保删除彻底"""
    import time
    total_deleted = 0
    
    for iteration in range(max_iterations):
        # 获取当前所有队列
        all_queues = list_queues(host, port, vhost, username, password)
        if not all_queues:
            logger.info("没有找到队列，停止删除")
            break
            
        # 获取所有连接
        all_connections = list_connections(host, port, username, password)
        
        # 查找过期队列
        stale_queues = find_stale_queues(all_queues, all_connections, pattern)
        if not stale_queues:
            logger.info(f"第 {iteration+1} 轮：没有找到过期队列，停止删除")
            break
            
        logger.info(f"第 {iteration+1} 轮：找到 {len(stale_queues)} 个过期队列")
        
        # 删除发现的过期队列
        deleted_count = 0
        for queue in stale_queues:
            queue_name = queue.get('name', '')
            if delete_queue(host, port, vhost, queue_name, username, password):
                deleted_count += 1
                total_deleted += 1
            
            # 短暂等待避免服务器压力过大
            time.sleep(0.2)
            
        logger.info(f"第 {iteration+1} 轮：成功删除 {deleted_count} 个过期队列")
        
        # 如果没有删除任何队列，就退出循环
        if deleted_count == 0:
            break
            
        # 等待一段时间，让可能的新队列稳定下来
        if iteration < max_iterations - 1:
            logger.info(f"等待 {delay} 秒后开始下一轮删除...")
            time.sleep(delay)
    
    return total_deleted

def main():
    parser = argparse.ArgumentParser(description='清理RabbitMQ中积压的过期MQTT订阅队列')
    parser.add_argument('--env', type=str, default='production', help='环境名称')
    parser.add_argument('--vhost', type=str, default='/', help='虚拟主机')
    parser.add_argument('--purge-only', action='store_true', help='只清空队列消息，不删除队列')
    parser.add_argument('--dry-run', action='store_true', help='只显示将要删除的队列，不实际操作')
    parser.add_argument('--pattern', type=str, default=MQTT_SUBSCRIPTION_PATTERN, 
                      help='队列名称匹配模式(正则表达式)')
    parser.add_argument('--test-only', action='store_true', help='只测试连接是否正常')
    parser.add_argument('--aggressive', action='store_true', 
                      help='积极模式：多轮循环删除，确保删除所有符合条件的队列，包括过程中新创建的')
    parser.add_argument('--rounds', type=int, default=3, 
                      help='积极模式下的最大删除轮数，默认3轮')
    
    args = parser.parse_args()
    
    # 获取环境配置
    environment = env_manager.get_environment(args.env)
    if not environment:
        environment = env_manager.get_default_environment()
        logger.info(f"未找到环境 '{args.env}', 使用默认环境")
    
    host = environment.host
    management_port = environment.management_port
    username = environment.username
    password = environment.password
    vhost = args.vhost
    
    # 打印当前使用的环境信息
    print(f"当前使用的环境: {args.env}")
    print(f"MQTT主机: {host}")
    print(f"管理端口: {management_port}")
    print(f"虚拟主机: {vhost}")
    
    # 先测试连接
    if not test_connection(host, management_port, username, password):
        print("连接测试失败，脚本将退出")
        return 1
    
    if args.test_only:
        print("连接测试成功，脚本将退出")
        return 0
    
    logger.info(f"正在连接 RabbitMQ 管理接口 {host}:{management_port}")
    
    # 使用积极模式删除
    if args.aggressive:
        if args.dry_run:
            logger.info("干运行模式下不能使用积极删除模式")
            args.aggressive = False
        else:
            logger.info(f"使用积极模式，最多进行 {args.rounds} 轮删除操作")
    
    if args.aggressive and not args.purge_only:
        cleaned_count = delete_queues_aggressively(
            host, 
            management_port, 
            vhost, 
            args.pattern, 
            username, 
            password,
            max_iterations=args.rounds
        )
        logger.info(f"积极模式共删除 {cleaned_count} 个过期队列")
        return 0
    
    # 获取所有队列（标准模式）
    all_queues = list_queues(host, management_port, vhost, username, password)
    logger.info(f"找到 {len(all_queues)} 个队列")
    
    # 获取所有连接
    all_connections = list_connections(host, management_port, username, password)
    
    # 查找过期队列
    stale_queues = find_stale_queues(all_queues, all_connections, args.pattern)
    logger.info(f"找到 {len(stale_queues)} 个过期队列")
    
    # 打印将要清理的队列
    for queue in stale_queues:
        queue_name = queue.get('name', '')
        message_count = queue.get('messages', 0)
        logger.info(f"过期队列: {queue_name} (消息数: {message_count})")
    
    if args.dry_run:
        logger.info("干运行模式，不执行实际操作")
        return 0
    
    # 清理过期队列
    cleaned_count = 0
    for queue in stale_queues:
        queue_name = queue.get('name', '')
        if args.purge_only:
            # 只清空队列消息，不删除队列
            if purge_queue(host, management_port, vhost, queue_name, username, password):
                cleaned_count += 1
        else:
            # 删除整个队列
            if delete_queue(host, management_port, vhost, queue_name, username, password):
                cleaned_count += 1
        
        # 添加短暂延迟，避免对服务器造成过大压力
        time.sleep(0.5)
    
    logger.info(f"成功{'清空' if args.purge_only else '删除'} {cleaned_count} 个过期队列")
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main()) 