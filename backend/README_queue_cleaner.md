# RabbitMQ 队列清理工具使用说明

这个工具用于清理 RabbitMQ 中积压的过期 MQTT 订阅队列，特别是那些由 `all_topic_monitoring_service` 创建但目前已经没有对应消费者的队列。

## 背景

当 MQTT 客户端（如 `all_topic_monitoring_service`）连接到 RabbitMQ 并订阅主题时，RabbitMQ 会创建形如 `mqtt-subscription-{client_id}qos{qos_level}` 的队列。如果客户端异常断开连接而没有正常清理，这些队列可能会持续存在并积压消息，导致服务器磁盘空间耗尽。

## 使用方法

### 基本用法

```bash
python backend/clean_stale_queues.py
```

这将使用默认环境配置，检测并删除所有过期的 MQTT 订阅队列。

### 命令行参数

- `--env` - 指定环境名称，默认使用 "production" 环境
- `--vhost` - 指定 RabbitMQ 虚拟主机路径，默认为 "/"
- `--purge-only` - 只清空队列中的消息，不删除队列本身
- `--dry-run` - 只显示将要删除的队列，不执行实际操作
- `--pattern` - 自定义正则表达式模式，用于匹配要删除的队列名称
- `--test-only` - 只测试RabbitMQ管理API连接是否正常，不执行任何清理操作
- `--aggressive` - 积极模式：通过多轮循环删除确保清理彻底，能处理持续创建的队列
- `--rounds` - 积极模式下的最大删除轮数，默认3轮

### 示例

1. 显示哪些队列将被删除，但不执行实际操作：

```bash
python backend/clean_stale_queues.py --dry-run
```

2. 只清空队列中的消息，保留队列结构：

```bash
python backend/clean_stale_queues.py --purge-only
```

3. 使用开发环境配置：

```bash
python backend/clean_stale_queues.py --env development
```

4. 清理特定模式的队列：

```bash
python backend/clean_stale_queues.py --pattern "mqtt-subscription-topic_status_service_.*"
```

5. 只测试连接是否正常：

```bash
python backend/clean_stale_queues.py --test-only
```

6. 使用积极模式彻底清理队列，执行5轮删除：

```bash
python backend/clean_stale_queues.py --aggressive --rounds 5
```

## 清理持续创建的队列

如果您在运行脚本时发现有代码持续创建新队列，导致无法彻底清理，可以使用以下策略：

1. **使用积极模式**：添加`--aggressive`参数，让脚本循环多次检测和删除，确保清理彻底：
   ```bash
   python backend/clean_stale_queues.py --aggressive
   ```

2. **增加删除轮数**：如果默认的3轮不够，可以使用`--rounds`参数增加轮数：
   ```bash
   python backend/clean_stale_queues.py --aggressive --rounds 10
   ```

3. **停止相关服务**：在执行清理前，先停止可能创建队列的服务（如all_topic_monitoring_service）

4. **使用crontab定期运行**：设置脚本定期运行，确保新创建的队列最终会被清理

## 定期清理

建议将此脚本添加到系统定时任务中，定期执行以防止队列积压。例如，可以通过 crontab 设置每日自动清理：

```bash
# 每天凌晨3点执行清理
0 3 * * * cd /path/to/your/project && python backend/clean_stale_queues.py >> /var/log/queue_cleaner.log 2>&1
```

## 注意事项

1. 脚本会智能检测哪些队列是真正没有活动消费者的，避免误删当前正在使用的队列
2. 执行删除操作前，建议先使用 `--dry-run` 参数查看将要删除的队列
3. 如果只想清空队列中的消息而不删除队列结构，可以使用 `--purge-only` 参数
4. 脚本需要 RabbitMQ 管理API 权限，确保提供的用户有足够的权限 

## 故障排查

如果脚本运行出现问题，请检查以下事项：

1. 确认RabbitMQ管理API端口是否正确（通常是15672）
2. 验证用户名和密码是否有权限访问管理API
3. 使用`--test-only`参数测试连接是否正常
4. 检查环境配置中的host和port是否正确
5. 确保网络连接正常，没有防火墙阻止

如果遇到`404 Not Found`错误，可能是URL格式问题或虚拟主机路径不正确，请确认vhost参数是否正确。 