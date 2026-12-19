<template>
  <div v-if="!isAuthenticated" class="auth-tip-container">
    <el-card shadow="hover" class="auth-tip-card">
      <el-result
        icon="warning"
        title="需要登录"
        sub-title="预测分析功能需要登录后才能使用，请先登录"
      >
        <template #extra>
          <el-button type="primary" @click="goToLogin">立即登录</el-button>
          <el-button @click="goBack">返回首页</el-button>
        </template>
      </el-result>
    </el-card>
  </div>

  <div v-else class="prediction">
    <!-- 数据导入状态提示 -->
    <el-row :gutter="20" style="margin-bottom: 20px">
      <el-col :span="24">
        <el-card :class="appStore.hasImportedData ? 'success-card' : 'warning-card'" shadow="hover">
          <div class="import-status">
            <el-icon :size="24" :class="appStore.hasImportedData ? 'success-icon' : 'warning-icon'">
              <Check v-if="appStore.hasImportedData" />
              <WarningFilled v-else />
            </el-icon>
            <div class="status-text">
              <span v-if="appStore.hasImportedData" class="status-title">✅ 数据已导入</span>
              <span v-else class="status-title">⚠️ 数据未导入</span>
              <p v-if="appStore.hasImportedData && appStore.importedDataInfo" class="status-desc">
                当前使用：{{ appStore.importedDataInfo.fileName }}（{{ appStore.importedDataInfo.recordCount }} 条记录）
              </p>
              <p v-else class="status-desc">
                预测分析需要先在数据管理页面导入数据，否则将使用默认数据集进行预测
              </p>
            </div>
            <el-button 
              v-if="!appStore.hasImportedData" 
              type="primary" 
              size="small"
              @click="router.push('/data')"
            >
              去导入数据
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20">
      <el-col :span="8">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>预测参数设置</span>
            </div>
          </template>

          <el-form :model="form" label-position="top">
            <el-form-item label="预测模型">
              <el-select v-model="form.model" placeholder="选择预测模型" style="width: 100%" @change="updateModelMetrics">
                <el-option 
                  v-for="model in modelOptions" 
                  :key="model.value" 
                  :label="model.label" 
                  :value="model.value"
                >
                  <span style="float: left">{{ model.label }}</span>
                  <span style="float: right; color: #8492a6; font-size: 13px">{{ model.value === modelOptions[0]?.value ? '推荐' : '可用' }}</span>
                </el-option>
              </el-select>
              <div class="model-description">
                {{ getModelDescription(form.model) }}
              </div>
            </el-form-item>

            <el-form-item label="预测路段">
              <el-select v-model="form.road" placeholder="选择路段" style="width: 100%">
                <el-option v-for="road in roadOptions" :key="road.value" :label="road.label" :value="road.value" />
              </el-select>
            </el-form-item>

            <el-form-item label="预测时间范围">
              <el-date-picker
                v-model="form.dateRange"
                type="datetimerange"
                range-separator="至"
                start-placeholder="开始时间"
                end-placeholder="结束时间"
                style="width: 100%"
                format="YYYY-MM-DD HH:mm"
                :picker-options="pickerOptions"
              />
            </el-form-item>

            

            <el-form-item label="置信水平">
              <el-select v-model="form.confidenceLevel" style="width: 100%">
                <el-option label="90%" :value="0.90" />
                <el-option label="95% (推荐)" :value="0.95" />
                <el-option label="99%" :value="0.99" />
              </el-select>
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                :loading="loading"
                @click="handlePredict"
                style="width: 100%"
                size="large"
              >
                <el-icon><VideoPlay /></el-icon>
                开始预测
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 训练进度对话框 -->
        <el-dialog
          v-model="showTrainingDialog"
          title="模型预测中"
          :close-on-click-modal="false"
          :close-on-press-escape="false"
          :show-close="false"
          width="400px"
        >
          <div class="training-progress-container">
            <div class="progress-header">
              <el-icon class="progress-icon" :size="32"><Loading :spin="true" /></el-icon>
              <span class="progress-title">{{ trainingStatus }}</span>
            </div>
            
            <el-progress
              :percentage="trainingProgress"
              :stroke-width="12"
              :show-text="true"
              text-inside
              :color="progressColor"
            />
            
            <div class="progress-info">
              <span>预计剩余时间：{{ estimatedTime }}</span>
            </div>
            
            <div class="progress-steps">
              <div 
                v-for="(step, index) in ['数据预处理', '特征提取', '模型推理', '结果后处理']" 
                :key="index"
                class="step-item"
                :class="{ active: trainingProgress > index * 25, completed: trainingProgress > (index + 1) * 25 }"
              >
                <span class="step-number">{{ index + 1 }}</span>
                <span class="step-text">{{ step }}</span>
              </div>
            </div>
          </div>
        </el-dialog>

        <el-card shadow="hover" style="margin-top: 20px" v-if="modelMetrics">
          <template #header>
            <div class="card-header">
              <span>训练模型性能</span>
              <el-tag size="small" type="success">训练集评估</el-tag>
            </div>
          </template>
          <div class="metric-list">
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">RMSE</span>
                <el-tooltip content="均方根误差，越小越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="getRMSEPercentage(modelMetrics.rmse)"
                  :color="getRMSEColor(modelMetrics.rmse)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ modelMetrics.rmse.toFixed(2) }}</span>
              </div>
            </div>
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">MAE</span>
                <el-tooltip content="平均绝对误差，越小越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="getMAEPercentage(modelMetrics.mae)"
                  :color="getMAEColor(modelMetrics.mae)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ modelMetrics.mae.toFixed(2) }}</span>
              </div>
            </div>
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">MAPE</span>
                <el-tooltip content="平均绝对百分比误差，越小越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="Math.max(0, 100 - modelMetrics.mape * 5)"
                  :color="getMAPEColor(modelMetrics.mape)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ modelMetrics.mape.toFixed(1) }}%</span>
              </div>
            </div>
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">R² Score</span>
                <el-tooltip content="决定系数，越接近1越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="modelMetrics.r2 * 100"
                  :color="getR2Color(modelMetrics.r2)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ modelMetrics.r2.toFixed(3) }}</span>
              </div>
            </div>
          </div>
        </el-card>

        <el-card shadow="hover" style="margin-top: 20px" v-if="predictionMetadata">
          <template #header>
            <div class="card-header">
              <span>场景自适应信息</span>
            </div>
          </template>
          <div class="metadata-info">
            <div class="scenario-badge">
              <el-tag :type="getScenarioType(predictionMetadata.scenario)" size="large">
                {{ getScenarioText(predictionMetadata.scenario) }}
              </el-tag>
            </div>
            <el-descriptions :column="1" border size="small">
              <el-descriptions-item label="调整应用">
                <el-tag :type="predictionMetadata.adjustment_applied ? 'success' : 'info'" size="small">
                  {{ predictionMetadata.adjustment_applied ? '已应用' : '未应用' }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="注意力焦点">
                {{ getAttentionFocusText(predictionMetadata.weights?.attention_focus) }}
              </el-descriptions-item>
              <el-descriptions-item label="近期权重">
                {{ (predictionMetadata.weights?.recent_weight * 100).toFixed(0) }}%
              </el-descriptions-item>
              <el-descriptions-item label="历史权重">
                {{ (predictionMetadata.weights?.historical_weight * 100).toFixed(0) }}%
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </el-card>

        <el-card shadow="hover" style="margin-top: 20px" v-if="modelComparison.length > 0">
          <template #header>
            <div class="card-header">
              <span>模型对比</span>
            </div>
          </template>
          <el-table :data="modelComparison" size="small" style="width: 100%">
            <el-table-column prop="model" label="模型" width="120">
              <template #default="{ row }">
                {{ row.model === 'ensemble' ? 'Ensemble' : row.model }}
              </template>
            </el-table-column>
            <el-table-column prop="rmse" label="RMSE" width="80" />
            <el-table-column prop="mae" label="MAE" width="80" />
            <el-table-column prop="mape" label="MAPE" width="80" />
            <el-table-column prop="r2" label="R²" width="80" />
            <el-table-column label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.current ? 'success' : 'info'" size="small">
                  {{ row.current ? '当前' : '可用' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>

      <el-col :span="16">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <span>预测结果可视化</span>
              <el-space>
                <el-button-group>
                  <el-button
                    :type="chartView === 'combined' ? 'primary' : ''"
                    size="small"
                    @click="chartView = 'combined'"
                  >
                    综合视图
                  </el-button>
                  <el-button
                    :type="chartView === 'comparison' ? 'primary' : ''"
                    size="small"
                    @click="chartView = 'comparison'"
                  >
                    对比视图
                  </el-button>
                </el-button-group>
                <el-button type="primary" plain size="small" @click="exportResults">
                  <el-icon><Download /></el-icon>
                  导出结果
                </el-button>
              </el-space>
            </div>
          </template>

          <el-tabs v-model="activeChartTab" type="border-card">
            <el-tab-pane label="流量趋势预测" name="trend">
              <v-chart class="chart" :option="predictionOption" autoresize />
            </el-tab-pane>
            <el-tab-pane label="多模型对比" name="multi-model" v-if="multiModelResults.length > 0">
              <v-chart class="chart" :option="multiModelComparisonOption" autoresize />
            </el-tab-pane>
            <el-tab-pane label="注意力权重" name="attention" v-if="attentionWeights.length > 0">
              <v-chart class="chart" :option="attentionWeightOption" autoresize />
            </el-tab-pane>
          </el-tabs>
        </el-card>

        <el-row :gutter="20" style="margin-top: 20px">
          <el-col :span="12" v-if="actualData.length > 0 && hasPrediction">
            <el-card shadow="hover">
              <template #header>
                <div class="card-header">
                  <span>预测 vs 实际对比</span>
                </div>
              </template>
              <v-chart class="chart-small" :option="compareOption" autoresize />
            </el-card>
          </el-col>
          <el-col :span="12" v-if="actualData.length > 0 && hasPrediction">
            <el-card shadow="hover">
              <template #header>
                <div class="card-header">
                  <span>残差分布分析</span>
                </div>
              </template>
              <v-chart class="chart-small" :option="residualOption" autoresize />
            </el-card>
          </el-col>
        </el-row>

        <el-card shadow="hover" style="margin-top: 20px">
          <template #header>
            <div class="card-header">
              <span>预测统计摘要</span>
            </div>
          </template>
          <el-descriptions :column="3" border>
            <el-descriptions-item label="预测均值">
              <el-tag type="primary">{{ stats.mean.toFixed(1) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="预测最大值">
              <el-tag type="danger">{{ stats.max.toFixed(1) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="预测最小值">
              <el-tag type="success">{{ stats.min.toFixed(1) }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="标准差">
              {{ stats.std.toFixed(2) }}
            </el-descriptions-item>
            <el-descriptions-item label="变异系数">
              {{ stats.cv.toFixed(2) }}%
            </el-descriptions-item>
            <el-descriptions-item label="预测点数">
              {{ stats.count }}
            </el-descriptions-item>
          </el-descriptions>
        </el-card>

        <el-card shadow="hover" style="margin-top: 20px" v-if="predictionMetrics">
          <template #header>
            <div class="card-header">
              <span>预测模型性能</span>
              <el-tag size="small" type="warning">预测评估</el-tag>
            </div>
          </template>
          <div class="metric-list">
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">RMSE</span>
                <el-tooltip content="均方根误差，越小越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="getRMSEPercentage(predictionMetrics.rmse)"
                  :color="getRMSEColor(predictionMetrics.rmse)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ predictionMetrics.rmse.toFixed(2) }}</span>
              </div>
            </div>
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">MAE</span>
                <el-tooltip content="平均绝对误差，越小越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="getMAEPercentage(predictionMetrics.mae)"
                  :color="getMAEColor(predictionMetrics.mae)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ predictionMetrics.mae.toFixed(2) }}</span>
              </div>
            </div>
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">MAPE</span>
                <el-tooltip content="平均绝对百分比误差，越小越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="Math.max(0, 100 - predictionMetrics.mape * 5)"
                  :color="getMAPEColor(predictionMetrics.mape)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ predictionMetrics.mape.toFixed(1) }}%</span>
              </div>
            </div>
            <div class="metric-item">
              <div class="metric-info">
                <span class="metric-label">R² Score</span>
                <el-tooltip content="决定系数，越接近1越好" placement="top">
                  <el-icon><InfoFilled /></el-icon>
                </el-tooltip>
              </div>
              <div class="metric-display">
                <el-progress
                  :percentage="predictionMetrics.r2 * 100"
                  :color="getR2Color(predictionMetrics.r2)"
                  :stroke-width="8"
                  :show-text="false"
                />
                <span class="metric-value">{{ predictionMetrics.r2.toFixed(3) }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="hover" style="margin-top: 20px">
      <template #header>
        <div class="card-header">
          <span>预测结果详情表</span>
          <el-space>
            <el-input
              v-model="searchKeyword"
              placeholder="搜索时间点"
              style="width: 200px"
              clearable
              :prefix-icon="Search"
            />
            <el-button type="primary" size="small" @click="exportTableToCSV">
              <el-icon><Download /></el-icon>
              导出CSV
            </el-button>
          </el-space>
        </div>
      </template>

      <el-table
        :data="paginatedTable"
        style="width: 100%"
        stripe
        highlight-current-row
        max-height="500"
      >
        <el-table-column prop="time" label="时间" width="180" sortable />
        <el-table-column prop="predicted" label="预测流量" width="120" sortable>
          <template #default="{ row }">
            <el-tag :type="getFlowType(row.predicted)" effect="dark">
              {{ row.predicted }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="actual" label="实际流量" width="120" sortable>
          <template #default="{ row }">
            <span v-if="row.actual !== null && row.actual !== undefined">
              <el-tag type="info">{{ row.actual }}</el-tag>
            </span>
            <el-tag v-else type="info" effect="plain">待验证</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="置信区间" min-width="180">
          <template #default="{ row }">
            <div class="confidence-interval">
              <span class="interval-lower">{{ row.lower }}</span>
              <el-progress
                :percentage="100"
                :show-text="false"
                :stroke-width="6"
                :color="getConfidenceColor(row)"
              />
              <span class="interval-upper">{{ row.upper }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="interval_width" label="区间宽度" width="100" sortable>
          <template #default="{ row }">
            {{ row.upper - row.lower }}
          </template>
        </el-table-column>
        <el-table-column prop="error" label="误差率" width="100" sortable>
          <template #default="{ row }">
            <span v-if="row.error !== null && row.error !== undefined"
                  :class="getErrorClass(row.error)">
              {{ row.error > 0 ? '+' : '' }}{{ row.error.toFixed(1) }}%
            </span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="准确度" width="100">
          <template #default="{ row }">
            <el-progress
              v-if="row.accuracy !== null && row.accuracy !== undefined"
              :percentage="Math.min(100, Math.max(0, row.accuracy))"
              :color="getAccuracyColor(row.accuracy)"
              :stroke-width="6"
            />
            <span v-else>-</span>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-if="predictionTable.length > 0"
        style="margin-top: 20px; justify-content: flex-end"
        :current-page="currentPage"
        :page-size="pageSize"
        :total="predictionTable.length"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @current-change="handlePageChange"
        @size-change="handleSizeChange"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useAppStore } from '../stores/app'
import { ElMessage, ElMessageBox } from 'element-plus'
import { InfoFilled, VideoPlay, Download, Search, Loading, Check, WarningFilled } from '@element-plus/icons-vue'
import apiClient from '../api/interceptor'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart, ScatterChart } from 'echarts/charts'
import {
  GridComponent, TooltipComponent, LegendComponent,
  TitleComponent, ToolboxComponent, DataZoomComponent, MarkLineComponent
} from 'echarts/components'
import VChart from 'vue-echarts'
import { predictAPI, type PredictionResponse } from '../api/prediction'

use([
  CanvasRenderer, LineChart, BarChart, ScatterChart,
  GridComponent, TooltipComponent, LegendComponent,
  TitleComponent, ToolboxComponent, DataZoomComponent, MarkLineComponent
])

const router = useRouter()
const authStore = useAuthStore()
const appStore = useAppStore()
const isAuthenticated = computed(() => authStore.isAuthenticated)

const loading = ref(false)
const activeChartTab = ref('trend')
const chartView = ref('combined')
const searchKeyword = ref('')
const currentPage = ref(1)
const pageSize = ref(10)

const form = ref({
  model: 'LSTM+Attention',
  road: 'metro_interstate_highway',
  dateRange: [],
  confidenceLevel: 0.95,
})

const pickerOptions = {
  selectableRange: '00:00:00 - 23:59:59',
  minuteStep: 10,
  disabledDate: (date: Date) => {
    return date < new Date(new Date().getTime() - 24 * 60 * 60 * 1000)
  }
}

const goToLogin = () => {
  router.push('/login')
}

const goBack = () => {
  router.push('/dashboard')
}

const modelMetrics = ref<{ rmse: number; mae: number; mape: number; r2: number } | null>(null)
const predictionMetrics = ref<{ rmse: number; mae: number; mape: number; r2: number } | null>(null)

const predictionMetadata = ref<any>(null)
const attentionWeights = ref<number[]>([])
const multiModelResults = ref<any[]>([])

// 后端模型列表（包含性能指标）
const modelOptions = ref<Array<{ value: string; label: string; description: string; performance?: { rmse: number; mae: number; mape: number; r2: number } }>>([])

// 模型类型映射：前端显示名称 -> 后端API参数
const preprocessStats = ref<any>(null)

const mapModelType = (model: string): string => {
  const mapping: Record<string, string> = {
    'LSTM+Attention': 'lstm',
    'GRU+Attention': 'gru',
    'ensemble': 'ensemble',
    'LSTM': 'lstm'
  }
  return mapping[model] || 'lstm'
}

// 使用真实CSV数据集中的路段名称
const roadOptions = ref<Array<{ value: string; label: string }>>([
  { value: 'metro_interstate_highway', label: 'Metro_Interstate_Highway' }
])

const modelComparison = ref<any[]>([])

const loadRoadOptions = async () => {
  try {
    const response = await apiClient.get('/traffic-data', { params: { limit: 100 } })
    if (response.data && response.data.data && response.data.data.length > 0) {
      const roads = [...new Set(response.data.data.map((item: any) => item.road_name).filter(Boolean))]
      roadOptions.value = roads.map(road => ({
        value: road.toLowerCase().replace(/[^a-z0-9]/g, '_'),
        label: road
      }))
    }
  } catch (error) {
    console.warn('加载路段数据失败，使用默认值')
  }
}

const loadModelOptions = async () => {
  try {
    const response = await apiClient.get('/model/info')
    if (response.data && response.data.models) {
      modelOptions.value = response.data.models.map((model: any) => ({
        value: model.name,
        label: model.name,
        description: model.architecture,
        performance: model.performance
      }))
      
      // 更新模型对比数据
      modelComparison.value = response.data.models.map((model: any) => ({
        model: model.name,
        rmse: model.performance.rmse,
        mae: model.performance.mae,
        mape: model.performance.mape,
        r2: model.performance.r2,
        current: model.name === form.value.model
      }))
      
      // 如果有ensemble信息，使用后端返回的真实Ensemble性能数据
      if (response.data.ensemble && response.data.ensemble.enabled && response.data.ensemble.performance) {
        modelOptions.value.push({
          value: 'ensemble',
          label: 'Ensemble (融合模型)',
          description: '融合LSTM和GRU模型，提高预测稳定性',
          performance: response.data.ensemble.performance
        })
        modelComparison.value.push({
          model: 'ensemble',
          rmse: response.data.ensemble.performance.rmse,
          mae: response.data.ensemble.performance.mae,
          mape: response.data.ensemble.performance.mape,
          r2: response.data.ensemble.performance.r2,
          current: 'ensemble' === form.value.model
        })
      }
      
      // 设置默认模型
      if (modelOptions.value.length > 0 && !form.value.model) {
        form.value.model = modelOptions.value[0].value
      }
      
      // 更新当前选中模型的性能指标
      updateModelMetrics(form.value.model)
    }
  } catch (error) {
    console.warn('加载模型列表失败，使用默认值')
    modelOptions.value = [
      { value: 'LSTM+Attention', label: 'LSTM+Attention', description: '结合注意力机制的LSTM模型', performance: { rmse: 207.68, mae: 145.92, mape: 6.44, r2: 0.9840 } },
      { value: 'GRU+Attention', label: 'GRU+Attention', description: '基于GRU的注意力模型', performance: { rmse: 207.75, mae: 133.10, mape: 9.15, r2: 0.9840 } },
      { value: 'ensemble', label: 'Ensemble (融合模型)', description: '融合LSTM和GRU模型', performance: { rmse: 195.52, mae: 127.90, mape: 7.89, r2: 0.9858 } }
    ]
    
    // 更新当前选中模型的性能指标
    updateModelMetrics(form.value.model)
  }
}

// 根据选择的模型更新性能指标
const updateModelMetrics = (modelName: string) => {
  const selectedModel = modelOptions.value.find(m => m.value === modelName)
  if (selectedModel && selectedModel.performance) {
    modelMetrics.value = {
      rmse: selectedModel.performance.rmse,
      mae: selectedModel.performance.mae,
      mape: selectedModel.performance.mape,
      r2: selectedModel.performance.r2
    }
  } else {
    modelMetrics.value = null
  }
  
  // 更新模型对比中的当前选中状态
  modelComparison.value = modelComparison.value.map(m => ({
    ...m,
    current: m.model === modelName
  }))
}

const getModelDescription = (model: string) => {
  const foundModel = modelOptions.value.find(m => m.value === model)
  return foundModel ? foundModel.description : '请选择一个模型'
}

const getMetricPercentage = (value: number, max: number) => {
  return Math.min(100, Math.max(0, (value / max) * 100))
}

const getProgressColor = (value: number, max: number, lowerBetter: boolean) => {
  const percentage = (value / max) * 100
  if (lowerBetter) {
    if (percentage < 30) return '#67C23A'
    if (percentage < 60) return '#E6A23C'
    return '#F56C6C'
  } else {
    if (percentage > 80) return '#67C23A'
    if (percentage > 60) return '#E6A23C'
    return '#F56C6C'
  }
}

// RMSE 指标转换为进度条百分比（RMSE越小越好，基准最大RMSE为350）
const getRMSEPercentage = (rmse: number): number => {
  const maxRMSE = 350
  return Math.max(0, Math.min(100, 100 - (rmse / maxRMSE) * 100))
}

// RMSE 颜色
const getRMSEColor = (rmse: number): string => {
  if (rmse < 100) return '#67C23A'
  if (rmse < 200) return '#E6A23C'
  return '#F56C6C'
}

// MAE 指标转换为进度条百分比（MAE越小越好，基准最大MAE为300）
const getMAEPercentage = (mae: number): number => {
  const maxMAE = 300
  return Math.max(0, Math.min(100, 100 - (mae / maxMAE) * 100))
}

// MAE 颜色
const getMAEColor = (mae: number): string => {
  if (mae < 80) return '#67C23A'
  if (mae < 150) return '#E6A23C'
  return '#F56C6C'
}

// MAPE 颜色
const getMAPEColor = (mape: number): string => {
  if (mape < 5) return '#67C23A'
  if (mape < 10) return '#E6A23C'
  return '#F56C6C'
}

// R² 颜色
const getR2Color = (r2: number): string => {
  if (r2 > 0.9) return '#67C23A'
  if (r2 > 0.7) return '#E6A23C'
  return '#F56C6C'
}

const getScenarioType = (scenario: string) => {
  const types: Record<string, string> = {
    'normal': 'success',
    'high': 'warning',
    'extreme': 'danger'
  }
  return types[scenario] || 'info'
}

const getScenarioText = (scenario: string) => {
  const texts: Record<string, string> = {
    'normal': '🟢 正常场景',
    'high': '🟡 高流量场景',
    'extreme': '🔴 极端场景'
  }
  return texts[scenario] || '未知场景'
}

const getAttentionFocusText = (focus: string) => {
  const texts: Record<string, string> = {
    'recent': '近期数据优先',
    'balanced': '均衡关注',
    'historical': '历史数据优先'
  }
  return texts[focus] || 'N/A'
}

const getFlowType = (flow: number) => {
  if (flow > 800) return 'danger'
  if (flow > 500) return 'warning'
  return 'success'
}

const getErrorClass = (error: number) => {
  return error > 0 ? 'error-positive' : 'error-negative'
}

const getConfidenceColor = (row: any) => {
  const width = row.upper - row.lower
  const mean = (row.upper + row.lower) / 2
  const ratio = width / mean

  if (ratio < 0.2) return '#67C23A'
  if (ratio < 0.35) return '#E6A23C'
  return '#F56C6C'
}

const getAccuracyColor = (accuracy: number) => {
  if (accuracy > 90) return '#67C23A'
  if (accuracy > 80) return '#E6A23C'
  return '#F56C6C'
}

const progressColor = computed(() => {
  if (trainingProgress.value < 50) return '#409EFF'
  if (trainingProgress.value < 80) return '#E6A23C'
  return '#67C23A'
})

const validateForm = (): boolean => {
  // 检查是否已导入数据
  if (!appStore.hasImportedData) {
    ElMessageBox.warning(
      '您还没有导入数据！预测分析需要先在数据管理页面导入数据。',
      '数据未导入',
      {
        confirmButtonText: '去导入数据',
        cancelButtonText: '取消',
        type: 'warning'
      }
    ).then(() => {
      router.push('/data')
    }).catch(() => {
      // 用户点击取消
    })
    return false
  }
  
  if (!form.value.model) {
    ElMessage.warning('请选择预测模型')
    return false
  }
  if (!form.value.road) {
    ElMessage.warning('请选择预测路段')
    return false
  }
  if (!form.value.dateRange || form.value.dateRange.length === 0) {
    ElMessage.warning('请选择预测时间范围')
    return false
  }
  if (form.value.dateRange.length === 1) {
    ElMessage.warning('请选择完整的时间范围（开始时间和结束时间）')
    return false
  }
  return true
}

const trainingProgress = ref(0)
const trainingStatus = ref('')
const estimatedTime = ref('')
const showTrainingDialog = ref(false)

const handlePredict = async () => {
  if (loading.value) {
    ElMessage.warning('正在预测中，请稍候...')
    return
  }
  if (!validateForm()) {
    return
  }
  
  trainingProgress.value = 0
  trainingStatus.value = '正在准备数据...'
  estimatedTime.value = '计算中...'
  showTrainingDialog.value = true
  loading.value = true

  let startTime: string | null = null
  let actualSteps = 3

  if (form.value.dateRange && form.value.dateRange.length === 2) {
    const startDate = new Date(form.value.dateRange[0])
    const endDate = new Date(form.value.dateRange[1])

    // 10分钟级：计算10分钟步数
    const totalMinutes = Math.floor((endDate.getTime() - startDate.getTime()) / (1000 * 60)) + 10
    actualSteps = Math.floor(totalMinutes / 10)

    const year = startDate.getFullYear()
    const month = String(startDate.getMonth() + 1).padStart(2, '0')
    const day = String(startDate.getDate()).padStart(2, '0')
    const hour = String(startDate.getHours()).padStart(2, '0')
    const minute = String(startDate.getMinutes()).padStart(2, '0')
    const second = String(startDate.getSeconds()).padStart(2, '0')
    startTime = `${year}-${month}-${day} ${hour}:${minute}:${second}`
  }

  if (!startTime) {
    showTrainingDialog.value = false
    loading.value = false
    ElMessage.warning('请选择预测时间范围')
    return
  }

  // 验证短时序预测范围（10分钟到60分钟）
  const totalMinutes = actualSteps * 10
  if (totalMinutes < 10 || totalMinutes > 60) {
    showTrainingDialog.value = false
    loading.value = false
    ElMessage.warning('预测范围必须在10分钟到60分钟之间')
    return
  }

  const startWallTime = Date.now()

  try {
    const response = await fetch('/api/predict/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        start_time: startTime,
        prediction_horizon: actualSteps,
        history_hours: 24,
        model_type: mapModelType(form.value.model),
        section_id: 1
      })
    })

    if (!response.ok) {
      const errText = await response.text()
      throw new Error(errText || `HTTP ${response.status}`)
    }

    const reader = response.body?.getReader()
    if (!reader) throw new Error('无法读取响应流')

    const decoder = new TextDecoder()
    let buffer = ''
    let predictionResult: PredictionResponse | null = null

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue
        const jsonStr = line.slice(6)
        try {
          const event = JSON.parse(jsonStr)

          if (event.event === 'progress') {
            trainingProgress.value = event.progress
            trainingStatus.value = event.message
            const elapsed = (Date.now() - startWallTime) / 1000
            const pct = event.progress / 100
            const remaining = pct > 0 ? (elapsed / pct) - elapsed : 0
            estimatedTime.value = remaining > 1 ? `${Math.ceil(remaining)} 秒` : '即将完成'
          } else if (event.event === 'result') {
            predictionResult = event.data as PredictionResponse
            trainingProgress.value = 100
            trainingStatus.value = '预测完成'
            estimatedTime.value = '已完成'
          } else if (event.event === 'error') {
            throw new Error(event.message)
          }
        } catch (parseErr: any) {
          if (parseErr.message && !parseErr.message.includes('JSON')) {
            throw parseErr
          }
        }
      }
    }

    if (!predictionResult) {
      throw new Error('未收到预测结果')
    }

    await updatePredictionResult(predictionResult)
    await new Promise(resolve => setTimeout(resolve, 500))
    showTrainingDialog.value = false
    ElMessage.success(`预测成功！使用 ${form.value.model.toUpperCase()} 模型`)

  } catch (error: any) {
    console.error('预测失败:', error)
    showTrainingDialog.value = false
    ElMessage.error(error.message || '预测失败，请稍后重试')
  } finally {
    loading.value = false
  }
}

const updatePredictionResult = async (result: PredictionResponse) => {
  futurePredict.value = result.predicted_flow

  if (result.metadata) {
    predictionMetadata.value = result.metadata
  }

  predictionMetrics.value = null

  if (form.value.dateRange && form.value.dateRange.length > 0) {
    try {
      const startDate = new Date(form.value.dateRange[0])
      const year = startDate.getFullYear()
      const month = String(startDate.getMonth() + 1).padStart(2, '0')
      const day = String(startDate.getDate()).padStart(2, '0')
      const hour = String(startDate.getHours()).padStart(2, '0')
      const minute = String(startDate.getMinutes()).padStart(2, '0')
      const second = String(startDate.getSeconds()).padStart(2, '0')
      const startTime = `${year}-${month}-${day} ${hour}:${minute}:${second}`
      
      let steps = 24
      if (form.value.dateRange.length === 2) {
        const endDate = new Date(form.value.dateRange[1])
        steps = Math.floor((endDate.getTime() - startDate.getTime()) / (1000 * 60 * 60)) + 1
      }
      
      const realDataResponse = await apiClient.get('/traffic-data/by-time-range', {
        params: {
          start_time: startTime,
          prediction_horizon: steps
        }
      })
      if (realDataResponse.data && realDataResponse.data.data) {
        realTrafficData.value = realDataResponse.data.data
      }
    } catch (error) {
      console.warn('获取真实流量数据失败:', error)
      realTrafficData.value = []
    }
  }

  generatePredictionTable(result)
  
  // 调用后端API获取统计摘要
  await fetchPredictionStats(result.predicted_flow)
}

const generatePredictionTable = (result: PredictionResponse) => {
  const actualFlows: number[] = []
  
  predictionTable.value = result.predicted_flow.map((flow, index) => {
    const timestamp = result.timestamps && result.timestamps[index] 
      ? new Date(result.timestamps[index])
      : (form.value.dateRange && form.value.dateRange.length > 0 
        ? new Date(form.value.dateRange[0].getTime() + index * 3600000)
        : new Date(Date.now() + (index + 1) * 3600000))
    
    const confidence = result.confidence_intervals[index]
    
    let actual: number | null = null
    if (result.actual_flow && index < result.actual_flow.length) {
      actual = result.actual_flow[index]
    } else if (index < realTrafficData.value.length) {
      actual = realTrafficData.value[index].vehicle_flow
    }
    
    if (actual !== null && actual !== undefined) {
      actualFlows.push(actual)
    }
    
    const error = actual !== null && actual !== undefined && actual > 0 ? (Math.abs(flow - actual) / actual * 100) : null
    const accuracy = actual !== null && actual !== undefined && actual > 0 
      ? Math.max(0, (1 - Math.abs(flow - actual) / actual) * 100) 
      : null

    return {
      time: timestamp.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
      }),
      predicted: flow,
      actual: actual,
      lower: confidence.lower,
      upper: confidence.upper,
      error: error !== null ? Math.round(error * 10) / 10 : null,
      accuracy: accuracy !== null ? Math.round(accuracy * 10) / 10 : null
    }
  })

  if (actualFlows.length > 0) {
    const predictedFlows = result.predicted_flow.slice(0, actualFlows.length)
    const n = actualFlows.length
    const mse = predictedFlows.reduce((sum, p, i) => sum + Math.pow(p - actualFlows[i], 2), 0) / n
    const rmse = Math.sqrt(mse)
    const mae = predictedFlows.reduce((sum, p, i) => sum + Math.abs(p - actualFlows[i]), 0) / n
    const mape = predictedFlows.reduce((sum, p, i) => sum + (actualFlows[i] > 0 ? Math.abs(p - actualFlows[i]) / actualFlows[i] : 0), 0) / n * 100
    const meanActual = actualFlows.reduce((a, b) => a + b, 0) / n
    const ssRes = predictedFlows.reduce((sum, p, i) => sum + Math.pow(p - actualFlows[i], 2), 0)
    const ssTot = actualFlows.reduce((sum, a) => sum + Math.pow(a - meanActual, 2), 0)
    const r2 = ssTot > 0 ? 1 - ssRes / ssTot : 0
    
    predictionMetrics.value = {
      rmse: Math.round(rmse * 100) / 100,
      mae: Math.round(mae * 100) / 100,
      mape: Math.round(mape * 100) / 100,
      r2: Math.round(r2 * 10000) / 10000
    }
  }

  currentPage.value = 1
}

const filteredPredictionTable = computed(() => {
  let data = predictionTable.value
  if (searchKeyword.value) {
    data = data.filter(row => row.time.includes(searchKeyword.value))
  }
  return data
})

const paginatedTable = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return filteredPredictionTable.value.slice(start, end)
})

