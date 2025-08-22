<template>
  <div class="environment-container">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <h3>环境配置管理</h3>
          <div class="header-actions">
            <el-button type="primary" @click="showAddEnvironmentDialog">添加环境</el-button>
          </div>
        </div>
      </template>
      
      <!-- 环境列表 -->
      <el-table
        v-loading="loading"
        :data="environments"
        border
        style="width: 100%"
      >
        <el-table-column prop="name" label="环境名称" width="150" />
        <el-table-column prop="host" label="主机地址" width="180" />
        <el-table-column prop="port" label="端口" width="100" />
        <el-table-column prop="vhost" label="虚拟主机" width="120" />
        <el-table-column label="TLS/SSL" width="100">
          <template #default="scope">
            <el-tag :type="scope.row.ssl ? 'success' : 'info'">
              {{ scope.row.ssl ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="当前环境" width="100">
          <template #default="scope">
            <el-tag v-if="currentEnvironment && currentEnvironment.id === scope.row.id" type="success">
              当前
            </el-tag>
            <el-button 
              v-else 
              size="small" 
              type="primary" 
              plain
              @click="switchEnvironment(scope.row)"
            >
              切换
            </el-button>
          </template>
        </el-table-column>
        <el-table-column label="操作" fixed="right" width="200">
          <template #default="scope">
            <el-button 
              size="small" 
              type="primary"
              plain
              @click="editEnvironment(scope.row)"
            >
              编辑
            </el-button>
            <el-button 
              size="small" 
              type="danger"
              plain
              @click="showDeleteConfirm(scope.row)"
              :disabled="currentEnvironment && currentEnvironment.id === scope.row.id"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <!-- 空数据展示 -->
      <template v-if="environments.length === 0 && !loading">
        <el-empty description="暂无环境配置" />
      </template>
      
      <!-- 添加/编辑环境对话框 -->
      <el-dialog
        v-model="dialogVisible"
        :title="isEdit ? '编辑环境' : '添加环境'"
        width="500px"
      >
        <el-form
          :model="environmentForm"
          :rules="formRules"
          ref="environmentFormRef"
          label-width="100px"
        >
          <el-form-item label="环境名称" prop="name">
            <el-input v-model="environmentForm.name" placeholder="请输入环境名称" />
          </el-form-item>
          
          <el-form-item label="主机地址" prop="host">
            <el-input v-model="environmentForm.host" placeholder="请输入RabbitMQ主机地址" />
          </el-form-item>
          
          <el-form-item label="端口" prop="port">
            <el-input-number v-model="environmentForm.port" :min="1" :max="65535" style="width: 100%" />
          </el-form-item>
          
          <el-form-item label="虚拟主机" prop="vhost">
            <el-input v-model="environmentForm.vhost" placeholder="请输入虚拟主机名称" />
          </el-form-item>
          
          <el-form-item label="用户名" prop="username">
            <el-input v-model="environmentForm.username" placeholder="请输入用户名" />
          </el-form-item>
          
          <el-form-item label="密码" prop="password">
            <el-input
              v-model="environmentForm.password"
              type="password"
              placeholder="请输入密码"
              show-password
            />
          </el-form-item>
          
          <el-form-item label="TLS/SSL">
            <el-switch v-model="environmentForm.ssl" />
          </el-form-item>
          
          <el-form-item v-if="environmentForm.ssl" label="CA证书">
            <el-upload
              class="upload-field"
              action="#"
              :auto-upload="false"
              :on-change="handleCaFileChange"
              :limit="1"
            >
              <template #trigger>
                <el-button type="primary" plain>选择CA证书文件</el-button>
              </template>
              <template #tip>
                <div class="el-upload__tip">可选择PEM格式证书文件</div>
              </template>
            </el-upload>
          </el-form-item>
          
          <el-form-item v-if="environmentForm.ssl" label="忽略验证">
            <el-switch v-model="environmentForm.skipVerify" />
            <div class="form-tip">警告：跳过证书验证可能存在安全风险</div>
          </el-form-item>
        </el-form>
        
        <template #footer>
          <span class="dialog-footer">
            <el-button @click="cancelEdit">取消</el-button>
            <el-button type="primary" @click="saveEnvironment" :loading="saving">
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
        <p>确定要删除环境配置"{{ environmentToDelete?.name }}"吗？</p>
        <p class="delete-warning">此操作无法撤销！</p>
        
        <template #footer>
          <span class="dialog-footer">
            <el-button @click="deleteConfirmVisible = false">取消</el-button>
            <el-button type="danger" @click="deleteEnvironment" :loading="deleting">
              确定删除
            </el-button>
          </span>
        </template>
      </el-dialog>
    </el-card>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { v4 as uuidv4 } from 'uuid'
import api from '../api'
import { useEnvironmentStore } from '../store'

export default {
  name: 'EnvironmentView',
  setup() {
    const environmentStore = useEnvironmentStore()
    const environments = ref([])
    const currentEnvironment = ref(null)
    const loading = ref(false)
    const saving = ref(false)
    const deleting = ref(false)
    
    // 对话框控制
    const dialogVisible = ref(false)
    const deleteConfirmVisible = ref(false)
    const isEdit = ref(false)
    const environmentFormRef = ref(null)
    const environmentToDelete = ref(null)
    
    // 表单数据
    const environmentForm = ref({
      id: '',
      name: '',
      host: '',
      port: 15672,
      vhost: '/',
      username: '',
      password: '',
      ssl: false,
      caFile: null,
      skipVerify: false
    })
    
    // 表单验证规则
    const formRules = {
      name: [
        { required: true, message: '请输入环境名称', trigger: 'blur' },
        { min: 2, max: 20, message: '长度在 2 到 20 个字符', trigger: 'blur' }
      ],
      host: [
        { required: true, message: '请输入主机地址', trigger: 'blur' }
      ],
      port: [
        { required: true, message: '请输入端口号', trigger: 'blur' },
        { type: 'number', message: '端口必须是数字', trigger: 'blur' }
      ],
      vhost: [
        { required: true, message: '请输入虚拟主机', trigger: 'blur' }
      ],
      username: [
        { required: true, message: '请输入用户名', trigger: 'blur' }
      ],
      password: [
        { required: true, message: '请输入密码', trigger: 'blur' }
      ]
    }
    
    // 获取环境列表
    const fetchEnvironments = async () => {
      try {
        loading.value = true
        await environmentStore.loadEnvironments()
        environments.value = environmentStore.environments
        
        // 获取当前环境
        const current = environmentStore.currentEnvironment
        if (current) {
          currentEnvironment.value = current
        }
      } catch (error) {
        console.error('获取环境列表异常:', error)
        ElMessage.error('获取环境列表失败')
      } finally {
        loading.value = false
      }
    }
    
    // 显示添加环境对话框
    const showAddEnvironmentDialog = () => {
      isEdit.value = false
      resetForm()
      dialogVisible.value = true
    }
    
    // 编辑环境
    const editEnvironment = (env) => {
      isEdit.value = true
      
      // 复制环境数据到表单，添加默认值确保字段不为空
      environmentForm.value = {
        name: env.name || '',
        host: env.host || '',
        port: env.port || env.management_port || 15672,
        vhost: env.vhost || '/',
        username: env.username || '',
        password: env.password || '', // 使用本地存储的密码或空字符串
        ssl: env.ssl || false,
        caFile: env.caFile || null,
        skipVerify: env.skipVerify || false
      }
      
      dialogVisible.value = true
    }
    
    // 保存环境配置
    const saveEnvironment = async () => {
      if (!environmentFormRef.value) return
      
      await environmentFormRef.value.validate(async (valid) => {
        if (!valid) return
        
        try {
          saving.value = true
          
          // 准备环境数据
          const environmentData = {
            ...environmentForm.value
          }
          
          // 保存到存储
          if (isEdit.value) {
            await environmentStore.updateEnvironment(environmentData)
            ElMessage.success('环境配置已更新')
          } else {
            await environmentStore.addEnvironment(environmentData)
            ElMessage.success('环境配置已添加')
          }
          
          // 刷新环境列表
          fetchEnvironments()
          dialogVisible.value = false
        } catch (error) {
          console.error('保存环境配置异常:', error)
          ElMessage.error(error.message || '保存环境配置失败')
        } finally {
          saving.value = false
        }
      })
    }
    
    // 显示删除确认
    const showDeleteConfirm = (env) => {
      environmentToDelete.value = env
      deleteConfirmVisible.value = true
    }
    
    // 删除环境
    const deleteEnvironment = async () => {
      if (!environmentToDelete.value) return
      
      try {
        deleting.value = true
        
        // 删除环境
        await environmentStore.deleteEnvironment(environmentToDelete.value.name)
        ElMessage.success('环境配置已删除')
        
        // 刷新环境列表
        fetchEnvironments()
        deleteConfirmVisible.value = false
      } catch (error) {
        console.error('删除环境配置异常:', error)
        ElMessage.error(error.message || '删除环境配置失败')
      } finally {
        deleting.value = false
      }
    }
    
    // 切换环境
    const switchEnvironment = async (env) => {
      try {
        // 确认是否切换
        await ElMessageBox.confirm(
          `确定要切换到环境"${env.name}"吗？这将刷新当前页面。`,
          '切换环境',
          {
            confirmButtonText: '确定',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )
        
        // 切换环境
        await environmentStore.setCurrentEnvironment(env)
        
        // 提示成功
        ElMessage.success('环境已切换')
        
        // 刷新页面
        window.location.reload()
      } catch (error) {
        if (error !== 'cancel') {
          console.error('切换环境异常:', error)
          ElMessage.error(error.message || '切换环境失败')
        }
      }
    }
    
    // 取消编辑
    const cancelEdit = () => {
      dialogVisible.value = false
      resetForm()
    }
    
    // 重置表单
    const resetForm = () => {
      environmentForm.value = {
        id: '',
        name: '',
        host: '',
        port: 15672,
        vhost: '/',
        username: '',
        password: '',
        ssl: false,
        caFile: null,
        skipVerify: false
      }
      
      if (environmentFormRef.value) {
        environmentFormRef.value.resetFields()
      }
    }
    
    // 处理CA文件变更
    const handleCaFileChange = (file) => {
      if (file.raw) {
        const reader = new FileReader()
        reader.onload = (e) => {
          environmentForm.value.caFile = e.target.result
        }
        reader.readAsText(file.raw)
      }
    }
    
    // 页面加载时获取数据
    onMounted(() => {
      fetchEnvironments()
    })
    
    return {
      environments,
      currentEnvironment,
      loading,
      saving,
      deleting,
      dialogVisible,
      deleteConfirmVisible,
      isEdit,
      environmentForm,
      environmentFormRef,
      formRules,
      environmentToDelete,
      fetchEnvironments,
      showAddEnvironmentDialog,
      editEnvironment,
      saveEnvironment,
      showDeleteConfirm,
      deleteEnvironment,
      switchEnvironment,
      cancelEdit,
      handleCaFileChange
    }
  }
}
</script>

<style scoped>
.environment-container {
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

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}

.delete-warning {
  color: #f56c6c;
  font-weight: bold;
}

.upload-field {
  width: 100%;
}
</style>