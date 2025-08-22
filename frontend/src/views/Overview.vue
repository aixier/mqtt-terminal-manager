<template>
  <div class="overview-container">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <h3>系统概览</h3>
          <el-button type="primary" size="small" @click="refreshData">刷新</el-button>
        </div>
      </template>
      
      <el-skeleton :loading="loading" animated>
        <template #default>
          <div v-if="overview">
            <!-- 基本信息 -->
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="status-card">
                  <div class="title">节点状态</div>
                  <div class="value" :class="overview.status === 'running' ? 'success' : 'danger'">
                    {{ overview.status === 'running' ? '运行中' : '异常' }}
                  </div>
                </div>
              </el-col>
              
              <el-col :span="6">
                <div class="status-card">
                  <div class="title">版本</div>
                  <div class="value">{{ overview.version || 'Unknown' }}</div>
                </div>
              </el-col>
              
              <el-col :span="6">
                <div class="status-card">
                  <div class="title">节点名称</div>
                  <div class="value">{{ overview.node || 'Unknown' }}</div>
                </div>
              </el-col>
              
              <el-col :span="6">
                <div class="status-card">
                  <div class="title">Erlang版本</div>
                  <div class="value">{{ overview.erlang_version || 'Unknown' }}</div>
                </div>
              </el-col>
            </el-row>
            
            <!-- 资源统计 -->
            <h4 class="section-title">资源统计</h4>
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="stats-card">
                  <div class="title">队列数量</div>
                  <div class="value">{{ getObjectTotal('queues') }}</div>
                </div>
              </el-col>
              
              <el-col :span="6">
                <div class="stats-card">
                  <div class="title">交换机数量</div>
                  <div class="value">{{ getObjectTotal('exchanges') }}</div>
                </div>
              </el-col>
              
              <el-col :span="6">
                <div class="stats-card">
                  <div class="title">连接数量</div>
                  <div class="value">{{ getObjectTotal('connections') }}</div>
                </div>
              </el-col>
              
              <el-col :span="6">
                <div class="stats-card">
                  <div class="title">消费者数量</div>
                  <div class="value">{{ getObjectTotal('consumers') }}</div>
                </div>
              </el-col>
            </el-row>
            
            <!-- 消息统计 -->
            <h4 class="section-title">消息统计</h4>
            <el-row :gutter="20">
              <el-col :span="8">
                <div class="stats-card">
                  <div class="title">总消息数量</div>
                  <div class="value">{{ getQueueTotal('messages') }}</div>
                </div>
              </el-col>
              
              <el-col :span="8">
                <div class="stats-card">
                  <div class="title">准备就绪</div>
                  <div class="value">{{ getQueueTotal('messages_ready') }}</div>
                </div>
              </el-col>
              
              <el-col :span="8">
                <div class="stats-card">
                  <div class="title">未确认</div>
                  <div class="value">{{ getQueueTotal('messages_unacknowledged') }}</div>
                </div>
              </el-col>
            </el-row>
            
            <!-- 消息频率统计 -->
            <h4 class="section-title">消息频率（条/秒）</h4>
            <el-row :gutter="20">
              <el-col :span="8">
                <div class="stats-card">
                  <div class="title">发布</div>
                  <div class="value">{{ getMessageRate('publish') }}</div>
                </div>
              </el-col>
              
              <el-col :span="8">
                <div class="stats-card">
                  <div class="title">消费</div>
                  <div class="value">{{ getMessageRate('deliver') }}</div>
                </div>
              </el-col>
              
              <el-col :span="8">
                <div class="stats-card">
                  <div class="title">确认</div>
                  <div class="value">{{ getMessageRate('ack') }}</div>
                </div>
              </el-col>
            </el-row>
            
            <!-- 图表将在v2版本实现 -->
          </div>
          
          <div v-else class="no-data">
            <el-empty description="暂无数据"></el-empty>
          </div>
        </template>
      </el-skeleton>
    </el-card>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import api from '../api'
import { ElMessage } from 'element-plus'

export default {
  name: 'OverviewView',
  setup() {
    const overview = ref(null)
    const loading = ref(true)
    
    // 获取系统概览数据
    const fetchOverview = async () => {
      try {
        loading.value = true
        const response = await api.getOverview()
        if (response.success) {
          overview.value = response.data
        } else {
          ElMessage.warning(response.message || '获取系统概览失败')
        }
      } catch (error) {
        console.error('获取系统概览异常:', error)
        ElMessage.error('获取系统概览失败，请检查网络连接')
      } finally {
        loading.value = false
      }
    }
    
    // 刷新数据
    const refreshData = () => {
      fetchOverview()
    }
    
    // 获取对象统计数据
    const getObjectTotal = (key) => {
      if (!overview.value || !overview.value.object_totals) {
        return 0
      }
      return overview.value.object_totals[key] || 0
    }
    
    // 获取队列统计数据
    const getQueueTotal = (key) => {
      if (!overview.value || !overview.value.queue_totals) {
        return 0
      }
      return overview.value.queue_totals[key] || 0
    }
    
    // 获取消息频率数据
    const getMessageRate = (key) => {
      if (!overview.value || !overview.value.message_stats) {
        return 0
      }
      const rate = overview.value.message_stats[`${key}_details`]?.rate || 0
      return rate.toFixed(2)
    }
    
    // 页面加载时获取数据
    onMounted(() => {
      fetchOverview()
    })
    
    return {
      overview,
      loading,
      refreshData,
      getObjectTotal,
      getQueueTotal,
      getMessageRate
    }
  }
}
</script>

<style scoped>
.overview-container {
  padding: 20px 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-header h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 500;
}

.section-title {
  margin: 25px 0 15px;
  padding-left: 10px;
  border-left: 3px solid #409EFF;
  font-size: 16px;
}

.status-card, .stats-card {
  background-color: #f9f9f9;
  border-radius: 4px;
  padding: 15px;
  text-align: center;
  height: 100px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  margin-bottom: 20px;
}

.title {
  font-size: 14px;
  color: #909399;
  margin-bottom: 10px;
}

.value {
  font-size: 24px;
  font-weight: 500;
  color: #303133;
}

.success {
  color: #67C23A;
}

.danger {
  color: #F56C6C;
}

.no-data {
  padding: 40px 0;
}
</style> 