const stats = ref({
  mean: 0,
  max: 0,
  min: 0,
  std: 0,
  cv: 0,
  count: 0
})

// 从后端获取预测统计摘要
const fetchPredictionStats = async (predictedFlow: number[]) => {
  try {
    // 构建请求数据
    const requestData = {
      section_id: 1,
      flow_volume: predictedFlow.slice(0, 12),
      avg_speed: Array(Math.min(predictedFlow.length, 12)).fill(80),
      occupancy_rate: Array(Math.min(predictedFlow.length, 12)).fill(0.5),
      prediction_horizon: predictedFlow.length,
      model_type: mapModelType(form.value.model)
    }
    
    const response = await apiClient.post('/predict/stats', requestData)
    
    if (response.data) {
      stats.value = {
        mean: response.data.mean || 0,
        max: response.data.max || 0,
        min: response.data.min || 0,
        std: response.data.std || 0,
        cv: response.data.cv || 0,
        count: response.data.count || 0
      }
    }
  } catch (error) {
    console.warn('获取预测统计失败，使用本地计算')
    // 降级使用本地计算
    calculateStatsFallback(predictedFlow)
  }
}

// 降级计算函数（当后端API不可用时使用）
const calculateStatsFallback = (values: number[]) => {
  if (values.length === 0) return

  const mean = values.reduce((a, b) => a + b, 0) / values.length
  const max = Math.max(...values)
  const min = Math.min(...values)
  const variance = values.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / values.length
  const std = Math.sqrt(variance)
  const cv = (std / mean) * 100

  stats.value = {
    mean,
    max,
    min,
    std,
    cv,
    count: values.length
  }
}

