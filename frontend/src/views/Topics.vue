<template>
  <div class="topics-container">
    <el-card shadow="never" class="topics-card">
      <template #header>
        <div class="card-header">
          <h3>主题管理</h3>
          <div class="header-actions">
            <el-radio-group v-model="topicType" style="margin-right: 15px;">
              <el-radio-button label="reply">回复主题</el-radio-button>
              <el-radio-button label="task">任务主题</el-radio-button>
            </el-radio-group>
            <el-button type="primary" @click="showAddTopicDialog">创建主题</el-button>
          </div>
        </div>
      </template>
      
      <!-- 主题列表 -->
      <el-table
        v-loading="isLoading"
        :data="topics"
        border
        style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="主题名称" width="180" />
        <el-table-column prop="topic_path" label="主题路径" show-overflow-tooltip>
          <template #default="scope">
            <el-tooltip :content="scope.row.topic_path" placement="top">
              <div>{{ scope.row.topic_path }}</div>
            </el-tooltip>
          </template>
        </el-table-column>
        <el-table-column label="租户ID" width="120">
          <template #default="scope">
            {{ parseTopicPath(scope.row.topic_path).tenantId }}
          </template>
        </el-table-column>
        <el-table-column label="代理ID" width="120">
          <template #default="scope">
            {{ parseTopicPath(scope.row.topic_path).agentId }}
          </template>
        </el-table-column>
        <el-table-column label="终端ID" width="120">
          <template #default="scope">
            {{ parseTopicPath(scope.row.topic_path).terminalId }}
          </template>
        </el-table-column>
        <el-table-column label="路径类型" width="100">
          <template #default="scope">
            {{ parseTopicPath(scope.row.topic_path).pathType }}
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" show-overflow-tooltip />
        <el-table-column prop="created_at" label="创建时间" width="160">
          <template #default="scope">
            {{ formatTime(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="250">
          <template #default="scope">
            <el-button 
              size="small" 
              @click="navigateToMessages(scope.row)"
            >
              消息
            </el-button>
            <el-button 
              size="small" 
              type="primary"
              plain
              @click="editTopic(scope.row)"
            >
              编辑
            </el-button>
            <el-button 
              size="small" 
              type="danger"
              plain
              @click="showDeleteConfirm(scope.row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 空数据展示 -->
      <template v-if="topics.length === 0 && !isLoading">
        <el-empty description="暂无主题配置" />
      </template>
      
      <!-- 添加/编辑主题对话框 -->
      <el-dialog
        v-model="dialogVisible"
        :title="isEdit ? '编辑主题' : '创建主题'"
        width="500px"
      >
        <el-form
          :model="topicForm"
          :rules="formRules"
          ref="topicFormRef"
          label-width="100px"
        >
          <el-form-item label="主题名称" prop="name">
            <el-input v-model="topicForm.name" placeholder="请输入主题名称" />
          </el-form-item>
          
          <el-form-item label="主题类型">
            <el-radio-group v-model="topicType">
              <el-radio label="reply">回复主题</el-radio>
              <el-radio label="task">任务主题</el-radio>
            </el-radio-group>
          </el-form-item>
          
          <el-form-item label="租户ID" prop="tenantId">
            <el-input v-model="topicForm.tenantId" placeholder="请输入租户ID" />
          </el-form-item>
          
          <el-form-item label="代理ID" prop="agentId">
            <el-input v-model="topicForm.agentId" placeholder="请输入代理ID" />
          </el-form-item>
          
          <el-form-item label="终端ID" prop="terminalId">
            <el-input v-model="topicForm.terminalId" placeholder="请输入终端ID" />
          </el-form-item>
          
          <el-form-item v-if="topicType === 'reply'" label="路径类型" prop="pathType">
            <el-input v-model="topicForm.pathType" placeholder="默认为status">
              <template #prepend>/</template>
            </el-input>
          </el-form-item>
          
          <el-form-item label="完整路径">
            <el-input 
              v-model="fullTopicPath" 
              disabled 
              type="textarea" 
              :autosize="{ minRows: 2, maxRows: 3 }"
            />
          </el-form-item>
          
          <el-form-item label="描述" prop="description">
            <el-input 
              v-model="topicForm.description" 
              type="textarea" 
              :rows="3"
              placeholder="请输入主题描述"
            />
          </el-form-item>
          
          <el-form-item label="QoS" prop="qos">
            <el-select v-model="topicForm.qos" placeholder="选择服务质量等级">
              <el-option :value="0" label="QoS 0 - 最多一次" />
              <el-option :value="1" label="QoS 1 - 至少一次" />
              <el-option :value="2" label="QoS 2 - 只有一次" />
            </el-select>
          </el-form-item>
          
          <el-form-item label="是否保留">
            <el-tooltip
              content="启用MQTT保留消息功能。当设置为保留消息时，服务器会保存该消息的最新值，新订阅者连接后立即收到最后发布的消息。适用于状态信息、配置等需要立即获取最新值的场景。"
              placement="top"
              effect="light"
              :show-after="300"
            >
              <div style="display: flex; align-items: center;">
                <el-switch v-model="topicForm.retain" />
                <el-icon style="margin-left: 5px; color: #909399;"><el-icon-question-filled /></el-icon>
              </div>
            </el-tooltip>
          </el-form-item>
        </el-form>
        
        <template #footer>
          <span class="dialog-footer">
            <el-button @click="cancelEdit">取消</el-button>
            <el-button type="primary" @click="saveTopic" :loading="saving">
              保存
            </el-button>
          </span>
        </template>
      </el-dialog>
      
      <!-- 删除确认对话框 -->
      <el-dialog
        v-model="deleteConfirmVisible"
        title="删除确认"
        width="400px"
      >
        <p>确定要删除主题"{{ topicToDelete?.name }}"吗？</p>
        <p class="delete-warning">此操作将永久删除该主题，无法恢复！</p>
        
        <template #footer>
          <span class="dialog-footer">
            <el-button @click="deleteConfirmVisible = false">取消</el-button>
            <el-button type="danger" @click="deleteTopic" :loading="deleting">
              确定删除
            </el-button>
          </span>
        </template>
      </el-dialog>
    </el-card>
  </div>
</template>

<script>
import { ref, onMounted, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useTopicStore } from '../store'

export default {
  name: 'TopicsView',
  setup() {
    const router = useRouter()
    const topicStore = useTopicStore()
    const topicFormRef = ref(null)
    
    const topics = ref([])
    const isLoading = ref(false)
    const saving = ref(false)
    const deleting = ref(false)
    
    // 主题类型（reply或task）
    const topicType = ref('reply')
    
    // 对话框控制
    const dialogVisible = ref(false)
    const deleteConfirmVisible = ref(false)
    const isEdit = ref(false)
    const topicToDelete = ref(null)
    
    // 表单数据
    const topicForm = ref({
      id: '',
      name: '',
      tenantId: '',
      agentId: '',
      terminalId: '',
      pathType: 'status',
      topic_path: '', // 隐藏字段，用于存储完整路径
      description: '',
      qos: 0,
      retain: false
    })
    
    // 计算完整路径
    const fullTopicPath = computed(() => {
      const { tenantId, agentId, terminalId, pathType } = topicForm.value
      const path = pathType || 'status'
      
      // 根据选择的主题类型构建不同的路径
      if (topicType.value === 'task') {
        return `/msg/task/${tenantId}/+/${agentId}/${terminalId}`
      } else {
        // 默认为reply类型
        return `/msg/reply/terminal/${tenantId}/+/${agentId}/${terminalId}/${path}`
      }
    })
    
    // 更新隐藏的topic_path字段
    watch(fullTopicPath, (newPath) => {
      topicForm.value.topic_path = newPath
    })
    
    // 表单验证规则
    const formRules = {
      name: [
        { required: true, message: '请输入主题名称', trigger: 'blur' },
        { min: 2, max: 50, message: '长度在 2 到 50 个字符', trigger: 'blur' }
      ],
      tenantId: [
        { required: true, message: '请输入租户ID', trigger: 'blur' }
      ],
      agentId: [
        { required: true, message: '请输入代理ID', trigger: 'blur' }
      ],
      terminalId: [
        { required: true, message: '请输入终端ID', trigger: 'blur' }
      ]
    }
    
    // 获取主题列表
    const fetchTopics = async () => {
      try {
        isLoading.value = true
        await topicStore.loadTopics()
        topics.value = topicStore.topics
      } catch (error) {
        console.error('获取主题列表异常:', error)
        ElMessage.error('获取主题列表失败')
      } finally {
        isLoading.value = false
      }
    }
    
    // 显示添加主题对话框
    const showAddTopicDialog = () => {
      isEdit.value = false
      resetForm()
      dialogVisible.value = true
    }
    
    // 编辑主题
    const editTopic = (topic) => {
      isEdit.value = true
      
      // 尝试从主题路径解析组件部分
      const pathComponents = parseTopicPath(topic.topic_path)
      
      // 根据路径识别主题类型
      if (topic.topic_path && topic.topic_path.startsWith('/msg/task/')) {
        topicType.value = 'task'
      } else {
        topicType.value = 'reply'
      }
      
      topicForm.value = {
        id: topic.id,
        name: topic.name || '',
        tenantId: pathComponents.tenantId || '',
        agentId: pathComponents.agentId || '',
        terminalId: pathComponents.terminalId || '',
        pathType: pathComponents.pathType || 'status',
        topic_path: topic.topic_path || '',
        description: topic.description || '',
        qos: topic.qos !== undefined ? topic.qos : 0,
        retain: topic.retain || false
      }
      
      dialogVisible.value = true
    }
    
    // 解析主题路径
    const parseTopicPath = (path) => {
      const result = {
        tenantId: '',
        agentId: '',
        terminalId: '',
        pathType: 'status'
      }
      
      if (!path) return result
      
      // 尝试匹配回复主题路径: /msg/reply/terminal/:tenantId/+/:agentId/:terminalId/:pathType
      const replyRegex = /^\/msg\/reply\/terminal\/([^/]+)\/\+\/([^/]+)\/([^/]+)\/([^/]*)$/
      const replyMatch = path.match(replyRegex)
      
      if (replyMatch) {
        result.tenantId = replyMatch[1]
        result.agentId = replyMatch[2]
        result.terminalId = replyMatch[3]
        result.pathType = replyMatch[4] || 'status'
        return result
      }
      
      // 尝试匹配任务主题路径: /msg/task/:tenantId/+/:agentId/:terminalId
      const taskRegex = /^\/msg\/task\/([^/]+)\/\+\/([^/]+)\/([^/]+)$/
      const taskMatch = path.match(taskRegex)
      
      if (taskMatch) {
        result.tenantId = taskMatch[1]
        result.agentId = taskMatch[2]
        result.terminalId = taskMatch[3]
        result.pathType = 'task' // 对于任务主题，设置特殊的pathType
        return result
      }
      
      return result
    }
    
    // 导航到消息页面
    const navigateToMessages = (topic) => {
      router.push({
        name: 'TopicMessages',
        params: { id: topic.id }
      })
    }
    
    // 保存主题
    const saveTopic = async () => {
      if (!topicFormRef.value) return
      
      await topicFormRef.value.validate(async (valid) => {
        if (!valid) return
        
        try {
          saving.value = true
          
          // 如果是任务主题类型，确保设置正确的pathType
          if (topicType.value === 'task') {
            topicForm.value.pathType = 'task'
          }
          
          // 准备主题数据 - 使用计算出的完整路径
          const topicData = {
            ...topicForm.value,
            topic_path: fullTopicPath.value
          }
          
          // 保存到存储
          if (isEdit.value) {
            await topicStore.updateTopic(topicData.id, topicData)
            ElMessage.success('主题已更新')
          } else {
            await topicStore.createTopic(topicData)
            ElMessage.success('主题已创建')
          }
          
          // 刷新列表
          fetchTopics()
          dialogVisible.value = false
        } catch (error) {
          console.error('保存主题异常:', error)
          
          // 处理主题已存在的情况
          if (error.message && (
            error.message.includes('已存在') || 
            error.message.includes('exist') ||
            error.message.includes('duplicate')
          )) {
            ElMessage({
              type: 'warning',
              message: '主题名称或路径已存在，请修改后重试'
            })
          } else {
            ElMessage.error(error.message || '保存主题失败')
          }
        } finally {
          saving.value = false
        }
      })
    }
    
    // 显示删除确认
    const showDeleteConfirm = (topic) => {
      topicToDelete.value = topic
      deleteConfirmVisible.value = true
    }
    
    // 删除主题
    const deleteTopic = async () => {
      if (!topicToDelete.value) return
      
      try {
        deleting.value = true
        
        // 删除主题
        await topicStore.deleteTopic(topicToDelete.value.id)
        ElMessage.success('主题已删除')
        
        // 刷新列表
        fetchTopics()
        deleteConfirmVisible.value = false
      } catch (error) {
        console.error('删除主题异常:', error)
        ElMessage.error(error.message || '删除主题失败')
      } finally {
        deleting.value = false
      }
    }
    
    // 取消编辑
    const cancelEdit = () => {
      dialogVisible.value = false
      resetForm()
    }
    
    // 重置表单
    const resetForm = () => {
      // 主题类型不重置，使用当前选择的类型
      
      topicForm.value = {
        id: '',
        name: '',
        tenantId: '',
        agentId: '',
        terminalId: '',
        pathType: topicType.value === 'task' ? 'task' : 'status',
        topic_path: '',
        description: '',
        qos: 0,
        retain: false
      }
      
      if (topicFormRef.value) {
        topicFormRef.value.resetFields()
      }
    }
    
    // 格式化时间
    const formatTime = (timestamp) => {
      if (!timestamp) return '-'
      const date = new Date(timestamp)
      return date.toLocaleString()
    }
    
    // 页面加载时获取数据
    onMounted(() => {
      fetchTopics()
    })
    
    return {
      topics,
      isLoading,
      saving,
      deleting,
      dialogVisible,
      deleteConfirmVisible,
      isEdit,
      topicForm,
      topicFormRef,
      formRules,
      topicToDelete,
      fullTopicPath,
      fetchTopics,
      showAddTopicDialog,
      editTopic,
      navigateToMessages,
      saveTopic,
      showDeleteConfirm,
      deleteTopic,
      cancelEdit,
      formatTime,
      parseTopicPath,
      topicType
    }
  }
}
</script>

<style scoped>
.topics-container {
  padding: 20px 0;
}

.topics-card {
  margin-bottom: 20px;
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

.delete-warning {
  color: #f56c6c;
  font-weight: bold;
}
</style> 