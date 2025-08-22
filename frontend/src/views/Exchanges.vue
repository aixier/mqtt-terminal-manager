<template>
  <div class="exchanges-container">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <h3>交换机管理</h3>
          <el-button type="primary" @click="showCreateDialog">创建交换机</el-button>
        </div>
      </template>
      
      <!-- 数据表格 -->
      <el-table
        v-loading="loading"
        :data="exchanges"
        border
        style="width: 100%"
      >
        <el-table-column prop="name" label="交换机名称" min-width="180" />
        <el-table-column prop="vhost" label="虚拟主机" width="120" />
        <el-table-column prop="type" label="类型" width="120">
          <template #default="scope">
            <el-tag :type="getExchangeTypeTag(scope.row.type)">
              {{ scope.row.type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="持久化" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.durable ? 'success' : 'info'">
              {{ scope.row.durable ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="自动删除" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.auto_delete ? 'warning' : 'success'">
              {{ scope.row.auto_delete ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="内部" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.internal ? 'danger' : 'success'">
              {{ scope.row.internal ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="scope">
            <el-button-group v-if="!isDefaultExchange(scope.row.name)">
              <el-button size="small" @click="showBindingDialog(scope.row)">
                绑定
              </el-button>
              <el-button size="small" @click="viewBindings(scope.row)">
                查看绑定
              </el-button>
              <el-button size="small" type="danger" @click="confirmDelete(scope.row)">
                删除
              </el-button>
            </el-button-group>
            <span v-else>默认交换机不可操作</span>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 空数据展示 -->
      <template v-if="exchanges.length === 0 && !loading">
        <el-empty description="暂无交换机数据" />
      </template>
    </el-card>
    
    <!-- 创建交换机对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      title="创建交换机"
      width="500px"
    >
      <el-form 
        :model="exchangeForm" 
        :rules="exchangeRules" 
        ref="exchangeFormRef" 
        label-width="100px"
      >
        <el-form-item label="交换机名称" prop="name">
          <el-input v-model="exchangeForm.name" placeholder="请输入交换机名称" />
        </el-form-item>
        <el-form-item label="虚拟主机" prop="vhost">
          <el-input v-model="exchangeForm.vhost" placeholder="虚拟主机路径，默认为 /" />
        </el-form-item>
        <el-form-item label="类型" prop="type">
          <el-select v-model="exchangeForm.type" placeholder="请选择交换机类型" style="width: 100%">
            <el-option label="direct" value="direct" />
            <el-option label="fanout" value="fanout" />
            <el-option label="topic" value="topic" />
            <el-option label="headers" value="headers" />
          </el-select>
        </el-form-item>
        <el-form-item label="持久化" prop="durable">
          <el-switch v-model="exchangeForm.durable" />
        </el-form-item>
        <el-form-item label="自动删除" prop="auto_delete">
          <el-switch v-model="exchangeForm.auto_delete" />
        </el-form-item>
        <el-form-item label="内部" prop="internal">
          <el-switch v-model="exchangeForm.internal" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="createDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="createExchange" :loading="submitting">创建</el-button>
        </div>
      </template>
    </el-dialog>
    
    <!-- 删除确认对话框 -->
    <el-dialog
      v-model="deleteDialogVisible"
      title="删除交换机"
      width="400px"
    >
      <div class="delete-confirm">
        <p>确定要删除交换机 <span class="highlight">{{ exchangeToDelete?.name }}</span> 吗？</p>
        <p class="warning">警告：此操作将删除交换机及其所有绑定关系，且不可恢复！</p>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="deleteDialogVisible = false">取消</el-button>
          <el-button type="danger" @click="deleteExchange" :loading="submitting">确认删除</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

export default {
  name: 'ExchangesView',
  setup() {
    const router = useRouter()
    const loading = ref(false)
    const submitting = ref(false)
    const exchanges = ref([])
    
    // 表单相关
    const exchangeFormRef = ref(null)
    const createDialogVisible = ref(false)
    const exchangeForm = ref({
      name: '',
      vhost: '/',
      type: 'direct',
      durable: true,
      auto_delete: false,
      internal: false,
      arguments: {}
    })
    
    const exchangeRules = {
      name: [
        { required: true, message: '请输入交换机名称', trigger: 'blur' },
        { pattern: /^[a-zA-Z0-9_.-]+$/, message: '交换机名称只能包含字母、数字、下划线、点和横杠', trigger: 'blur' }
      ],
      vhost: [
        { required: true, message: '请输入虚拟主机', trigger: 'blur' }
      ],
      type: [
        { required: true, message: '请选择交换机类型', trigger: 'change' }
      ]
    }
    
    // 删除相关
    const deleteDialogVisible = ref(false)
    const exchangeToDelete = ref(null)
    
    // 获取交换机列表
    const fetchExchanges = async () => {
      try {
        loading.value = true
        const response = await api.getExchanges()
        if (response.success) {
          exchanges.value = response.data
        } else {
          ElMessage.warning(response.message || '获取交换机列表失败')
        }
      } catch (error) {
        console.error('获取交换机列表异常:', error)
        ElMessage.error('获取交换机列表失败，请检查网络连接')
      } finally {
        loading.value = false
      }
    }
    
    // 显示创建交换机对话框
    const showCreateDialog = () => {
      exchangeForm.value = {
        name: '',
        vhost: '/',
        type: 'direct',
        durable: true,
        auto_delete: false,
        internal: false,
        arguments: {}
      }
      createDialogVisible.value = true
    }
    
    // 创建交换机
    const createExchange = async () => {
      if (!exchangeFormRef.value) return
      
      await exchangeFormRef.value.validate(async (valid) => {
        if (!valid) return
        
        try {
          submitting.value = true
          const response = await api.createExchange(exchangeForm.value)
          if (response.success) {
            ElMessage.success('交换机创建成功')
            createDialogVisible.value = false
            fetchExchanges()
          } else {
            ElMessage.error(response.message || '创建交换机失败')
          }
        } catch (error) {
          console.error('创建交换机异常:', error)
          ElMessage.error(error.message || '创建交换机失败，请稍后再试')
        } finally {
          submitting.value = false
        }
      })
    }
    
    // 确认删除
    const confirmDelete = (exchange) => {
      exchangeToDelete.value = exchange
      deleteDialogVisible.value = true
    }
    
    // 删除交换机
    const deleteExchange = async () => {
      if (!exchangeToDelete.value) return
      
      try {
        submitting.value = true
        const response = await api.deleteExchange(exchangeToDelete.value.name, exchangeToDelete.value.vhost)
        if (response.success) {
          ElMessage.success('交换机删除成功')
          deleteDialogVisible.value = false
          fetchExchanges()
        } else {
          ElMessage.error(response.message || '删除交换机失败')
        }
      } catch (error) {
        console.error('删除交换机异常:', error)
        ElMessage.error(error.message || '删除交换机失败，请稍后再试')
      } finally {
        submitting.value = false
      }
    }
    
    // 查看绑定关系
    const viewBindings = (exchange) => {
      router.push({
        name: 'Bindings',
        query: { exchange: exchange.name, vhost: exchange.vhost }
      })
    }
    
    // 显示绑定对话框
    const showBindingDialog = (exchange) => {
      router.push({
        name: 'Bindings',
        query: { exchange: exchange.name, vhost: exchange.vhost, create: 'true' }
      })
    }
    
    // 判断是否为默认交换机
    const isDefaultExchange = (name) => {
      return ['', 'amq.direct', 'amq.fanout', 'amq.topic', 'amq.headers', 'amq.match'].includes(name)
    }
    
    // 获取交换机类型对应的标签类型
    const getExchangeTypeTag = (type) => {
      const typeMap = {
        'direct': 'success',
        'fanout': 'primary',
        'topic': 'warning',
        'headers': 'info'
      }
      return typeMap[type] || 'info'
    }
    
    // 页面加载时获取数据
    onMounted(() => {
      fetchExchanges()
    })
    
    return {
      exchanges,
      loading,
      submitting,
      exchangeFormRef,
      exchangeForm,
      exchangeRules,
      createDialogVisible,
      deleteDialogVisible,
      exchangeToDelete,
      showCreateDialog,
      createExchange,
      confirmDelete,
      deleteExchange,
      viewBindings,
      showBindingDialog,
      isDefaultExchange,
      getExchangeTypeTag
    }
  }
}
</script>

<style scoped>
.exchanges-container {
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