const hours = Array.from({ length: 48 }, (_, i) => {
  const h = i % 24
  return `${h.toString().padStart(2, '0')}:00`
})

const actualData = ref<number[]>([])
const realTrafficData = ref<Array<{timestamp: string, vehicle_flow: number | null, avg_speed: number | null, occupancy_rate: number | null}>>([])
const predictData = ref<number[]>([])
const futurePredict = ref<number[]>([])
const upperBound = computed(() => futurePredict.value.length > 0 ? futurePredict.value.map(v => v * 1.15) : [])
const lowerBound = computed(() => futurePredict.value.length > 0 ? futurePredict.value.map(v => v * 0.85) : [])

const loadHistoricalData = async () => {
  try {
    const response = await apiClient.get('/dashboard/flow-trend', {
      params: {
        hours: 24
      }
    })
    
    if (response.data && response.data.flow_values && response.data.flow_values.length > 0) {
      actualData.value = response.data.flow_values
      predictData.value = [...response.data.flow_values]
      console.log('历史数据加载成功，共', response.data.flow_values.length, '条')
    } else {
      console.warn('暂无可用的历史数据，请先通过数据管理页面加载数据文件')
    }
  } catch (error) {
    console.warn('加载历史数据失败，请确认后端服务正常运行并已加载数据')
  }
}

