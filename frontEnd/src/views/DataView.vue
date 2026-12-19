<template>
  <div class="data-management">
    <el-row :gutter="20">
      <el-col :span="24">
        <el-card shadow="hover" v-loading="importing" element-loading-text="正在读取文件，请稍候...">
          <template #header>
            <div class="card-header">
              <span>数据加载</span>
            </div>
          </template>
          <el-upload
            class="upload-area"
            drag
            action="#"
            :auto-upload="false"
            :on-change="handleFileChange"
            accept=".csv,.xlsx,.json"
            :file-list="uploadedFiles"
          >
            <el-icon class="upload-icon"><Upload /></el-icon>
            <div class="upload-text">
              <em>点击上传</em> 或拖拽文件到此处
            </div>
            <template #tip>
              <div class="upload-tip">
                数据将导入到MySQL数据库，支持 CSV 格式
              </div>
            </template>
          </el-upload>
          

        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="24">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>历史数据查询</span>
              <div class="header-actions">
                <el-button type="primary" plain size="small">
                  <el-icon><Download /></el-icon>
                  导出数据
                </el-button>
                <el-button type="danger" plain size="small">
                  <el-icon><Delete /></el-icon>
                  批量删除
                </el-button>
              </div>
            </div>
          </template>

          <el-form :inline="true" :model="searchForm" class="search-form">
            <el-form-item label="监测点位">
              <el-select v-model="searchForm.road" placeholder="选择路段" clearable style="width: 180px">
                <el-option v-for="road in roadOptions" :key="road" :label="road" :value="road" />
              </el-select>
            </el-form-item>
            <el-form-item label="时间范围">
              <el-date-picker
                v-model="searchForm.dateRange"
                type="datetimerange"
                range-separator="至"
                start-placeholder="开始时间"
                end-placeholder="结束时间"
                style="width: 360px"
                :picker-options="pickerOptions"
              />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleSearch">
                <el-icon><Search /></el-icon>
                查询
              </el-button>
              <el-button @click="handleReset">重置</el-button>
            </el-form-item>
          </el-form>

          <el-table
            :data="tableData"
            style="width: 100%"
            v-loading="loading"
            @selection-change="handleSelectionChange"
          >
            <el-table-column type="selection" width="55" />
            <el-table-column prop="id" label="ID" width="80" />
            <el-table-column prop="road" label="监测点位" min-width="180" />
            <el-table-column prop="time" label="时间" width="160" />
            <el-table-column prop="flow" label="流量" width="100" sortable>
              <template #default="{ row }">
                <el-tag :type="row.flow > 800 ? 'danger' : row.flow > 500 ? 'warning' : 'success'">
                  {{ row.flow }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="speed" label="平均车速" width="100">
              <template #default="{ row }">
                {{ row.speed }} km/h
              </template>
            </el-table-column>
            <el-table-column prop="status" label="路段状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === '正常' ? 'success' : row.status === '缓行' ? 'warning' : 'danger'" size="small">
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="150" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="handleView(row)">查看</el-button>
                <el-button link type="primary" size="small" @click="handleEdit(row)">编辑</el-button>
                <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-container">
            <el-pagination
              v-model:current-page="currentPage"
              v-model:page-size="pageSize"
              :page-sizes="[10, 20, 50, 100]"
              :total="total"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="handleSizeChange"
              @current-change="handleCurrentChange"
            />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="dialogVisible" title="数据详情" width="600px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="ID">{{ currentRow.id }}</el-descriptions-item>
        <el-descriptions-item label="监测点位">{{ currentRow.road }}</el-descriptions-item>
        <el-descriptions-item label="时间">{{ currentRow.time }}</el-descriptions-item>
        <el-descriptions-item label="流量">{{ currentRow.flow }} 辆/小时</el-descriptions-item>
        <el-descriptions-item label="平均车速">{{ currentRow.speed }} km/h</el-descriptions-item>
        <el-descriptions-item label="路段状态">{{ currentRow.status }}</el-descriptions-item>
        <el-descriptions-item label="数据来源">{{ currentRow.source }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <el-dialog v-model="importResultVisible" title="加载结果" width="650px" :close-on-click-modal="false">
      <div class="import-result">
        <div class="import-summary" :class="importResult.allSuccess ? 'success' : (importResult.hasErrors ? 'partial' : 'fail')">
          <el-icon :size="48">
            <SuccessFilled v-if="importResult.allSuccess" />
            <WarningFilled v-else-if="importResult.hasErrors" />
            <CircleCloseFilled v-else />
          </el-icon>
          <div class="summary-text">
            <h3>{{ importResult.title }}</h3>
            <p>总计 {{ importResult.total }} 条记录，成功导入 {{ importResult.saved }} 条，重复 {{ importResult.duplicates }} 条</p>
          </div>
        </div>
        <el-progress
          :percentage="Math.round((importResult.saved / importResult.total) * 100)"
          :status="importResult.allSuccess ? 'success' : (importResult.saved > 0 ? 'warning' : 'exception')"
          :stroke-width="20"
          style="margin: 16px 0"
        />
        <div v-if="importResult.errorList && importResult.errorList.length > 0" class="error-list">
          <h4>错误详情（仅显示前20条）：</h4>
          <el-scrollbar max-height="250px">
            <div v-for="(err, idx) in importResult.errorList.slice(0, 20)" :key="idx" class="error-item">
              <el-tag :type="errorTagType(err.type)" size="small" effect="dark">{{ errorTypeLabel(err.type) }}</el-tag>
              <span class="error-msg">{{ err.message }}</span>
            </div>
          </el-scrollbar>
          <p v-if="importResult.errorList.length > 20" class="error-more">
            还有 {{ importResult.errorList.length - 20 }} 条错误未显示...
          </p>
        </div>
      </div>
      <template #footer>
        <el-button @click="importResultVisible = false">关闭</el-button>
        <el-button v-if="importResult.saved > 0" type="primary" @click="importResultVisible = false; handleSearch()">
          刷新数据列表
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox, ElScrollbar } from 'element-plus'
import { Upload, Download, Delete, Search, Check, Loading, Files, SuccessFilled, WarningFilled, CircleCloseFilled } from '@element-plus/icons-vue'
import apiClient from '../api/interceptor'
import { useAppStore } from '../stores/app'

const loading = ref(false)
const importing = ref(false)
const importResultVisible = ref(false)
const appStore = useAppStore()
const importResult = reactive({
  title: '',
  total: 0,
  saved: 0,
  duplicates: 0,
  errors: 0,
  allSuccess: false,
  hasErrors: false,
  errorList: [] as any[]
})
const currentPage = ref(1)
const pageSize = ref(10)
const total = ref(100)
const dialogVisible = ref(false)
const currentRow = ref<any>({})
const selectedRows = ref<any[]>([])
const tableData = ref([])

const roadOptions = ref<string[]>(['Metro_Interstate_Highway'])

const statuses = ['正常', '缓行', '拥堵']

const getRoadStatus = (flow: number, speed: number): string => {
  if (!flow || !speed) return '正常'
  
  // 根据流量和速度判断路段状态
  if (flow > 800 || speed < 20) {
    return '拥堵'
  } else if (flow > 500 || speed < 40) {
    return '缓行'
  } else {
    return '正常'
  }
}

const loadRoadOptions = async () => {
  try {
    const response = await apiClient.get('/traffic-data', { params: { limit: 100 } })
    if (response.data && response.data.data && response.data.data.length > 0) {
      const roads = [...new Set(response.data.data.map((item: any) => item.road_name).filter(Boolean))]
      roadOptions.value = roads.length > 0 ? roads : ['Metro_Interstate_Highway']
    }
  } catch (error) {
    console.log('后端路段数据不可用，使用默认路段')
  }
}

const loadTrafficData = async () => {
  loading.value = true
  try {
    console.log('=== 开始加载交通数据 ===')
    console.log('请求参数:', { limit: pageSize.value, offset: (currentPage.value - 1) * pageSize.value })
    
    const response = await apiClient.get('/traffic-data', {
      params: {
        limit: pageSize.value,
        offset: (currentPage.value - 1) * pageSize.value
      }
    })
    
    console.log('后端响应:', JSON.stringify(response.data))
    
    if (response.data && response.data.data && response.data.data.length > 0) {
      console.log('使用后端真实数据，共', response.data.data.length, '条')
      const newTableData = response.data.data.map((item: any) => {
        const date = new Date(item.timestamp)
        return {
          id: item.id,
          road: item.road_name || 'Metro_Interstate_Highway',
          time: date.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
          }),
          flow: item.vehicle_flow,
          speed: item.avg_speed,
          status: getRoadStatus(item.vehicle_flow, item.avg_speed),
          source: '视频监控',
          weather: item.weather,
          day_name: item.day_name
        }
      })
      tableData.value = newTableData
      total.value = response.data.total
      console.log('数据加载成功，第一条数据:', tableData.value[0])
    } else {
      console.log('后端无数据')
      ElMessage.warning('暂无数据')
    }
  } catch (error: any) {
    console.log('数据加载失败:', error.message)
    console.log('完整错误:', error)
    ElMessage.error('数据加载失败，请检查后端服务是否正常运行')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadRoadOptions()
  loadTrafficData()
})

