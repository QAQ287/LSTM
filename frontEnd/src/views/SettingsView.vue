<template>
  <div class="settings">
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>系统设置</span>
            </div>
          </template>

          <el-tabs v-model="activeTab">
            <el-tab-pane label="基本设置" name="basic">
              <el-form :model="basicForm" label-width="120px" style="max-width: 600px">
                <el-form-item label="系统名称">
                  <el-input v-model="basicForm.systemName" />
                </el-form-item>
                <el-form-item label="数据刷新间隔">
                  <el-slider v-model="basicForm.refreshInterval" :min="5" :max="300" :step="5" show-stops />
                  <span class="form-tip">{{ basicForm.refreshInterval }} 秒</span>
                </el-form-item>
                <el-form-item label="默认预测模型">
                  <el-select v-model="basicForm.defaultModel" style="width: 100%">
                    <el-option label="LSTM 长短期记忆网络" value="lstm" />
                    <el-option label="GRU 门控循环单元" value="gru" />
                    <el-option label="ARIMA 自回归积分滑动平均" value="arima" />
                    <el-option label="Prophet 时间序列预测" value="prophet" />
                    <el-option label="XGBoost 梯度提升" value="xgboost" />
                  </el-select>
                </el-form-item>
                <el-form-item label="预测置信度">
                  <el-slider v-model="basicForm.confidence" :min="0.8" :max="0.99" :step="0.01" />
                  <span class="form-tip">{{ (basicForm.confidence * 100).toFixed(0) }}%</span>
                </el-form-item>
                <el-form-item label="数据保留天数">
                  <el-input-number v-model="basicForm.dataRetention" :min="30" :max="365" :step="30" />
                  <span class="form-tip">天</span>
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="saveBasic">保存设置</el-button>
                  <el-button @click="resetBasic">重置</el-button>
                </el-form-item>
              </el-form>
            </el-tab-pane>

            <el-tab-pane label="监测点位管理" name="monitor">
              <div class="monitor-header">
                <el-button type="primary" @click="handleAddMonitor">
                  <el-icon><Plus /></el-icon>
                  添加点位
                </el-button>
              </div>
              <el-table :data="monitorList" style="width: 100%">
                <el-table-column prop="name" label="点位名称" />
                <el-table-column prop="location" label="位置" />
                <el-table-column prop="type" label="监测类型" width="120">
                  <template #default="{ row }">
                    <el-tag size="small">{{ row.type }}</el-tag>
                  </template>
                </el-table-column>
                <el-table-column prop="status" label="状态" width="100">
                  <template #default="{ row }">
                    <el-switch v-model="row.status" active-text="启用" inactive-text="停用" />
                  </template>
                </el-table-column>
                <el-table-column label="操作" width="150">
                  <template #default="{ row }">
                    <el-button link type="primary" size="small" @click="handleEditMonitor(row)">编辑</el-button>
                    <el-button link type="danger" size="small" @click="handleDeleteMonitor(row)">删除</el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-tab-pane>

            <el-tab-pane label="通知设置" name="notification">
              <el-form :model="notifyForm" label-width="120px" style="max-width: 600px">
                <el-form-item label="启用通知">
                  <el-switch v-model="notifyForm.enabled" />
                </el-form-item>
                <el-form-item label="拥堵阈值">
                  <el-slider v-model="notifyForm.congestionThreshold" :min="500" :max="2000" :step="100" />
                  <span class="form-tip">{{ notifyForm.congestionThreshold }} 辆/小时</span>
                </el-form-item>
                <el-form-item label="通知方式">
                  <el-checkbox-group v-model="notifyForm.methods">
                    <el-checkbox label="email">邮件</el-checkbox>
                    <el-checkbox label="sms">短信</el-checkbox>
                    <el-checkbox label="webhook">Webhook</el-checkbox>
                  </el-checkbox-group>
                </el-form-item>
                <el-form-item label="通知邮箱">
                  <el-input v-model="notifyForm.email" placeholder="多个邮箱用逗号分隔" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="saveNotify">保存设置</el-button>
                </el-form-item>
              </el-form>
            </el-tab-pane>

            <el-tab-pane label="关于系统" name="about">
              <div class="about-content">
                <h3>道路车辆流量预测系统</h3>
                <p>版本：v1.0.0</p>
                <p>基于 Vue 3 + Element Plus + ECharts 构建</p>
                <p>支持多种机器学习模型进行交通流量预测</p>
                <el-divider />
                <h4>技术栈</h4>
                <div class="tech-stack">
                  <el-tag v-for="tech in techStack" :key="tech" size="small" class="tech-tag">{{ tech }}</el-tag>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>系统状态</span>
            </div>
          </template>
          <div class="status-list">
            <div class="status-item">
              <span class="status-label">系统运行时间</span>
              <span class="status-value">15 天 8 小时</span>
            </div>
            <div class="status-item">
              <span class="status-label">数据总量</span>
              <span class="status-value">1,234,567 条</span>
            </div>
            <div class="status-item">
              <span class="status-label">监测点位</span>
              <span class="status-value">12 个</span>
            </div>
            <div class="status-item">
              <span class="status-label">预测模型</span>
              <span class="status-value">5 个</span>
            </div>
            <div class="status-item">
              <span class="status-label">系统版本</span>
              <span class="status-value">v1.0.0</span>
            </div>
          </div>
        </el-card>

        <el-card shadow="hover" style="margin-top: 20px">
          <template #header>
            <div class="card-header">
              <span>操作日志</span>
            </div>
          </template>
          <el-timeline>
            <el-timeline-item
              v-for="(log, index) in logs"
              :key="index"
              :type="log.type"
              :timestamp="log.time"
            >
              {{ log.content }}
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="monitorDialogVisible" :title="monitorDialogTitle" width="500px">
      <el-form :model="monitorForm" label-width="100px">
        <el-form-item label="点位名称">
          <el-input v-model="monitorForm.name" />
        </el-form-item>
        <el-form-item label="位置">
          <el-input v-model="monitorForm.location" />
        </el-form-item>
        <el-form-item label="监测类型">
          <el-select v-model="monitorForm.type" style="width: 100%">
            <el-option label="视频检测" value="video" />
            <el-option label="地磁检测" value="magnetic" />
            <el-option label="雷达检测" value="radar" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="monitorDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveMonitor">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'