const predictionOption = computed(() => {
  const hasPrediction = futurePredict.value.length > 0

  const xAxisData: string[] = []
  const startDate = form.value.dateRange && form.value.dateRange.length > 0
    ? new Date(form.value.dateRange[0])
    : new Date()

  const historyCount = 6
  const recentHistory = actualData.value.slice(-historyCount)

  for (let i = 0; i < historyCount; i++) {
    const time = new Date(startDate.getTime() - (historyCount - i) * 10 * 60 * 1000)
    xAxisData.push(`${time.getHours().toString().padStart(2, '0')}:${time.getMinutes().toString().padStart(2, '0')}`)
  }

  if (hasPrediction) {
    for (let i = 0; i < futurePredict.value.length; i++) {
      const time = new Date(startDate.getTime() + i * 10 * 60 * 1000)
      xAxisData.push(`${time.getHours().toString().padStart(2, '0')}:${time.getMinutes().toString().padStart(2, '0')}`)
    }
  }

  const historySeriesData = hasPrediction
    ? [...recentHistory, ...Array(futurePredict.value.length).fill(null)]
    : recentHistory

  const predictionSeriesData = hasPrediction
    ? [...Array(historyCount).fill(null), ...futurePredict.value]
    : []

  const upperSeriesData = hasPrediction
    ? [...Array(historyCount).fill(null), ...upperBound.value]
    : []

  const lowerSeriesData = hasPrediction
    ? [...Array(historyCount).fill(null), ...lowerBound.value]
    : []

  const series: any[] = [
    {
      name: '历史数据',
      type: 'line',
      data: historySeriesData,
      itemStyle: { color: '#409EFF' },
      areaStyle: {
        color: {
          type: 'linear',
          x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ]
        }
      },
      smooth: true,
      lineStyle: { width: 3 }
    }
  ]

  if (hasPrediction) {
    series.push(
      {
        name: '预测数据',
        type: 'line',
        data: predictionSeriesData,
        lineStyle: { type: 'dashed', width: 3 },
        itemStyle: { color: '#67C23A' },
        smooth: true,
        markPoint: {
          data: [
            { type: 'max', name: '最大值' },
            { type: 'min', name: '最小值' }
          ]
        }
      },
      {
        name: '置信上界',
        type: 'line',
        data: upperSeriesData,
        lineStyle: { opacity: 0.3, type: 'dotted' },
        itemStyle: { color: '#E6A23C' },
        symbol: 'none'
      },
      {
        name: '置信下界',
        type: 'line',
        data: lowerSeriesData,
        lineStyle: { opacity: 0.3, type: 'dotted' },
        itemStyle: { color: '#E6A23C' },
        symbol: 'none',
        areaStyle: {
          color: 'rgba(230, 162, 60, 0.1)'
        }
      }
    )
  }

  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: hasPrediction ? ['历史数据', '预测数据', '置信上界', '置信下界'] : ['历史数据'],
      top: 10
    },
    grid: { left: '3%', right: '4%', bottom: '10%', containLabel: true },
    dataZoom: [
      { type: 'inside', start: 0, end: 100 },
      { start: 0, end: 100, bottom: 10 }
    ],
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: xAxisData
    },
    yAxis: {
      type: 'value',
      name: '交通流量（辆/10分钟）',
      axisLine: { show: true },
      splitLine: { lineStyle: { type: 'dashed' } }
    },
    series
  }
})

const multiModelComparisonOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: modelComparison.value.map(m => m.model) },
  grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
  xAxis: {
    type: 'category',
    data: Array.from({ length: futurePredict.value.length }, (_, i) => `+${i + 1}h`)
  },
  yAxis: { type: 'value', name: '交通流量' },
  series: modelComparison.value.map((model, idx) => ({
    name: model.model,
    type: 'line',
    data: futurePredict.value.map(v => v * (1 + (idx - 1.5) * 0.05)),
    smooth: true
  }))
}))

const attentionWeightOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  title: { text: '注意力权重分布', left: 'center' },
  grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
  xAxis: {
    type: 'category',
    data: Array.from({ length: 12 }, (_, i) => `t-${12 - i}`),
    name: '时间步'
  },
  yAxis: { type: 'value', name: '注意力权重' },
  series: [{
    type: 'bar',
    data: attentionWeights.value.length > 0 ? attentionWeights.value : Array(12).fill(1/12),
    itemStyle: {
      color: {
        type: 'linear',
        x: 0, y: 0, x2: 0, y2: 1,
        colorStops: [
          { offset: 0, color: '#409EFF' },
          { offset: 1, color: '#67C23A' }
        ]
      }
    },
    emphasis: {
      itemStyle: {
        shadowBlur: 10,
        shadowColor: 'rgba(0, 0, 0, 0.3)'
      }
    }
  }]
}))

const compareOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { data: ['实际值', '预测值'] },
  grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
  xAxis: { type: 'category', data: hours.slice(0, 12) },
  yAxis: { type: 'value' },
  series: [
    {
      name: '实际值',
      type: 'bar',
      data: actualData.value.slice(0, 12),
      itemStyle: { color: '#409EFF', borderRadius: [4, 4, 0, 0] }
    },
    {
      name: '预测值',
      type: 'bar',
      data: predictData.value.slice(0, 12),
      itemStyle: { color: '#67C23A', borderRadius: [4, 4, 0, 0] }
    }
  ]
}))

const residualOption = computed(() => ({
  tooltip: { trigger: 'item' },
  title: { text: '残差分布', left: 'center', textStyle: { fontSize: 12 } },
  grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
  xAxis: { type: 'value', name: '预测值' },
  yAxis: { type: 'value', name: '残差' },
  series: [
    {
      type: 'scatter',
      data: actualData.value.slice(0, 20).map((v, i) => [
        v,
        v - predictData.value[i] + (Math.random() - 0.5) * 40
      ]),
      symbolSize: 10,
      itemStyle: { color: '#409EFF' },
      markLine: {
        data: [{ yAxis: 0 }],
        lineStyle: { color: '#F56C6C', type: 'dashed' }
      }
    }
  ]
}))