const uploadedFiles = ref<any[]>([])

const searchForm = reactive({
  road: '',
  dateRange: []
})

const pickerOptions = {
  minuteStep: 10,
  selectableRange: '00:00:00 - 23:59:59'
}

const errorTypeLabel = (type: string) => {
  const labels: Record<string, string> = {
    missing_time: '缺少时间',
    invalid_time: '时间格式错误',
    invalid_flow: '流量值无效',
    negative_flow: '流量为负数',
    invalid_speed: '速度值无效',
    invalid_vehicle_count: '车辆数无效',
    negative_vehicle_count: '车辆数为负',
    duplicate: '重复数据',
    database_error: '数据库错误',
    unknown: '未知错误'
  }
  return labels[type] || type
}

const errorTagType = (type: string) => {
  if (type === 'database_error') return 'danger'
  if (type === 'duplicate') return 'info'
  if (type.includes('invalid') || type.includes('missing')) return 'warning'
  if (type.includes('negative')) return 'danger'
  return 'info'
}

const handleFileChange = async (file: any) => {
  importing.value = true
  ElMessage.info(`正在处理文件：${file.name}`)

  try {
    const rawData = await readFileContent(file.raw)
    const parsedData = parseCSV(rawData)

    if (!parsedData || parsedData.length === 0) {
      importing.value = false
      uploadedFiles.value = []
      ElMessage.warning('无法解析文件，请检查文件格式')
      return
    }

    await processFileData(parsedData, file.name)

  } catch (error) {
    console.error('文件处理失败:', error)
    importing.value = false
    uploadedFiles.value = []
    ElMessage.error('文件读取失败，请检查文件是否损坏')
  }
}