const activeTab = ref('basic')

const basicForm = reactive({
  systemName: '道路车辆流量预测系统',
  refreshInterval: 30,
  defaultModel: 'lstm',
  confidence: 0.95,
  dataRetention: 90
})

const notifyForm = reactive({
  enabled: true,
  congestionThreshold: 1000,
  methods: ['email'],
  email: 'admin@example.com'
})

const monitorList = ref([
  { name: '中山路-解放大道路口', location: '中山路1号', type: '视频检测', status: true },
  { name: '建设路-人民路路口', location: '建设路2号', type: '地磁检测', status: true },
  { name: '胜利街-和平大道路口', location: '胜利街3号', type: '视频检测', status: true },
  { name: '友谊路-中山路口', location: '友谊路4号', type: '雷达检测', status: false }
])

const techStack = ['Vue 3', 'TypeScript', 'Vite', 'Element Plus', 'ECharts', 'Pinia', 'Vue Router']

const logs = [
  { type: 'primary', time: '2024-01-15 10:30:00', content: '系统启动成功' },
  { type: 'success', time: '2024-01-15 09:15:00', content: '数据备份完成' },
  { type: 'warning', time: '2024-01-14 18:20:00', content: '监测点位 友谊路-中山路口 离线' },
  { type: 'success', time: '2024-01-14 12:00:00', content: '模型训练完成' },
  { type: 'primary', time: '2024-01-14 08:00:00', content: '定时任务执行成功' }
]

const monitorDialogVisible = ref(false)
const monitorDialogTitle = ref('添加点位')
const monitorForm = reactive({
  name: '',
  location: '',
  type: 'video'
})

const saveBasic = () => {
  ElMessage.success('基本设置保存成功')
}

const resetBasic = () => {
  basicForm.systemName = '道路车辆流量预测系统'
  basicForm.refreshInterval = 30
  basicForm.defaultModel = 'lstm'
  basicForm.confidence = 0.95
  basicForm.dataRetention = 90
  ElMessage.info('已重置为默认值')
}

const saveNotify = () => {
  ElMessage.success('通知设置保存成功')
}

const handleAddMonitor = () => {
  monitorDialogTitle.value = '添加点位'
  monitorForm.name = ''
  monitorForm.location = ''
  monitorForm.type = 'video'
  monitorDialogVisible.value = true
}

const handleEditMonitor = (row: any) => {
  monitorDialogTitle.value = '编辑点位'
  monitorForm.name = row.name
  monitorForm.location = row.location
  monitorForm.type = row.type
  monitorDialogVisible.value = true
}

const handleDeleteMonitor = (row: any) => {
  monitorList.value = monitorList.value.filter(item => item.name !== row.name)
  ElMessage.success('删除成功')
}

const saveMonitor = () => {
  if (monitorDialogTitle.value === '添加点位') {
    monitorList.value.push({ ...monitorForm, status: true })
  } else {
    const index = monitorList.value.findIndex(item => item.name === monitorForm.name)
    if (index > -1) {
      monitorList.value[index] = { ...monitorForm, status: monitorList.value[index].status }
    }
  }
  monitorDialogVisible.value = false
  ElMessage.success('保存成功')
}
</script>

<style scoped>
.settings {
  padding: 20px;
  padding-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
}

.form-tip {
  margin-left: 10px;
  color: #909399;
  font-size: 13px;
}

.monitor-header {
  margin-bottom: 15px;
}

.about-content {
  text-align: center;
  padding: 20px;
}

.about-content h3 {
  margin-bottom: 15px;
  color: #303133;
}

.about-content p {
  color: #606266;
  margin: 8px 0;
}

.tech-stack {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  margin-top: 15px;
}

.tech-tag {
  margin: 0;
}

.status-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.status-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid #ebeef5;
}

.status-item:last-child {
  border-bottom: none;
}

.status-label {
  color: #606266;
  font-size: 14px;
}

.status-value {
  color: #303133;
  font-weight: bold;
  font-size: 14px;
}
</style>
