<template>
  <div class="task-status-block">
    <div class="section-title" v-if="title">
      <h3 class="title">{{ title }}</h3>
    </div>
    
    <div class="status-cards-wrapper">
      <div class="status-cards">
        <!-- 使用v-for遍历终端状态，确保每个卡片有独立的data-terminal-id属性 -->
        <div v-for="terminal in terminalStatus" :key="terminal.id" 
             class="status-card" 
             :class="getStatusClass(terminal.currentStatus)"
             :data-terminal-id="terminal.id">
          <div class="card-icon">
            <div class="status-icon" :class="getStatusIconClass(terminal.currentStatus)"></div>
          </div>
          <div class="card-content">
            <div class="terminal-header">
              <h3>{{ terminal.name || '终端' }}</h3>
              <span class="terminal-badge" v-if="terminal.id">{{ terminal.id.substring(0, 8) }}...</span>
            </div>
            
            <div class="status-value">{{ getStatusLabel(terminal.currentStatus) }}</div>
            
            <div class="status-message">{{ terminal.latestMessage || '等待状态更新...' }}</div>
            
            <div class="status-time" v-if="terminal.lastUpdateTime">
              更新时间: {{ terminal.lastUpdateTime }}
            </div>
            
            <!-- 任务进度指示器 -->
            <div class="task-progress-container">
              <div class="progress-steps">
                <div class="progress-step" 
                     v-for="(step, index) in statusSteps" 
                     :key="index"
                     :class="{
                       'active': isStatusActive(step, terminal.currentStatus),
                       'completed': isStatusCompleted(step, terminal.currentStatus)
                     }">
                  <div class="step-indicator"></div>
                  <div class="step-label">{{ getStepLabel(step) }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'TaskStatusBlock',
  props: {
    title: {
      type: String,
      default: ''
    },
    terminalStatus: {
      type: Array,
      default: () => []
    },
    credentials: {
      type: Object,
      default: null
    }
  },
  data() {
    return {
      statusSteps: ['queued', 'started', 'running', 'completed']
    }
  },
  methods: {
    // 获取状态标签
    getStatusLabel(status) {
      const labels = {
        'queued': '队列中',
        'started': '已开始',
        'running': '运行中',
        'completed': '已完成',
        'error': '错误',
        '': '未知'
      };
      return labels[status] || '未知';
    },
    
    // 获取步骤标签
    getStepLabel(step) {
      const labels = {
        'queued': '排队',
        'started': '开始',
        'running': '运行',
        'completed': '完成'
      };
      return labels[step] || step;
    },
    
    // 获取状态CSS类
    getStatusClass(status) {
      switch(status) {
        case 'queued': return 'status-queued';
        case 'started': return 'status-started';
        case 'running': return 'status-running';
        case 'completed': return 'status-completed';
        default: return 'status-unknown';
      }
    },
    
    // 获取状态图标CSS类
    getStatusIconClass(status) {
      switch(status) {
        case 'queued': return 'icon-queued';
        case 'started': return 'icon-started';
        case 'running': return 'icon-running';
        case 'completed': return 'icon-completed';
        default: return 'icon-unknown';
      }
    },
    
    // 检查状态是否处于激活
    isStatusActive(step, currentStatus) {
      return currentStatus === step;
    },
    
    // 检查状态是否已完成
    isStatusCompleted(step, currentStatus) {
      const currentIndex = this.statusSteps.indexOf(currentStatus);
      const stepIndex = this.statusSteps.indexOf(step);
      
      return currentIndex > stepIndex;
    }
  }
}
</script>

<style scoped>
.task-status-block {
  margin-bottom: 20px;
}

.section-title {
  margin-bottom: 15px;
  display: flex;
  align-items: center;
}

.section-title .title {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.status-cards-wrapper {
  background-color: #f8f9fc;
  border-radius: 10px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  padding: 20px;
  margin-bottom: 20px;
}

.status-cards {
  display: flex;
  flex-wrap: wrap;
  gap: 15px;
}

.status-card {
  flex: 1;
  min-width: 280px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.05);
  overflow: hidden;
  transition: all 0.3s ease;
  border-left: 4px solid #909399;
}

.status-queued { border-left-color: #909399; }
.status-started { border-left-color: #E6A23C; }
.status-running { border-left-color: #409EFF; }
.status-completed { border-left-color: #67C23A; }
.status-unknown { border-left-color: #F56C6C; }

.card-content {
  padding: 15px;
}

.card-content h3 {
  margin: 0 0 10px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.status-value {
  font-size: 18px;
  font-weight: 600;
  margin-bottom: 8px;
}

.status-queued .status-value { color: #909399; }
.status-started .status-value { color: #E6A23C; }
.status-running .status-value { color: #409EFF; }
.status-completed .status-value { color: #67C23A; }

.status-message {
  font-size: 14px;
  color: #606266;
  margin-bottom: 10px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.status-time {
  font-size: 12px;
  color: #909399;
}

.terminal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.terminal-badge {
  font-size: 12px;
  background-color: #f0f2f5;
  color: #606266;
  padding: 2px 6px;
  border-radius: 4px;
}

.task-progress-container {
  margin-top: 15px;
}

.progress-steps {
  display: flex;
  justify-content: space-between;
}

.progress-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  position: relative;
  flex: 1;
}

.progress-step:not(:last-child)::after {
  content: '';
  position: absolute;
  top: 10px;
  right: -50%;
  width: 100%;
  height: 2px;
  background-color: #EBEEF5;
  z-index: 0;
}

.progress-step.completed:not(:last-child)::after {
  background-color: #67C23A;
}

.step-indicator {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background-color: #EBEEF5;
  margin-bottom: 8px;
  z-index: 1;
  border: 2px solid #EBEEF5;
}

.progress-step.active .step-indicator {
  background-color: #409EFF;
  border-color: #409EFF;
}

.progress-step.completed .step-indicator {
  background-color: #67C23A;
  border-color: #67C23A;
}

.step-label {
  font-size: 12px;
  color: #909399;
}

.progress-step.active .step-label {
  color: #409EFF;
  font-weight: 500;
}

.progress-step.completed .step-label {
  color: #67C23A;
  font-weight: 500;
}

@media (max-width: 1200px) {
  .status-cards {
    flex-direction: column;
  }
}
</style> 