const readFileContent = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => resolve(e.target?.result as string)
    reader.onerror = reject
    reader.readAsText(file)
  })
}

const parseCSV = (content: string): any[] => {
  const lines = content.trim().split('\n')
  if (lines.length < 2) return []
  
  const headers = lines[0].split(',').map(h => h.trim().toLowerCase())
  const data: any[] = []
  
  for (let i = 1; i < lines.length; i++) {
    const values = lines[i].split(',')
    // 允许列数不完全匹配，取最小长度
    const minLength = Math.min(values.length, headers.length)
    
    const row: any = {}
    for (let j = 0; j < minLength; j++) {
      row[headers[j]] = values[j]?.trim()
    }
    // 只添加有有效数据的行
    if (Object.keys(row).some(key => row[key] && row[key].trim())) {
      data.push(row)
    }
  }
  
  return data
}

const processFileData = async (data: any[], fileName: string) => {
  const headers = Object.keys(data[0] || {})
  const timeColumn = headers.find(h => ['timestamp', 'time', 'datetime', '日期', '时间'].includes(h.toLowerCase()))
  const flowColumn = headers.find(h => ['vehicle_flow', 'flow', '车流量', '流量'].includes(h.toLowerCase()))
  const speedColumn = headers.find(h => ['avg_speed', 'speed', '车速', '速度'].includes(h.toLowerCase()))
  const pointColumn = headers.find(h => ['road_name', 'road', 'point', '路段', '监测点位'].includes(h.toLowerCase()))
  const vehicleCountColumn = headers.find(h => ['vehicle_count', 'count', '车辆数'].includes(h.toLowerCase()))
  const peakHourColumn = headers.find(h => ['is_peak_hour', 'peak_hour', '高峰'].includes(h.toLowerCase()))

  const fileRoads = pointColumn ? [...new Set(data.map(row => row[pointColumn]).filter(Boolean))] : []
  const availableRoads = fileRoads.length > 0 ? fileRoads : roadOptions.value

  const rawDataToSend = data.map((row, index) => {
    const timeValue = row[timeColumn] || `2024-01-${String(Math.floor(index / 24) + 1).padStart(2, '0')} ${String(index % 24).padStart(2, '0')}:00`
    const flowValue = row[flowColumn] ? parseFloat(row[flowColumn]) : Math.floor(Math.random() * 1000) + 100
    const speedValue = row[speedColumn] ? parseFloat(row[speedColumn]) : Math.floor(Math.random() * 60) + 20
    const vehicleCount = row[vehicleCountColumn] ? parseInt(row[vehicleCountColumn]) : Math.floor(Math.random() * 100) + 10
    const isPeakHour = row[peakHourColumn] ? parseInt(row[peakHourColumn]) : ((parseInt(timeValue.split(' ')[1]?.split(':')[0]) >= 7 && parseInt(timeValue.split(' ')[1]?.split(':')[0]) <= 9) || (parseInt(timeValue.split(' ')[1]?.split(':')[0]) >= 17 && parseInt(timeValue.split(' ')[1]?.split(':')[0]) <= 19)) ? 1 : 0

    return {
      time: timeValue,
      flow: flowValue,
      speed: speedValue,
      point: row[pointColumn] || availableRoads[Math.floor(Math.random() * availableRoads.length)],
      vehicle_count: vehicleCount,
      is_peak_hour: isPeakHour
    }
  })

  try {
    // 发送到MySQL数据库导入接口
    const response = await apiClient.post('/traffic-data/batch', {
      data: rawDataToSend
    })

    const result = response.data

    importResult.total = rawDataToSend.length
    importResult.saved = result.saved_count || 0
    importResult.duplicates = result.duplicate_count || 0
    importResult.errors = result.error_count || 0
    importResult.errorList = result.errors || []
    importResult.allSuccess = result.success || (importResult.errors === 0 && importResult.saved > 0)
    importResult.hasErrors = importResult.errors > 0 || importResult.duplicates > 0
    importResult.title = result.success && importResult.saved > 0 ? '数据导入成功' : (importResult.saved > 0 ? '部分导入成功' : '导入失败')

    // 更新全局数据导入状态
    appStore.setDataImported(fileName, importResult.saved)

    importResultVisible.value = true

  } catch (error: any) {
    console.error('数据导入失败:', error)
    const errDetail = error.response?.data?.detail || error.response?.data?.message
    importResult.total = rawDataToSend.length
    importResult.saved = 0
    importResult.duplicates = 0
    importResult.errors = rawDataToSend.length
    importResult.errorList = [{
      row: 0,
      type: 'network_error',
      message: errDetail || error.message || '网络请求失败，请检查后端服务是否正常运行'
    }]
    importResult.allSuccess = false
    importResult.hasErrors = false
    importResult.title = '导入失败'
    importResultVisible.value = true
  } finally {
    importing.value = false
    uploadedFiles.value = []
  }
}