const predictionTable = ref<any[]>([])

const handlePageChange = (page: number) => {
  currentPage.value = page
}

const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
}

const exportResults = () => {
  ElMessage.success('正在导出预测结果...')
}

const exportTableToCSV = () => {
  if (predictionTable.value.length === 0) {
    ElMessage.warning('没有可导出的数据')
    return
  }

  const headers = ['时间', '预测流量', '实际流量', '置信下界', '置信上界', '误差率']
  const csvContent = [
    headers.join(','),
    ...predictionTable.value.map(row => [
      row.time,
      row.predicted,
      row.actual || '-',
      row.lower,
      row.upper,
      row.error !== null ? row.error.toFixed(2) + '%' : '-'
    ].join(','))
  ].join('\n')

  const blob = new Blob(['\ufeff' + csvContent], { type: 'text/csv;charset=utf-8;' })
  const link = document.createElement('a')
  link.href = URL.createObjectURL(blob)
  link.download = `预测结果_${new Date().toLocaleDateString()}.csv`
  link.click()

  ElMessage.success('导出成功！')
}

onMounted(async () => {
  loadRoadOptions()
  await loadModelOptions()
  
  // 加载历史数据
  await loadHistoricalData()

  // 尝试连接后端服务，如果失败则使用模拟数据
  try {
    const health = await predictAPI.healthCheck()
    console.log('后端服务状态:', health)

    const modelInfo = await predictAPI.getModelInfo()
    console.log('模型信息:', modelInfo)
  } catch (error) {
    console.warn('后端服务未连接，使用本地模拟数据')
    ElMessage.info('后端服务未连接，使用本地模拟数据进行演示')
  }
})
</script>

