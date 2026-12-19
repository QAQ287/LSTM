import apiClient from './interceptor'

export interface PredictionRequest {
  section_id: number
  flow_volume: number[]
  avg_speed: number[]
  occupancy_rate: number[]
  prediction_horizon?: number
  model_type?: 'ensemble' | 'lstm' | 'gru'
}

export interface ConfidenceInterval {
  lower: number
  upper: number
  confidence_level: number
}

export interface PredictionResponse {
  predicted_flow: number[]
  predicted_speed: number[]
  confidence_intervals: ConfidenceInterval[]
  timestamps: string[]
  model_info: {
    architecture: string
    sequence_length: number
    input_features: string[]
    device: string
    model_type: string
  }
  request_id?: number
  batch_id?: number
}

// 预测批次响应
export interface PredictionBatch {
  batch_id: number
  request_id: number
  section_id: number
  model_type: string
  prediction_horizon: number
  start_time?: string
  end_time?: string
  total_predictions: number
  avg_predicted_flow: number
  max_predicted_flow: number
  min_predicted_flow: number
  status: string
  verified_count: number
  avg_accuracy?: number
  created_at: string
}

// 预测批次列表响应
export interface PredictionBatchListResponse {
  data: PredictionBatch[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// 预测结果项
export interface PredictionResultItem {
  result_id: number
  request_id: number
  section_id: number
  prediction_timestamp: string
  predicted_flow?: number
  predicted_speed?: number
  confidence_lower?: number
  confidence_upper?: number
  confidence_level?: number
  actual_flow?: number
  actual_speed?: number
  prediction_error?: number
  prediction_error_percent?: number
  prediction_accuracy?: number
  model_type?: string
  model_version?: string
  verified_at?: string
}

// 预测结果列表响应
export interface PredictionResultListResponse {
  data: PredictionResultItem[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

// 预测准确率统计
export interface PredictionAccuracyStats {
  total_verified: number
  avg_accuracy: number
  avg_mae: number
  avg_mape: number
  min_accuracy?: number
  max_accuracy?: number
}

export interface ModelInfo {
  models: Array<{
    name: string
    type: string
    architecture: string
    input_features: string[]
    output_feature: string
    sequence_length: number
    total_parameters: number
    hidden_size: number
    num_layers: number
    use_attention: boolean
    performance: {
      rmse: number
      mae: number
      mape: number
      r2: number
    }
  }>
  ensemble: {
    enabled: boolean
    weights: number[]
    strategy: string
  }
}

export const predictAPI = {
  async predict(data: PredictionRequest): Promise<PredictionResponse> {
    const response = await apiClient.post<PredictionResponse>('/predict', data)
    return response.data
  },

  async getModelInfo(): Promise<ModelInfo> {
    const response = await apiClient.get<ModelInfo>('/model/info')
    return response.data
  },

  async healthCheck(): Promise<{
    status: string
    lstm_model_loaded: boolean
    gru_model_loaded: boolean
    ensemble_loaded: boolean
    device: string
  }> {
    const response = await apiClient.get('/health')
    return response.data
  },

  async getPredictionBatches(params: {
    section_id?: number
    start_time?: string
    end_time?: string
    model_type?: string
    page?: number
    page_size?: number
  }): Promise<PredictionBatchListResponse> {
    const response = await apiClient.get<PredictionBatchListResponse>('/prediction/batches', { params })
    return response.data
  },

  async getPredictionResults(params: {
    batch_id?: number
    section_id?: number
    start_time?: string
    end_time?: string
    verified_only?: boolean
    page?: number
    page_size?: number
  }): Promise<PredictionResultListResponse> {
    const response = await apiClient.get<PredictionResultListResponse>('/prediction/results', { params })
    return response.data
  },

  async verifyPredictionResults(params: {
    batch_id?: number
    section_id?: number
    start_time?: string
    end_time?: string
  }): Promise<{
    success: boolean
    verified_count: number
    avg_accuracy?: number
    message: string
  }> {
    const response = await apiClient.post('/prediction/verify', null, { params })
    return response.data
  },

  async getPredictionAccuracyStats(params: {
    section_id?: number
    model_type?: string
    days?: number
  }): Promise<PredictionAccuracyStats> {
    const response = await apiClient.get<PredictionAccuracyStats>('/prediction/accuracy-stats', { params })
    return response.data
  },

  async startScheduler(): Promise<{
    success: boolean
    message: string
    is_running: boolean
    interval_minutes?: number
  }> {
    const response = await apiClient.post('/scheduler/start')
    return response.data
  },

  async stopScheduler(): Promise<{
    success: boolean
    message: string
    is_running: boolean
  }> {
    const response = await apiClient.post('/scheduler/stop')
    return response.data
  },

  async getSchedulerStatus(): Promise<{
    success: boolean
    is_running: boolean
    interval_minutes: number
    message: string
  }> {
    const response = await apiClient.get('/scheduler/status')
    return response.data
  }
}

export default apiClient