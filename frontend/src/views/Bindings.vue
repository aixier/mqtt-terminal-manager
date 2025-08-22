<template>
  <div class="bindings-container">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <h3>绑定关系</h3>
          <el-button type="primary" @click="showCreateDialog">创建绑定</el-button>
        </div>
      </template>
      
      <!-- 筛选条件 -->
      <div class="filter-container">
        <el-form :inline="true" :model="filterForm" class="filter-form">
          <el-form-item label="来源交换机">
            <el-input v-model="filterForm.source" placeholder="筛选来源交换机" clearable />
          </el-form-item>
          <el-form-item label="目标队列/交换机">
            <el-input v-model="filterForm.destination" placeholder="筛选目标队列/交换机" clearable />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="handleFilter">筛选</el-button>
            <el-button @click="resetFilter">重置</el-button>
          </el-form-item>
        </el-form>
      </div>
      
      <!-- 数据表格 -->
      <el-table
        v-loading="loading"
        :data="filteredBindings"
        border
        style="width: 100%"
      >
        <el-table-column prop="source" label="来源交换机" min-width="120" />
        <el-table-column prop="destination_type" label="目标类型" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.destination_type === 'queue' ? 'success' : 'warning'">
              {{ scope.row.destination_type === 'queue' ? '队列' : '交换机' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="destination" label="目标队列/交换机" min-width="120" />
        <el-table-column prop="routing_key" label="路由键" min-width="150" />
        <el-table-column label="参数" min-width="120">
          <template #default="scope">
            <div v-if="Object.keys(scope.row.arguments || {}).length === 0">
              <span class="no-args">无参数</span>
            </div>
            <div v-else>
              <el-popover
                placement="top"
                width="300"
                trigger="hover"
                :content="formatArguments(scope.row.arguments)"
              >
                <template #reference>
                  <el-tag type="info">查看参数</el-tag>
                </template>
              </el-popover>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="scope">
            <el-button
              size="small"
              type="danger"
              @click="confirmDelete(scope.row)"
            >
              解绑
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 空数据展示 -->
      <template v-if="filteredBindings.length === 0 && !loading">
        <el-empty description="暂无绑定关系数据" />
      </template>
    </el-card>
    
    <!-- 创建绑定对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      title="创建绑定关系"
      width="500px"
    >
      <el-form 
        :model="bindingForm" 
        :rules="bindingRules" 
        ref="bindingFormRef" 
        label-width="100px"
      >
        <el-form-item label="来源交换机" prop="source">
          <el-select 
            v-model="bindingForm.source" 
            placeholder="请选择来源交换机" 
            filterable 
            style="width: 100%"
          >
            <el-option 
              v-for="exchange in exchanges" 
              :key="exchange.name" 
              :label="exchange.name" 
              :value="exchange.name" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="目标类型" prop="destination_type">
          <el-radio-group v-model="bindingForm.destination_type">
            <el-radio label="queue">队列</el-radio>
            <el-radio label="exchange">交换机</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="目标" prop="destination">
          <el-select 
            v-model="bindingForm.destination" 
            placeholder="请选择目标队列/交换机" 
            filterable 
            style="width: 100%"
          >
            <el-option 
              v-for="dest in destinationOptions" 
              :key="dest.name" 
              :label="dest.name" 
              :value="dest.name" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="路由键" prop="routing_key">
          <el-input v-model="bindingForm.routing_key" placeholder="路由键，留空则使用空字符串" />
        </el-form-item>
        <el-form-item label="虚拟主机" prop="vhost">
          <el-input v-model="bindingForm.vhost" placeholder="虚拟主机路径，默认为 /" />
        </el-form-item>
      </el-form>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="createDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="createBinding" :loading="submitting">创建</el-button>
        </div>
      </template>
    </el-dialog>
    
    <!-- 删除确认对话框 -->
    <el-dialog
      v-model="deleteDialogVisible"
      title="解除绑定"
      width="400px"
    >
      <div class="delete-confirm">
        <p>确定要解除该绑定关系吗？</p>
        <div class="binding-detail">
          <p><strong>来源交换机：</strong>{{ bindingToDelete?.source }}</p>
          <p><strong>目标{{ bindingToDelete?.destination_type === 'queue' ? '队列' : '交换机' }}：</strong>{{ bindingToDelete?.destination }}</p>
          <p><strong>路由键：</strong>{{ bindingToDelete?.routing_key || '(空)' }}</p>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="deleteDialogVisible = false">取消</el-button>
          <el-button type="danger" @click="deleteBinding" :loading="submitting">确认解绑</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'

export default {
  name: 'BindingsView',
  setup() {
    const route = useRoute()
    const loading = ref(false)
    const submitting = ref(false)
    const bindings = ref([])
    
    // 表单相关
    const bindingFormRef = ref(null)
    const createDialogVisible = ref(false)
    const bindingForm = ref({
      source: '',
      destination_type: 'queue',
      destination: '',
      routing_key: '',
      vhost: '/',
      arguments: {}
    })
    
    // 删除相关
    const deleteDialogVisible = ref(false)
    const bindingToDelete = ref(null)
    
    // 筛选相关
    const filterForm = ref({
      source: '',
      destination: ''
    })
    
    // 下拉选项
    const exchanges = ref([])
    const queues = ref([])
    
    // 根据当前选择的目标类型计算目标选项
    const destinationOptions = computed(() => {
      return bindingForm.value.destination_type === 'queue' ? queues.value : exchanges.value
    })
    
    // 筛选绑定关系
    const filteredBindings = computed(() => {
      let result = bindings.value
      
      if (filterForm.value.source) {
        result = result.filter(binding => 
          binding.source.toLowerCase().includes(filterForm.value.source.toLowerCase())
        )
      }
      
      if (filterForm.value.destination) {
        result = result.filter(binding => 
          binding.destination.toLowerCase().includes(filterForm.value.destination.toLowerCase())
        )
      }
      
      return result
    })
    
    // 表单验证规则
    const bindingRules = {
      source: [
        { required: true, message: '请选择来源交换机', trigger: 'change' }
      ],
      destination_type: [
        { required: true, message: '请选择目标类型', trigger: 'change' }
      ],
      destination: [
        { required: true, message: '请选择目标队列/交换机', trigger: 'change' }
      ],
      vhost: [
        { required: true, message: '请输入虚拟主机', trigger: 'blur' }
      ]
    }
    
    // 获取绑定关系列表
    const fetchBindings = async () => {
      try {
        loading.value = true
        const response = await api.getBindings()
        if (response.success) {
          bindings.value = response.data
        } else {
          ElMessage.warning(response.message || '获取绑定关系列表失败')
        }
      } catch (error) {
        console.error('获取绑定关系列表异常:', error)
        ElMessage.error('获取绑定关系列表失败，请检查网络连接')
      } finally {
        loading.value = false
      }
    }
    
    // 获取交换机列表
    const fetchExchanges = async () => {
      try {
        const response = await api.getExchanges()
        if (response.success) {
          exchanges.value = response.data
        } else {
          ElMessage.warning(response.message || '获取交换机列表失败')
        }
      } catch (error) {
        console.error('获取交换机列表异常:', error)
      }
    }
    
    // 获取队列列表
    const fetchQueues = async () => {
      try {
        const response = await api.getQueues()
        if (response.success) {
          queues.value = response.data
        } else {
          ElMessage.warning(response.message || '获取队列列表失败')
        }
      } catch (error) {
        console.error('获取队列列表异常:', error)
      }
    }
    
    // 显示创建绑定对话框
    const showCreateDialog = () => {
      // 从路由参数中获取预设值
      const exchangeName = route.query.exchange
      const vhost = route.query.vhost || '/'
      
      bindingForm.value = {
        source: exchangeName || '',
        destination_type: 'queue',
        destination: '',
        routing_key: '',
        vhost: vhost,
        arguments: {}
      }
      
      createDialogVisible.value = true
    }
    
    // 创建绑定
    const createBinding = async () => {
      if (!bindingFormRef.value) return
      
      await bindingFormRef.value.validate(async (valid) => {
        if (!valid) return
        
        try {
          submitting.value = true
          const response = await api.createBinding(bindingForm.value)
          if (response.success) {
            ElMessage.success('绑定关系创建成功')
            createDialogVisible.value = false
            fetchBindings()
          } else {
            ElMessage.error(response.message || '创建绑定关系失败')
          }
        } catch (error) {
          console.error('创建绑定关系异常:', error)
          ElMessage.error(error.message || '创建绑定关系失败，请稍后再试')
        } finally {
          submitting.value = false
        }
      })
    }
    
    // 确认删除
    const confirmDelete = (binding) => {
      bindingToDelete.value = binding
      deleteDialogVisible.value = true
    }
    
    // 删除绑定
    const deleteBinding = async () => {
      if (!bindingToDelete.value) return
      
      try {
        submitting.value = true
        const response = await api.deleteBinding(
          bindingToDelete.value.source,
          bindingToDelete.value.destination,
          bindingToDelete.value.routing_key || '',
          bindingToDelete.value.vhost,
          bindingToDelete.value.destination_type
        )
        if (response.success) {
          ElMessage.success('绑定关系解除成功')
          deleteDialogVisible.value = false
          fetchBindings()
        } else {
          ElMessage.error(response.message || '解除绑定关系失败')
        }
      } catch (error) {
        console.error('解除绑定关系异常:', error)
        ElMessage.error(error.message || '解除绑定关系失败，请稍后再试')
      } finally {
        submitting.value = false
      }
    }
    
    // 格式化参数对象为字符串
    const formatArguments = (args) => {
      if (!args || Object.keys(args).length === 0) {
        return '无参数'
      }
      return JSON.stringify(args, null, 2)
    }
    
    // 筛选处理
    const handleFilter = () => {
      // 不需要额外操作，因为使用了计算属性
    }
    
    // 重置筛选条件
    const resetFilter = () => {
      filterForm.value = {
        source: '',
        destination: ''
      }
    }
    
    // 监听路由参数变化
    watch(() => route.query, (query) => {
      if (query.create === 'true' && query.exchange) {
        // 如果路由包含创建参数，自动打开创建对话框
        bindingForm.value.source = query.exchange
        bindingForm.value.vhost = query.vhost || '/'
        createDialogVisible.value = true
      }
    }, { immediate: true })
    
    // 页面加载时获取数据
    onMounted(() => {
      Promise.all([
        fetchBindings(),
        fetchExchanges(),
        fetchQueues()
      ])
    })
    
    return {
      bindings,
      filteredBindings,
      loading,
      submitting,
      exchanges,
      destinationOptions,
      bindingFormRef,
      bindingForm,
      bindingRules,
      createDialogVisible,
      deleteDialogVisible,
      bindingToDelete,
      filterForm,
      showCreateDialog,
      createBinding,
      confirmDelete,
      deleteBinding,
      formatArguments,
      handleFilter,
      resetFilter
    }
  }
}
</script>

<style scoped>
.bindings-container {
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

.filter-container {
  margin-bottom: 20px;
}

.filter-form {
  background-color: #f5f7fa;
  padding: 15px;
  border-radius: 4px;
}

.delete-confirm {
  text-align: center;
  padding: 10px 0;
}

.binding-detail {
  text-align: left;
  margin: 15px 0;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.no-args {
  color: #909399;
  font-style: italic;
}

.dialog-footer {
  text-align: right;
}
</style> 