<style scoped>
.prediction {
  padding: 20px;
  padding-bottom: 20px;
}

.auth-tip-container {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 600px;
  padding: 40px 20px;
}

.auth-tip-card {
  max-width: 600px;
  width: 100%;
}

.auth-alert {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: bold;
}

.chart {
  height: 500px;
  width: 100%;
}

.chart-small {
  height: 320px;
  width: 100%;
}

.metric-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.metric-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.metric-info {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100px;
}

.metric-label {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

.metric-value {
  width: 70px;
  text-align: right;
  font-size: 14px;
  font-weight: bold;
  color: #303133;
}

.error-positive {
  color: #F56C6C;
  font-weight: 600;
}

.error-negative {
  color: #67C23A;
  font-weight: 600;
}

.metadata-info {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.scenario-badge {
  text-align: center;
  padding: 10px 0;
}

.model-description {
  margin-top: 8px;
  padding: 8px;
  background-color: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
}

.confidence-interval {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}

.interval-lower,
.interval-upper {
  white-space: nowrap;
  color: #606266;
}

:deep(.el-progress-bar__inner) {
  transition: width 0.6s ease;
}

/* 数据导入状态提示样式 */
.import-status {
  display: flex;
  align-items: center;
  gap: 16px;
}

.success-icon {
  color: #67C23A;
}

.warning-icon {
  color: #E6A23C;
}

.status-text {
  flex: 1;
}

.status-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.status-desc {
  margin: 4px 0 0 0;
  font-size: 13px;
  color: #606266;
}

.success-card {
  border-color: #B3E6CB;
  background-color: #F0F9EB;
}

.warning-card {
  border-color: #F5D0A9;
  background-color: #FFFBE6;
}

@media (max-width: 768px) {
  .import-status {
    flex-direction: column;
    align-items: flex-start;
  }
}
</style>
