<template>
  <div class="queues-container">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <h3>队列管理</h3>
          <el-button type="primary" @click="showCreateDialog">创建队列</el-button>
        </div>
      </template>
      
      <!-- 数据表格 -->
      <el-table
        v-loading="loading"
        :data="queues"
        border
        style="width: 100%"
      >
        <el-table-column prop="name" label="队列名称" min-width="180" />
        <el-table-column prop="vhost" label="虚拟主机" width="120" />
        <el-table-column label="类型" width="100">
          <template #default="scope">
            {{ scope.row.durable ? '持久化' : '临时' }}
          </template>
        </el-table-column>
        <el-table-column label="自动删除" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.auto_delete ? 'warning' : 'success'">
              {{ scope.row.auto_delete ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="消息统计" width="300">
          <template #default="scope">
            <div class="message-stats">
              <div class="stat-item">
                <span class="stat-label">总数:</span>
                <span class="stat-value">{{ scope.row.messages }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">就绪:</span>
                <span class="stat-value">{{ scope.row.messages_ready }}</span>
              </div>
              <div class="stat-item">
                <span class="stat-label">未确认:</span>
                <span class="stat-value">{{ scope.row.messages_unacknowledged }}</span>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="消费者" width="100">
          <template #default="scope">
            <el-tag type="info">{{ scope.row.consumers }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="scope">
            <el-button-group>
              <el-button size="small" @click="viewMessages(scope.row)">
                查看消息
              </el-button>
              <el-button size="small" type="danger" @click="confirmDelete(scope.row)">
                删除
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 空数据展示 -->
      <template v-if="queues.length === 0 && !loading">
        <el-empty description="暂无队列数据" />
      </template>
    </el-card>
    
    <!-- 创建队列对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      title="创建队列"
      width="500px"
    >
      <el-form 
        :model="queueForm" 
        :rules="queueRules" 
        ref="queueFormRef" 
        label-width="100px"
      >
        <el-form-item label="队列名称" prop="name">
          <el-input v-model="queueForm.name" placeholder="请输入队列名称" />
        </el-form-item>
        <el-form-item label="虚拟主机" prop="vhost">
          <el-input v-model="queueForm.vhost" placeholder="虚拟主机路径，默认为 /" />
        </el-form-item>
        <el-form-item label="持久化" prop="durable">
          <el-switch v-model="queueForm.durable" />
        </el-form-item>
        <el-form-item label="自动删除" prop="auto_delete">
          <el-switch v-model="queueForm.auto_delete" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="createDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="createQueue" :loading="submitting">创建</el-button>
        </div>
      </template>
    </el-dialog>
    
    <!-- 删除确认对话框 -->
    <el-dialog
      v-model="deleteDialogVisible"
      title="删除队列"
      width="400px"
    >
      <div class="delete-confirm">
        <p>确定要删除队列 <span class="highlight">{{ queueToDelete?.name }}</span> 吗？</p>
        <p class="warning">警告：此操作将永久删除队列及其中的所有消息，且不可恢复！</p>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="deleteDialogVisible = false">取消</el-button>
          <el-button type="danger" @click="deleteQueue" :loading="submitting">确认删除</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'

export default {
  name: 'QueuesView',
  setup() {
    const router = useRouter()
    const loading = ref(false)
    const submitting = ref(false)
    const queues = ref([])
    
    // 表单相关
    const queueFormRef = ref(null)
    const createDialogVisible = ref(false)
    const queueForm = ref({
      name: '',
      vhost: '/',
      durable: true,
      auto_delete: false,
      arguments: {}
    })
    
    const queueRules = {
      name: [
        { required: true, message: '请输入队列名称', trigger: 'blur' },
        { pattern: /^[a-zA-Z0-9_.-]+$/, message: '队列名称只能包含字母、数字、下划线、点和横杠', trigger: 'blur' }
      ],
      vhost: [
        { required: true, message: '请输入虚拟主机', trigger: 'blur' }
      ]
    }
    
    // 删除相关
    const deleteDialogVisible = ref(false)
    const queueToDelete = ref(null)
    
    // 获取队列列表
    const fetchQueues = async () => {
      try {
        loading.value = true
        const response = await api.getQueues()
        if (response.success) {
          queues.value = response.data
        } else {
          ElMessage.warning(response.message || '获取队列列表失败')
        }
      } catch (error) {
        console.error('获取队列列表异常:', error)
        ElMessage.error('获取队列列表失败，请检查网络连接')
      } finally {
        loading.value = false
      }
    }
    
    // 显示创建队列对话框
    const showCreateDialog = () => {
      queueForm.value = {
        name: '',
        vhost: '/',
        durable: true,
        auto_delete: false,
        arguments: {}
      }
      createDialogVisible.value = true
    }
    
    // 创建队列
    const createQueue = async () => {
      if (!queueFormRef.value) return
      
      await queueFormRef.value.validate(async (valid) => {
        if (!valid) return
        
        try {
          submitting.value = true
          const response = await api.createQueue(queueForm.value)
          if (response.success) {
            ElMessage.success('队列创建成功')
            createDialogVisible.value = false
            fetchQueues()
          } else {
            ElMessage.error(response.message || '创建队列失败')
          }
        } catch (error) {
          console.error('创建队列异常:', error)
          ElMessage.error(error.message || '创建队列失败，请稍后再试')
        } finally {
          submitting.value = false
        }
      })
    }
    
    // 确认删除
    const confirmDelete = (queue) => {
      queueToDelete.value = queue
      deleteDialogVisible.value = true
    }
    
    // 删除队列
    const deleteQueue = async () => {
      if (!queueToDelete.value) return
      
      try {
        submitting.value = true
        const response = await api.deleteQueue(queueToDelete.value.name, queueToDelete.value.vhost)
        if (response.success) {
          ElMessage.success('队列删除成功')
          deleteDialogVisible.value = false
          fetchQueues()
        } else {
          ElMessage.error(response.message || '删除队列失败')
        }
      } catch (error) {
        console.error('删除队列异常:', error)
        ElMessage.error(error.message || '删除队列失败，请稍后再试')
      } finally {
        submitting.value = false
      }
    }
    
    // 查看队列消息
    const viewMessages = (queue) => {
      router.push({
        name: 'Messages',
        query: { queue: queue.name, vhost: queue.vhost }
      })
    }
    
    // 页面加载时获取数据
    onMounted(() => {
      fetchQueues()
    })
    
    return {
      queues,
      loading,
      submitting,
      queueFormRef,
      queueForm,
      queueRules,
      createDialogVisible,
      deleteDialogVisible,
      queueToDelete,
      showCreateDialog,
      createQueue,
      confirmDelete,
      deleteQueue,
      viewMessages
    }
  }
}
</script>

<style scoped>
.queues-container {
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

.message-stats {
  display: flex;
  justify-content: space-between;
}

.stat-item {
  text-align: center;
  flex: 1;
}

.stat-label {
  color: #909399;
  font-size: 12px;
  margin-right: 5px;
}

.stat-value {
  font-weight: bold;
}

.delete-confirm {
  text-align: center;
  padding: 10px 0;
}

.delete-confirm .highlight {
  font-weight: bold;
  color: #f56c6c;
}

.delete-confirm .warning {
  font-size: 12px;
  color: #f56c6c;
  margin-top: 10px;
}

.dialog-footer {
  text-align: right;
}
</style> 