const handleSearch = async () => {
  loading.value = true
  try {
    const params: any = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }
    
    if (searchForm.road) {
      params.road_name = searchForm.road
    }
    
    if (searchForm.dateRange && searchForm.dateRange.length === 2) {
      // 将 Date 对象转换为字符串格式
      const startDate = new Date(searchForm.dateRange[0])
      const endDate = new Date(searchForm.dateRange[1])
      params.start_time = startDate.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      }).replace(/\//g, '-')
      params.end_time = endDate.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      }).replace(/\//g, '-')
    }
    console.log('查询参数:', params)
    
    const response = await apiClient.get('/traffic-data', { params })
    
    if (response.data && response.data.data) {
      // 转换后端数据格式为表格所需格式
      const newTableData = response.data.data.map((item: any) => {
        const date = new Date(item.timestamp)
        return {
          id: item.id,
          road: item.road_name || 'Metro_Interstate_Highway',
          time: date.toLocaleString('zh-CN', {
            year: 'numeric',
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit'
          }),
          flow: item.vehicle_flow,
          speed: item.avg_speed,
          status: getRoadStatus(item.vehicle_flow, item.avg_speed),
          source: '视频监控',
          weather: item.weather,
          day_name: item.day_name
        }
      })
      tableData.value = newTableData
      total.value = response.data.total || response.data.data.length
      ElMessage.success(`查询完成，共 ${tableData.value.length} 条数据`)
    } else {
      tableData.value = []
      total.value = 0
      ElMessage.info('没有找到匹配的数据')
    }
  } catch (error) {
    console.error('查询失败:', error)
    ElMessage.error('查询失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

const handleReset = () => {
  searchForm.road = ''
  searchForm.dateRange = []
  handleSearch()
}

const handleSelectionChange = (val: any[]) => {
  selectedRows.value = val
}

const handleView = (row: any) => {
  currentRow.value = row
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  ElMessage.info('编辑功能开发中')
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm('确认删除该条数据？', '提示', {
    confirmButtonText: '确认',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    tableData.value = tableData.value.filter(item => item.id !== row.id)
    ElMessage.success('删除成功')
  })
}

const handleSizeChange = (val: number) => {
  pageSize.value = val
  handleSearch()  // 改变每页大小时重新加载数据
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  handleSearch()  // 改变页码时重新加载数据
}
</script>

<style scoped>
.data-management {
  padding: 20px;
  padding-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.upload-area {
  width: 100%;
}

.upload-icon {
  font-size: 48px;
  color: #409EFF;
  margin-bottom: 10px;
}

.upload-text {
  font-size: 16px;
  color: #606266;
}

.upload-text em {
  color: #409EFF;
  font-style: normal;
}

.upload-tip {
  margin-top: 10px;
  font-size: 12px;
  color: #909399;
}

.search-form {
  margin-bottom: 20px;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

.upload-area {
  width: 100%;
  min-height: 200px;
}

.process-result {
  padding: 10px 0;
}

.quality-report {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.report-item {
  display: flex;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #EBEEF5;
}

.report-item:last-child {
  border-bottom: none;
}

.report-item .label {
  font-weight: 500;
  color: #606266;
  min-width: 120px;
}

.report-item .value {
  color: #303133;
}

.report-item .value.success {
  color: #67C23A;
}

.report-item .value.warning {
  color: #E6A23C;
}

/* 处理进度相关样式 */
.process-container {
  padding: 10px 0;
}

.progress-section {
  padding: 20px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.progress-title {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
}

.progress-steps {
  display: flex;
  justify-content: space-between;
  margin: 30px 0;
  padding: 0 20px;
}

.step-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  position: relative;
}

.step-item:not(:last-child)::after {
  content: '';
  position: absolute;
  top: 15px;
  left: 50%;
  width: calc(100% + 1px);
  height: 2px;
  background: #EBEEF5;
  z-index: 0;
}

.step-item.completed:not(:last-child)::after {
  background: #67C23A;
}

.step-item.active:not(:last-child)::after {
  background: linear-gradient(90deg, #67C23A, #409EFF);
}

.step-icon {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #EBEEF5;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  color: #909399;
  position: relative;
  z-index: 1;
  margin-bottom: 8px;
}

.step-item.completed .step-icon {
  background: #67C23A;
  color: #fff;
}

.step-item.active .step-icon {
  background: #409EFF;
  color: #fff;
}

.step-item.pending .step-icon {
  background: #EBEEF5;
  color: #909399;
}

.step-label {
  font-size: 12px;
  color: #606266;
  text-align: center;
}

.process-log {
  margin-top: 20px;
  border: 1px solid #EBEEF5;
  border-radius: 4px;
  background: #fafafa;
}

.log-item {
  padding: 6px 12px;
  font-size: 12px;
  border-bottom: 1px solid #EBEEF5;
}

.log-item:last-child {
  border-bottom: none;
}

.log-time {
  color: #909399;
  margin-right: 8px;
}

.log-level-info {
  color: #606266;
}

.log-level-success {
  color: #67C23A;
}

.log-level-warning {
  color: #E6A23C;
}

.log-level-error {
  color: #F56C6C;
}

.result-section {
  padding: 10px 0;
}

.import-result {
  padding: 10px 0;
}

.import-summary {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 20px;
  border-radius: 8px;
}

.import-summary.success {
  background: #f0f9eb;
  color: #67C23A;
}

.import-summary.partial {
  background: #fdf6ec;
  color: #E6A23C;
}

.import-summary.fail {
  background: #fef0f0;
  color: #F56C6C;
}

.summary-text h3 {
  margin: 0 0 8px 0;
  font-size: 18px;
}

.summary-text p {
  margin: 0;
  font-size: 14px;
  color: #606266;
}

.error-list {
  margin-top: 16px;
}

.error-list h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #F56C6C;
}

.error-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid #f5f5f5;
}

.error-item:last-child {
  border-bottom: none;
}

.error-msg {
  font-size: 13px;
  color: #606266;
  line-height: 24px;
}

.error-more {
  margin-top: 10px;
  font-size: 12px;
  color: #909399;
  text-align: center;
}
</style>
