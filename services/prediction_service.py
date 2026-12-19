
"""
交通流量预测服务（仅支持1小时间隔数据）
提供模型加载、预测等功能
"""
import sys
import os
from typing import Dict, List, Optional, Any
import pandas as pd
import numpy as np
import torch
import joblib
from datetime import datetime, timedelta
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import LSTMTrafficPredictor, GRUTrafficPredictor, EnsemblePredictor, TrafficFlowData, RoadSection
from models.enhanced_data_processor import EnhancedTrafficDataProcessor
from .base_service import IPredictionService
from .memory_data_store import memory_store
from database import get_db


class PredictionService(IPredictionService):
    """预测服务类"""
    
    def __init__(self):
        self._is_initialized = False
        self.lstm_model = None
        self.gru_model = None
        self.ensemble_predictor = None
        self.feature_scaler = None
        self.target_scaler = None
        self.feature_columns = []
        self.seq_length = 6
        self.device = None
        self.processor = None
        self._historical_df = None
        self._df_featured = None
        self._X_scaled = None
    
    def initialize(self, model_path: str = None) -> None:
        try:
            print("=" * 70)
            print("初始化预测服务...")
            print("=" * 70)
            
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            print(f"使用设备: {self.device}")
            
            # 如果未指定路径，使用项目根目录（当前文件的上两级目录）
            if model_path is None:
                model_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            
            scaler_path = os.path.join(model_path, 'scaler_params.pkl')
            if not os.path.exists(scaler_path):
                raise FileNotFoundError(f"Scaler文件不存在: {scaler_path}")
            
            scaler_params = joblib.load(scaler_path)
            self.feature_scaler = scaler_params['feature_scaler']
            self.target_scaler = scaler_params['target_scaler']
            self.feature_columns = scaler_params['feature_columns']
            self.seq_length = scaler_params['seq_length']
            self.prediction_horizon = scaler_params.get('prediction_horizon', 1)

            if len(self.feature_columns) == 0:
                raise ValueError(
                    "scaler_params.pkl 中 feature_columns 为空！"
                    "请重新运行训练脚本生成正确的 scaler 文件。"
                )
            if not hasattr(self.feature_scaler, 'center_') or self.feature_scaler.center_ is None:
                raise ValueError("feature_scaler 未拟合，无法用于预测！")
            if len(self.feature_columns) != self.feature_scaler.center_.shape[0]:
                raise ValueError(
                    f"feature_columns 数量({len(self.feature_columns)}) "
                    f"与 scaler 拟合维度({self.feature_scaler.center_.shape[0]})不一致！"
                )

            print(f"Scaler参数加载成功: {scaler_path}")
            print(f"  特征列数量: {len(self.feature_columns)}")
            print(f"  序列长度: {self.seq_length}")
            
            # 加载历史数据（从CSV文件）
            print("\n加载历史数据...")
            self.processor = EnhancedTrafficDataProcessor(
                feature_columns=[],
                target_column='vehicle_flow',
                seq_length=self.seq_length
            )

            data_path = os.path.join(model_path, 'dataset/traffic_data_1h_12days.csv')
            if not os.path.exists(data_path):
                raise FileNotFoundError(
                    f"1小时数据文件不存在: {data_path}\n"
                    f"请先运行 python data_crawler.py 生成1小时间隔数据。\n"
                    f"本模型仅支持1小时间隔数据。"
                )
            combined_raw = self.processor.load_and_clean_data(data_path)
            print(f"1小时CSV数据: {len(combined_raw)} 条记录")

            if not combined_raw.empty:
                self._historical_df = combined_raw.copy()
                self._df_featured = self.processor.feature_engineering(combined_raw)

                X_df = self._df_featured[self.feature_columns].values.astype(float)
                self._X_scaled = self.feature_scaler.transform(X_df)

                print(f"历史数据加载成功: {len(self._df_featured)} 条记录")
            else:
                print(f"[WARN] 无法加载历史数据")
            
            # 加载1小时级短时序模型
            lstm_path = os.path.join(model_path, 'best_LSTMTrafficPredictor.pth')
            gru_path = os.path.join(model_path, 'best_GRUTrafficPredictor.pth')

            if os.path.exists(lstm_path):
                self.lstm_model = LSTMTrafficPredictor(
                    input_size=len(self.feature_columns),
                    hidden_size=128,
                    num_layers=2,
                    output_size=self.prediction_horizon,
                    dropout=0.2,
                    use_attention=True
                )
                self.lstm_model.load_state_dict(torch.load(lstm_path, map_location=self.device, weights_only=True))
                self.lstm_model = self.lstm_model.to(self.device)
                self.lstm_model.eval()
                print(f"LSTM模型加载成功: {lstm_path}")

            if os.path.exists(gru_path):
                self.gru_model = GRUTrafficPredictor(
                    input_size=len(self.feature_columns),
                    hidden_size=128,
                    num_layers=2,
                    output_size=self.prediction_horizon,
                    dropout=0.2,
                    use_attention=True
                )
                self.gru_model.load_state_dict(torch.load(gru_path, map_location=self.device, weights_only=True))
                self.gru_model = self.gru_model.to(self.device)
                self.gru_model.eval()
                print(f"GRU模型加载成功: {gru_path}")
            
            if self.lstm_model and self.gru_model:
                self.ensemble_predictor = EnsemblePredictor([self.lstm_model, self.gru_model])
                print("集成预测器初始化成功")

            self._is_initialized = True
            print("\n" + "=" * 70)
            print("预测服务初始化成功")
            print("=" * 70)
            
        except Exception as e:
            print(f"初始化失败: {e}")
            import traceback
            traceback.print_exc()
            self._is_initialized = False
    
    def is_initialized(self) -> bool:
        return self._is_initialized
    
    def get_status(self) -> Dict[str, Any]:
        return {
            'initialized': self._is_initialized,
            'lstm_loaded': self.lstm_model is not None,
            'gru_loaded': self.gru_model is not None,
            'ensemble_available': self.ensemble_predictor is not None,
            'device': str(self.device) if self.device else None,
            'feature_columns_count': len(self.feature_columns)
        }

    def reload_data(self) -> Dict[str, Any]:
        """重新从内存和CSV加载历史数据"""
        try:
            db_df = self._load_from_memory()
            if db_df.empty:
                db_df = self._load_from_database()
            csv_df = pd.DataFrame()
            data_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                     'dataset/traffic_data_10min_12days.csv')
            if os.path.exists(data_path):
                csv_df = self.processor.load_and_clean_data(data_path) if self.processor else pd.DataFrame()

            all_parts = []
            if not csv_df.empty:
                all_parts.append(csv_df)
            if not db_df.empty:
                all_parts.append(db_df)

            if all_parts:
                combined_raw = pd.concat(all_parts, ignore_index=True)
                combined_raw = combined_raw.drop_duplicates(subset=['timestamp', 'road_name'], keep='last')
                combined_raw = combined_raw.sort_values('timestamp').reset_index(drop=True)
            else:
                combined_raw = pd.DataFrame()

            if not combined_raw.empty:
                self._historical_df = combined_raw.copy()
                if self.processor:
                    self._df_featured = self.processor.feature_engineering(combined_raw)
                    X_df = self._df_featured[self.feature_columns].values.astype(float)
                    self._X_scaled = self.feature_scaler.transform(X_df)
                print(f"数据重新加载成功: {len(self._df_featured)} 条记录")
                return {'success': True, 'record_count': len(self._df_featured),
                        'db_count': len(db_df), 'csv_count': len(csv_df)}
            else:
                print("警告: 没有找到任何数据")
                return {'success': False, 'record_count': 0, 'message': '没有找到任何数据'}

        except Exception as e:
            print(f"重新加载数据失败: {e}")
            import traceback
            traceback.print_exc()
            return {'success': False, 'error': str(e)}
    
    def _load_from_database(self) -> pd.DataFrame:
        """从数据库加载交通流量数据（使用MySQL）"""
        try:
            # 使用数据库连接池获取会话
            db_gen = get_db()
            db = next(db_gen)
            
            # 查询所有交通流量数据
            results = db.query(TrafficFlowData).all()
            
            if not results:
                db.close()
                return pd.DataFrame()
            
            section_ids = set(r.section_id for r in results)
            road_sections = db.query(RoadSection).filter(
                RoadSection.section_id.in_(section_ids)
            ).all() if section_ids else []
            road_name_map = {s.section_id: s.road_name for s in road_sections}
            
            # 转换为DataFrame
            data = []
            for row in results:
                timestamp_val = None
                date_val = None
                hour_val = None
                dow_val = None
                month_val = None
                day_name_val = None
                
                if row.timestamp:
                    try:
                        timestamp_val = pd.to_datetime(row.timestamp)
                        date_val = timestamp_val.strftime('%Y-%m-%d')
                        hour_val = timestamp_val.hour
                        dow_val = timestamp_val.dayofweek
                        month_val = timestamp_val.month
                        day_name_val = timestamp_val.day_name()
                    except:
                        pass
                
                data.append({
                    'id': row.data_id,
                    'section_id': row.section_id,
                    'timestamp': timestamp_val,
                    'flow_volume': row.flow_volume,
                    'avg_speed': row.avg_speed,
                    'occupancy_rate': row.occupancy_rate,
                    'vehicle_count': row.vehicle_count,
                    'congestion_index': row.congestion_index,
                    'is_peak_hour': 1 if row.is_peak_hour else 0,
                    'is_weekend': 1 if row.is_weekend else 0,
                    'weather': row.weather_condition if row.weather_condition else 'Unknown',
                    'road_name': road_name_map.get(row.section_id, 'Metro_Interstate_Highway'),
                    'vehicle_flow': row.flow_volume if row.flow_volume else 0,
                    'date': date_val,
                    'hour': hour_val,
                    'day_of_week': dow_val,
                    'month': month_val,
                    'day_name': day_name_val,
                })
            
            db.close()
            
            df = pd.DataFrame(data)
            
            # 确保必要字段存在
            required_columns = ['timestamp', 'vehicle_flow', 'avg_speed', 'occupancy_rate', 
                              'vehicle_count', 'is_weekend', 'is_peak_hour', 'weather', 
                              'road_name', 'date', 'hour', 'day_of_week', 'month', 'day_name']
            for col in required_columns:
                if col not in df.columns:
                    df[col] = np.nan
            
            # 处理缺失的时间字段
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.dropna(subset=['timestamp', 'vehicle_flow']).sort_values('timestamp').reset_index(drop=True)
            
            print(f"数据库数据: {len(df)} 条记录")
            return df
            
        except Exception as e:
            print(f"从数据库加载数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()
    
    def _load_from_memory(self) -> pd.DataFrame:
        """从内存数据存储加载交通流量数据"""
        try:
            info = memory_store.get_info()
            if not info.get('has_data'):
                return pd.DataFrame()
            
            df = memory_store.get_dataframe()
            if df.empty:
                return pd.DataFrame()
            
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.dropna(subset=['timestamp', 'vehicle_flow']).sort_values('timestamp').reset_index(drop=True)
            
            print(f"内存数据: {len(df)} 条记录")
            return df
            
        except Exception as e:
            print(f"从内存加载数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()
    
    def predict(self, input_data: Dict[str, List[float]],
                prediction_horizon: int = 3,
                model_type: str = "ensemble",
                start_time: Optional[str] = None) -> Dict[str, Any]:
        """
        执行交通流量预测

        Args:
            input_data: 输入数据
            prediction_horizon: 预测未来多少步（1小时/步，默认3=3小时）
            model_type: 模型类型
            start_time: 起始时间
        """
        if not self._is_initialized:
            raise RuntimeError("预测服务未初始化")
        if len(self.feature_columns) == 0:
            raise RuntimeError(
                "feature_columns 为空，无法执行预测！"
                "请检查 scaler_params.pkl 是否完整，或重新运行训练脚本。"
            )

        try:
            flow_data = np.array(input_data.get('flow_volume', input_data.get('vehicle_flow', [])))
            avg_speed = np.array(input_data.get('avg_speed', []))
            occupancy_rate = np.array(input_data.get('occupancy_rate', []))
            
            if start_time:
                current_time = pd.to_datetime(start_time)
            else:
                current_time = pd.to_datetime(datetime.now())
            
            # 如果提供了输入数据，将其与历史数据合并进行特征工程
            if len(flow_data) > 0:
                input_df = pd.DataFrame()
                timestamps = []
                flows = []
                speeds = []
                occupancies = []

                for i in range(len(flow_data)):
                    ts = current_time - pd.Timedelta(minutes=(len(flow_data)-1 - i) * 10)
                    timestamps.append(ts)
                    flows.append(flow_data[i])
                    speeds.append(avg_speed[i] if i < len(avg_speed) else 80)
                    occupancies.append(occupancy_rate[i] if i < len(occupancy_rate) else 1.0)

                input_df['timestamp'] = timestamps
                input_df['vehicle_flow'] = flows
                input_df['avg_speed'] = speeds
                input_df['occupancy_rate'] = occupancies
                input_df['vehicle_count'] = input_df['vehicle_flow'] * 0.01
                input_df['is_weekend'] = input_df['timestamp'].dt.dayofweek >= 5
                input_df['is_peak_hour'] = input_df['timestamp'].apply(
                    lambda ts: 1 if (7 <= ts.hour <= 9 or 17 <= ts.hour <= 19) else 0
                )
                input_df['weather'] = 'Unknown'
                input_df['road_name'] = 'Metro_Interstate_Highway'
                input_df['date'] = input_df['timestamp'].dt.strftime('%Y-%m-%d')
                input_df['hour'] = input_df['timestamp'].dt.hour
                input_df['day_of_week'] = input_df['timestamp'].dt.dayofweek
                input_df['month'] = input_df['timestamp'].dt.month
                input_df['day_name'] = input_df['timestamp'].dt.day_name()

                earliest_input_time = input_df['timestamp'].min()

                # 优先从内存获取用户导入的数据
                db_hist_df = self._load_from_memory()
                if db_hist_df.empty:
                    db_hist_df = self._load_from_database()
                if not db_hist_df.empty:
                    db_hist_df['timestamp'] = pd.to_datetime(db_hist_df['timestamp'])

                # 合并内存/数据库数据与启动时加载的CSV数据
                all_hist_parts = []
                if self._historical_df is not None and not self._historical_df.empty:
                    self._historical_df['timestamp'] = pd.to_datetime(self._historical_df['timestamp'])
                    all_hist_parts.append(self._historical_df)
                if not db_hist_df.empty:
                    all_hist_parts.append(db_hist_df)

                if all_hist_parts:
                    all_historical = pd.concat(all_hist_parts, ignore_index=True)
                    all_historical = all_historical.drop_duplicates(subset=['timestamp', 'road_name'], keep='last')
                    all_historical = all_historical.sort_values('timestamp').reset_index(drop=True)
                else:
                    all_historical = pd.DataFrame()

                hist_raw = all_historical.copy() if not all_historical.empty else pd.DataFrame()

                print(f"最早输入时间: {earliest_input_time}")
                print(f"全部历史数据: {len(all_historical)} 条")

                if not hist_raw.empty:
                    hist_raw = hist_raw[hist_raw['timestamp'] < earliest_input_time].copy()
                    print(f"过滤后（早于预测起始时间）: {len(hist_raw)} 条")

                if len(hist_raw) == 0:
                    print("警告: 无足哆历史数据，仅使用输入数据")
                    hist_raw = pd.DataFrame()

                needed_for_lag = 168 + self.seq_length
                if len(hist_raw) > needed_for_lag:
                    hist_raw = hist_raw.tail(needed_for_lag)
                    print(f"截取最近 {needed_for_lag} 条历史数据")

                # 确定共同的列
                if not hist_raw.empty:
                    common_columns = [col for col in hist_raw.columns if col in input_df.columns]
                else:
                    common_columns = list(input_df.columns)

                if not hist_raw.empty:
                    hist_raw = hist_raw[common_columns]
                input_df = input_df[common_columns]

                if not hist_raw.empty:
                    combined_df = pd.concat([hist_raw, input_df], ignore_index=True)
                else:
                    combined_df = input_df.copy()
                combined_df = combined_df.sort_values('timestamp').reset_index(drop=True)

                print(f"历史数据: {len(hist_raw)} 条, 输入数据: {len(input_df)} 条, 合并后: {len(combined_df)} 条")

                df_feat = self._predict_feature_engineering(combined_df.copy())

                print(f"特征工程后数据量: {len(df_feat)} 条")

                if len(df_feat) == 0:
                    raise ValueError("特征工程后数据为空，请提供更多历史数据")

                features = df_feat[self.feature_columns].values.astype(float)
                features_scaled = self.feature_scaler.transform(features)

                if len(features_scaled) < self.seq_length:
                    pad_length = self.seq_length - len(features_scaled)
                    pad = np.tile(features_scaled[0], (pad_length, 1))
                    input_sequence = np.vstack([pad, features_scaled])
                else:
                    input_sequence = features_scaled[-self.seq_length:]

                last_features_unscaled = self.feature_scaler.inverse_transform(input_sequence)
                flow_history = list(last_features_unscaled[:, self.feature_columns.index('vehicle_flow')])
            
            else:
                # 如果没有输入数据或没有历史数据，使用历史数据中的位置
                if start_time and self._df_featured is not None:
                    time_diffs = abs(self._df_featured['timestamp'] - current_time)
                    current_idx = time_diffs.idxmin()
                    
                    if current_idx < self.seq_length:
                        raise ValueError(f"数据不足，需要至少{self.seq_length * 10}分钟的历史数据")
                    
                    input_sequence = self._X_scaled[current_idx - self.seq_length : current_idx]
                    last_features_unscaled = self.feature_scaler.inverse_transform(input_sequence)
                    flow_history = list(last_features_unscaled[:, self.feature_columns.index('vehicle_flow')])
                else:
                    raise ValueError("需要提供输入数据或起始时间")
            
            # 选择模型
            use_ensemble = False
            model_for_prediction = None
            
            if model_type == "lstm" and self.lstm_model:
                model_for_prediction = self.lstm_model
            elif model_type == "gru" and self.gru_model:
                model_for_prediction = self.gru_model
            elif model_type == "ensemble" and self.ensemble_predictor:
                use_ensemble = True
            elif self.ensemble_predictor:
                use_ensemble = True
            elif self.lstm_model:
                model_for_prediction = self.lstm_model
            elif self.gru_model:
                model_for_prediction = self.gru_model
            else:
                raise ValueError("没有可用的模型")
            
            # 执行预测
            predictions = []
            
            if self.prediction_horizon > 1:
                with torch.no_grad():
                    X_input = input_sequence.reshape(1, self.seq_length, -1)
                    
                    if use_ensemble:
                        output_np = self.ensemble_predictor.predict(X_input)
                    else:
                        X_tensor = torch.FloatTensor(X_input).to(self.device)
                        output_np = model_for_prediction(X_tensor).cpu().numpy()
                    
                    multi_pred_scaled = output_np[0]
                    multi_pred = self.target_scaler.inverse_transform(
                        multi_pred_scaled.reshape(-1, 1)).flatten()
                    predictions = list(multi_pred[:prediction_horizon])
            else:
                current_seq_ar = input_sequence.copy()
                current_features_unscaled = last_features_unscaled.copy()
                
                for i in range(prediction_horizon):
                    next_ts = current_time + pd.Timedelta(minutes=(i + 1) * 10)

                    with torch.no_grad():
                        X_input = current_seq_ar.reshape(1, self.seq_length, -1)

                        if use_ensemble:
                            output_np = self.ensemble_predictor.predict(X_input)
                            pred_scaled = output_np[0]
                        else:
                            X_tensor = torch.FloatTensor(X_input).to(self.device)
                            output = model_for_prediction(X_tensor)
                            pred_scaled = output.cpu().numpy()[0]

                        pred_val = float(self.target_scaler.inverse_transform(pred_scaled.reshape(-1, 1))[0, 0])
                        predictions.append(pred_val)
                    
                    flow_history.append(pred_val)
                    next_feat_unscaled = self._build_next_features(
                        current_features_unscaled[-1], flow_history, next_ts, pred_val)
                    
                    next_feat_scaled = self.feature_scaler.transform(next_feat_unscaled.reshape(1, -1))[0]
                    current_seq_ar = np.vstack([current_seq_ar[1:], next_feat_scaled.reshape(1, -1)])
                    current_features_unscaled = np.vstack([current_features_unscaled[1:], next_feat_unscaled.reshape(1, -1)])

            predictions_array = np.array(predictions).reshape(-1, 1)
            if self.processor:
                predictions_corrected = self.processor.correct_low_flow_prediction(predictions_array).flatten()
            else:
                predictions_corrected = predictions_array.flatten()

            predictions_smoothed = self._smooth_predictions(predictions_corrected)

            predictions_final = []
            # 从历史流量中选最近一个有效值作为回退
            fallback_values = [v for v in flow_history if not np.isnan(v)]
            if fallback_values:
                prev_value = fallback_values[-1]
            else:
                prev_value = 500
            
            for p in predictions_smoothed:
                if np.isnan(p):
                    predictions_final.append(max(0, min(int(round(prev_value)), 7280)))
                else:
                    val = int(round(float(p)))
                    predictions_final.append(max(0, min(val, 7280)))
                    prev_value = val
            
            start_pred_time = current_time
            timestamps = [(start_pred_time + pd.Timedelta(minutes=i * 10)).isoformat()
                         for i in range(prediction_horizon)]
            
            confidence_intervals = [{
                'lower': round(max(0, p * 0.9), 0),
                'upper': round(p * 1.1, 0),
                'confidence_level': 0.95
            } for p in predictions_final]
            
            return {
                'predicted_flow': predictions_final,
                'predicted_speed': [round(max(10, 80 - p * 0.005), 1) for p in predictions_final],
                'confidence_intervals': confidence_intervals,
                'timestamps': timestamps,
                'model_info': {
                    'model_type': model_type,
                    'architecture': 'LSTM+Attention' if model_type == 'lstm' else 'GRU+Attention' if model_type == 'gru' else 'LSTM+GRU Ensemble',
                    'sequence_length': self.seq_length,
                    'input_features': self.feature_columns,
                    'prediction_horizon': prediction_horizon,
                    'device': str(self.device)
                }
            }
            
        except Exception as e:
            print(f"预测失败: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def predict_with_progress(self, start_time: str, prediction_horizon: int = 3,
                              history_hours: int = 168, model_type: str = "ensemble",
                              section_id: Optional[int] = None):
        """
        统一预测流程（含实时进度），1小时级短时序预测。

        Args:
            start_time: 预测起始时间
            prediction_horizon: 预测步长（1小时/步，默认3=3小时）
            history_hours: 历史数据时长（小时）
            model_type: 模型类型（lstm/gru/ensemble）
            section_id: 路段ID

        Yields:
            dict: {"event": "progress"|"result"|"error"|"done", ...}
        """
        if not self._is_initialized:
            yield {"event": "error", "message": "预测服务未初始化"}
            return
        if len(self.feature_columns) == 0:
            yield {"event": "error", "message": "feature_columns 为空，请重新训练模型"}
            return

        try:
            # ========== 步骤0: 检查用户数据 ==========
            mem_df = self._load_from_memory()
            if mem_df.empty:
                mem_df = self._load_from_database()
            
            if mem_df.empty:
                yield {"event": "error", 
                       "message": "尚未加载数据文件，请先在「数据管理」页面上传CSV数据文件后再进行预测"}
                return

            # ========== 步骤1: 数据预处理 ==========
            yield {"event": "progress", "step": "数据预处理", "progress": 5,
                   "message": "正在查询数据..."}

            start_dt = pd.to_datetime(start_time)
            query_start = start_dt - timedelta(hours=history_hours)
            query_end = start_dt + timedelta(hours=prediction_horizon)

            if not mem_df.empty:
                mem_df['timestamp'] = pd.to_datetime(mem_df['timestamp'])

            all_hist_parts = []
            if not mem_df.empty:
                all_hist_parts.append(mem_df)

            if all_hist_parts:
                all_historical = pd.concat(all_hist_parts, ignore_index=True)
                all_historical = all_historical.drop_duplicates(subset=['timestamp', 'road_name'], keep='last')
                all_historical = all_historical.sort_values('timestamp').reset_index(drop=True)
            else:
                all_historical = pd.DataFrame()

            hist_raw = all_historical.copy() if not all_historical.empty else pd.DataFrame()

            if not hist_raw.empty:
                before_start = hist_raw[hist_raw['timestamp'] < start_dt].copy()
                if len(before_start) > 0:
                    hist_raw = before_start
                else:
                    hist_raw = hist_raw[hist_raw['timestamp'] >= start_dt].copy()

            if len(hist_raw) == 0:
                yield {"event": "error",
                       "message": "已加载的数据中找不到早于预测起始时间的历史数据，请确保上传的数据时间范围覆盖预测时段之前至少12小时"}
                return

            needed_for_lag = max(history_hours, 168) + 168
            if len(hist_raw) > needed_for_lag:
                hist_raw = hist_raw.tail(needed_for_lag)

            raw_count = len(hist_raw)
            yield {"event": "progress", "step": "数据预处理", "progress": 15,
                   "message": f"查询到 {raw_count} 条数据，正在清洗..."}

            if raw_count == 0:
                yield {"event": "error", "message": "暂无可用数据，请先在数据管理页面加载数据文件"}
                return

            if self.processor:
                hist_clean = self._clean_dataframe(hist_raw)
            else:
                hist_clean = hist_raw.copy()

            clean_count = len(hist_clean)
            yield {"event": "progress", "step": "数据预处理", "progress": 25,
                   "message": f"数据清洗完成，{raw_count} → {clean_count} 条"}

            # ========== 步骤2: 特征提取 ==========
            yield {"event": "progress", "step": "特征提取", "progress": 30,
                   "message": "正在进行特征工程..."}

            df_feat = self._predict_feature_engineering(hist_clean.copy())

            feat_count = len(df_feat)
            if feat_count == 0:
                yield {"event": "error", "message": "特征工程后数据为空，请提供更多历史数据"}
                return

            yield {"event": "progress", "step": "特征提取", "progress": 45,
                   "message": f"特征工程完成，生成 {len(df_feat.columns)} 个特征，{feat_count} 条记录"}

            features = df_feat[self.feature_columns].values.astype(float)
            features_scaled = self.feature_scaler.transform(features)

            yield {"event": "progress", "step": "特征提取", "progress": 50,
                   "message": "特征标准化完成"}

            # ========== 步骤3: 模型推理 ==========
            yield {"event": "progress", "step": "模型推理", "progress": 55,
                   "message": "正在准备模型输入..."}

            if len(features_scaled) < self.seq_length:
                pad_length = self.seq_length - len(features_scaled)
                pad = np.tile(features_scaled[0], (pad_length, 1))
                input_sequence = np.vstack([pad, features_scaled])
            else:
                input_sequence = features_scaled[-self.seq_length:]

            last_features_unscaled = self.feature_scaler.inverse_transform(input_sequence)
            flow_history = list(last_features_unscaled[:, self.feature_columns.index('vehicle_flow')])
            flow_idx = self.feature_columns.index('vehicle_flow')

            use_ensemble = False
            model_for_prediction = None
            if model_type == "lstm" and self.lstm_model:
                model_for_prediction = self.lstm_model
            elif model_type == "gru" and self.gru_model:
                model_for_prediction = self.gru_model
            elif model_type == "ensemble" and self.ensemble_predictor:
                use_ensemble = True
            elif self.ensemble_predictor:
                use_ensemble = True
            elif self.lstm_model:
                model_for_prediction = self.lstm_model
            elif self.gru_model:
                model_for_prediction = self.gru_model
            else:
                yield {"event": "error", "message": "没有可用的模型"}
                return

            yield {"event": "progress", "step": "模型推理", "progress": 60,
                   "message": f"开始推理（{model_type.upper()}，预测 {prediction_horizon} 步）..."}

            predictions = []
            current_time = start_dt

            # 使用自回归逐步预测，每步根据目标时间构建正确的特征
            current_seq_ar = input_sequence.copy()
            current_features_unscaled = last_features_unscaled.copy()

            # 将最后一行的历史时间特征替换为首个预测目标时间的特征
            first_ts = current_time + pd.Timedelta(minutes=10)
            last_flow = current_features_unscaled[-1, flow_idx]
            first_feat_unscaled = self._build_next_features(
                current_features_unscaled[-2], flow_history[:-1] + [last_flow], first_ts, last_flow)
            current_features_unscaled[-1] = first_feat_unscaled
            current_seq_ar[-1] = self.feature_scaler.transform(first_feat_unscaled.reshape(1, -1))[0]

            for i in range(prediction_horizon):
                next_ts = current_time + pd.Timedelta(minutes=(i + 1) * 10)

                with torch.no_grad():
                    X_input = current_seq_ar.reshape(1, self.seq_length, -1)
                    if use_ensemble:
                        output_np = self.ensemble_predictor.predict(X_input)
                        pred_scaled = output_np[0]
                    else:
                        X_tensor = torch.FloatTensor(X_input).to(self.device)
                        output = model_for_prediction(X_tensor)
                        pred_scaled = output.cpu().numpy()[0]

                    pred_val = float(self.target_scaler.inverse_transform(pred_scaled.reshape(-1, 1))[0, 0])
                    predictions.append(pred_val)

                flow_history.append(pred_val)
                next_feat_unscaled = self._build_next_features(
                    current_features_unscaled[-1], flow_history, next_ts, pred_val)

                next_feat_scaled = self.feature_scaler.transform(next_feat_unscaled.reshape(1, -1))[0]
                current_seq_ar = np.vstack([current_seq_ar[1:], next_feat_scaled.reshape(1, -1)])
                current_features_unscaled = np.vstack([current_features_unscaled[1:], next_feat_unscaled.reshape(1, -1)])

                step_progress = 60 + int((i + 1) / prediction_horizon * 15)
                if (i + 1) % max(1, prediction_horizon // 4) == 0 or i == prediction_horizon - 1:
                    yield {"event": "progress", "step": "模型推理", "progress": step_progress,
                           "message": f"推理进度: {i + 1}/{prediction_horizon} 步"}

            # ========== 步骤4: 结果后处理 ==========
            yield {"event": "progress", "step": "结果后处理", "progress": 80,
                   "message": "正在后处理预测结果..."}

            predictions_array = np.array(predictions).reshape(-1, 1)
            if self.processor:
                predictions_corrected = self.processor.correct_low_flow_prediction(predictions_array).flatten()
            else:
                predictions_corrected = predictions_array.flatten()

            predictions_smoothed = self._smooth_predictions(predictions_corrected)

            predictions_final = []
            # 从历史流量中选最近一个有效值作为回退
            fallback_values = [v for v in flow_history if not np.isnan(v)]
            if fallback_values:
                prev_value = fallback_values[-1]
            else:
                prev_value = 500
            
            for p in predictions_smoothed:
                if np.isnan(p):
                    predictions_final.append(max(0, min(int(round(prev_value)), 7280)))
                else:
                    val = int(round(float(p)))
                    predictions_final.append(max(0, min(val, 7280)))
                    prev_value = val

            start_pred_time = start_dt
            timestamps = [(start_pred_time + pd.Timedelta(minutes=i * 10)).isoformat()
                         for i in range(prediction_horizon)]

            confidence_intervals = [{
                'lower': round(max(0, p * 0.9), 0),
                'upper': round(p * 1.1, 0),
                'confidence_level': 0.95
            } for p in predictions_final]

            yield {"event": "progress", "step": "结果后处理", "progress": 95,
                   "message": "后处理完成，准备返回结果"}

            yield {"event": "result", "data": {
                'predicted_flow': predictions_final,
                'predicted_speed': [round(max(10, 80 - p * 0.005), 1) for p in predictions_final],
                'confidence_intervals': confidence_intervals,
                'timestamps': timestamps,
                'model_info': {
                    'model_type': model_type,
                    'architecture': 'LSTM+Attention' if model_type == 'lstm' else 'GRU+Attention' if model_type == 'gru' else 'LSTM+GRU Ensemble',
                    'sequence_length': self.seq_length,
                    'input_features': self.feature_columns,
                    'prediction_horizon': prediction_horizon,
                    'device': str(self.device),
                },
                'stats': {
                    'raw_count': raw_count,
                    'clean_count': clean_count,
                    'feat_count': feat_count,
                    'feature_count': len(self.feature_columns)
                }
            }}

            yield {"event": "done"}

        except Exception as e:
            print(f"预测失败: {e}")
            import traceback
            traceback.print_exc()
            yield {"event": "error", "message": str(e)}

    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """对 DataFrame 执行与训练时一致的清洗逻辑"""
        df_clean = df.copy()
        missing_before = df_clean.isnull().sum().sum()
        if missing_before > 0:
            for col in df_clean.columns:
                if df_clean[col].isnull().sum() == 0:
                    continue
                if col == 'timestamp':
                    df_clean[col] = df_clean[col].ffill()
                elif df_clean[col].dtype in ['float64', 'int64', 'float32', 'int32']:
                    if 'flow' in col or 'speed' in col:
                        df_clean[col] = df_clean[col].interpolate(method='linear')
                    else:
                        df_clean[col] = df_clean[col].fillna(df_clean[col].median())
                else:
                    df_clean[col] = df_clean[col].fillna(df_clean[col].mode()[0] if not df_clean[col].mode().empty else 'Unknown')
            df_clean = df_clean.ffill().bfill()

        numeric_cols = df_clean.select_dtypes(include=[np.number]).columns
        for col in numeric_cols:
            if col in ('timestamp', 'date', 'hour', 'day_of_week', 'month', 'day_name'):
                continue
            q1 = df_clean[col].quantile(0.01)
            q99 = df_clean[col].quantile(0.99)
            df_clean[col] = df_clean[col].clip(q1, q99)

        if 'timestamp' in df_clean.columns:
            df_clean['timestamp'] = pd.to_datetime(df_clean['timestamp'])
            df_clean = df_clean.sort_values('timestamp').reset_index(drop=True)

        return df_clean

    def _build_next_features(self, prev_unscaled, flow_history, next_ts, pred_val):
        next_feat = prev_unscaled.copy()
        fc = self.feature_columns

        flow_idx = fc.index('vehicle_flow')
        next_feat[flow_idx] = pred_val

        def _set(name, value):
            if name in fc:
                next_feat[fc.index(name)] = value

        n = len(flow_history)
        _set('flow_lag_1', flow_history[-2] if n >= 2 else pred_val)
        _set('flow_lag_2', flow_history[-3] if n >= 3 else (flow_history[-2] if n >= 2 else pred_val))
        _set('flow_lag_3', flow_history[-4] if n >= 4 else (flow_history[-2] if n >= 2 else pred_val))
        _set('flow_lag_6', flow_history[-7] if n >= 7 else (flow_history[-2] if n >= 2 else pred_val))
        _set('flow_lag_12', flow_history[-13] if n >= 13 else (flow_history[-2] if n >= 2 else pred_val))
        _set('flow_lag_144', flow_history[-145] if n >= 145 else (flow_history[-2] if n >= 2 else pred_val))
        _set('flow_rolling_mean_3', np.mean(flow_history[-3:]) if n >= 3 else pred_val)
        _set('flow_rolling_mean_6', np.mean(flow_history[-6:]) if n >= 6 else np.mean(flow_history))
        _set('flow_rolling_mean_12', np.mean(flow_history[-12:]) if n >= 12 else np.mean(flow_history))
        _set('flow_rolling_std_3', np.std(flow_history[-3:]) if n >= 3 else 0.0)
        _set('flow_rolling_std_6', np.std(flow_history[-6:]) if n >= 6 else 0.0)

        if 'flow_ewm_3' in fc:
            prev_ewm3 = prev_unscaled[fc.index('flow_ewm_3')]
            _set('flow_ewm_3', 0.5 * pred_val + 0.5 * prev_ewm3)
        if 'flow_ewm_6' in fc:
            prev_ewm6 = prev_unscaled[fc.index('flow_ewm_6')]
            _set('flow_ewm_6', 0.3 * pred_val + 0.7 * prev_ewm6)

        h = next_ts.hour
        d = next_ts.dayofweek
        m = next_ts.month
        day = next_ts.day
        is_wknd = 1 if d >= 5 else 0
        is_peak = 1 if (7 <= h <= 9 or 17 <= h <= 19) else 0

        _set('hour', float(h))
        _set('day_of_week', float(d))
        _set('month', float(m))
        _set('is_weekend', float(is_wknd))
        _set('is_peak_hour', float(is_peak))
        _set('weekend_peak', float(is_wknd * is_peak))
        _set('weekday_peak', float((1 - is_wknd) * is_peak))
        _set('hour_sin', np.sin(2 * np.pi * h / 24))
        _set('hour_cos', np.cos(2 * np.pi * h / 24))
        _set('dow_sin', np.sin(2 * np.pi * d / 7))
        _set('dow_cos', np.cos(2 * np.pi * d / 7))
        _set('month_sin', np.sin(2 * np.pi * m / 12))
        _set('month_cos', np.cos(2 * np.pi * m / 12))
        _set('morning_peak', 1.0 if (7 <= h <= 9) else 0.0)
        _set('evening_peak', 1.0 if (17 <= h <= 19) else 0.0)
        _set('is_night', 1.0 if (h >= 22 or h < 6) else 0.0)

        if h < 6: tg = 1
        elif h < 9: tg = 2
        elif h < 12: tg = 3
        elif h < 15: tg = 4
        elif h < 18: tg = 5
        elif h < 21: tg = 6
        else: tg = 7
        _set('time_group', float(tg))

        if pred_val < 1000: fl = 1
        elif pred_val < 3000: fl = 2
        elif pred_val < 5000: fl = 3
        else: fl = 4
        _set('flow_level', float(fl))

        _set('is_spring', 1.0 if 3 <= m <= 5 else 0.0)
        _set('is_summer', 1.0 if 6 <= m <= 8 else 0.0)
        _set('is_autumn', 1.0 if 9 <= m <= 11 else 0.0)
        _set('is_winter', 1.0 if (m == 12 or m <= 2) else 0.0)

        holiday_strs = ['2012-01-02','2012-01-16','2012-02-20','2012-05-28','2012-07-04',
                        '2012-09-03','2012-10-08','2012-11-12','2012-11-22','2012-12-25',
                        '2013-01-01','2013-01-21','2013-02-18','2013-05-27','2013-07-04',
                        '2013-09-02','2013-10-14','2013-11-11','2013-11-28','2013-12-25']
        _set('is_holiday', 1.0 if next_ts.strftime('%Y-%m-%d') in holiday_strs else 0.0)

        near = 0.0
        for hs in holiday_strs:
            hd = pd.to_datetime(hs)
            if abs((next_ts.normalize() - hd).days) == 1:
                near = 1.0
                break
        _set('near_holiday', near)

        _set('is_month_start', 1.0 if day <= 5 else 0.0)
        _set('is_month_end', 1.0 if day >= 26 else 0.0)
        _set('is_weekday_regular', 1.0 if 0 <= d <= 3 else 0.0)
        _set('is_friday', 1.0 if d == 4 else 0.0)
        _set('is_summer_vacation', 1.0 if (6 <= m <= 8 and is_wknd == 1) else 0.0)
        is_winter_hol = (m == 12 and day >= 20) or (m == 1 and day <= 5)
        _set('is_winter_holiday', 1.0 if is_winter_hol else 0.0)

        return next_feat

    def _predict_feature_engineering(self, df):
        """使用训练时的 feature_engineering 确保特征完全一致"""
        if self.processor is None:
            raise RuntimeError("processor 未初始化")
        # 填充输入数据中可能缺失的列
        defaults = {
            'temp': 290.0, 'rain_1h': 0.0, 'snow_1h': 0.0, 'clouds_all': 50.0,
            'weather': 'Unknown', 'weather_description': 'unknown',
            'holiday': 'None',
        }
        for col, val in defaults.items():
            if col not in df.columns:
                df[col] = val
        return self.processor.feature_engineering(df)

    def _smooth_predictions(self, predictions: np.ndarray, alpha: float = 0.3) -> np.ndarray:
        smoothed = predictions.copy()
        for i in range(1, len(smoothed)):
            if not np.isnan(smoothed[i]) and not np.isnan(smoothed[i - 1]):
                smoothed[i] = alpha * smoothed[i] + (1 - alpha) * smoothed[i - 1]
        return smoothed


prediction_service = PredictionService()
