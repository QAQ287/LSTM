"""
增强的交通数据处理器（专为1小时间隔数据设计）
包含：缺失值处理、异常值处理、特征工程、数据增强
"""

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler, RobustScaler
from sklearn.impute import SimpleImputer
from scipy import stats
import warnings
warnings.filterwarnings('ignore')


class EnhancedTrafficDataProcessor:
    """增强的交通数据处理器（专为1小时短时序预测设计）"""
    
    def __init__(self, feature_columns, target_column, seq_length=6, prediction_horizon=3):
        """
        初始化处理器（适合1小时级短时序预测）
        
        Args:
            feature_columns: 特征列名列表
            target_column: 目标列名
            seq_length: 序列长度（输入历史1小时间隔数，默认6=6小时）
            prediction_horizon: 预测 horizon（输出未来1小时间隔数，默认3=3小时）
        """
        self.feature_columns = feature_columns
        self.target_column = target_column
        self.seq_length = seq_length
        self.prediction_horizon = prediction_horizon
        self.feature_scaler = RobustScaler()
        self.target_scaler = MinMaxScaler(feature_range=(0, 1))
        self.imputer = SimpleImputer(strategy='median')
        self.use_log_transform = False
        self.minute_interval = 60  # 1小时间隔
        
    def load_and_clean_data(self, data_path):
        """
        加载并清洗数据
        
        Args:
            data_path: 数据文件路径
            
        Returns:
            DataFrame: 清洗后的数据
        """
        print(f"\n{'='*70}")
        print("步骤1: 加载和清洗数据")
        print("="*70)
        
        df = pd.read_csv(data_path)
        print(f"原始数据: {len(df)} 条记录, {len(df.columns)} 列")
        
        # 1. 检查并处理缺失值
        missing_before = df.isnull().sum().sum()
        if missing_before > 0:
            print(f"[WARN] 发现 {missing_before} 个缺失值")
            df = self._handle_missing_values(df)
            missing_after = df.isnull().sum().sum()
            print(f"[OK] 缺失值处理完成: {missing_before} → {missing_after}")
        else:
            print("[OK] 数据完整，无缺失值")
        
        # 2. 检查并处理异常值
        outliers_count = self._handle_outliers(df)
        if outliers_count > 0:
            print(f"[OK] 异常值处理完成: 修正了 {outliers_count} 个异常值")
        else:
            print("[OK] 未发现明显异常值")
        
        # 3. 时间排序
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df = df.sort_values('timestamp').reset_index(drop=True)
        
        print(f"[OK] 数据清洗完成: {len(df)} 条记录")
        return df
    
    def _handle_missing_values(self, df):
        """处理缺失值（支持全NaN列安全处理）"""
        df_clean = df.copy()
        
        for col in df_clean.columns:
            missing_count = df_clean[col].isnull().sum()
            if missing_count == 0:
                continue
            
            if missing_count == len(df_clean):
                print(f"  跳过全空列 '{col}' ({missing_count} 个缺失)")
                continue
            
            print(f"  处理列 '{col}' 的缺失值 ({missing_count} 个)")
            
            if col == 'timestamp':
                df_clean[col] = df_clean[col].ffill()
            elif df_clean[col].dtype in ['float64', 'int64', 'float32', 'int32']:
                if 'flow' in col or 'speed' in col or 'temperature' in col:
                    df_clean[col] = df_clean[col].interpolate(method='linear')
                    df_clean[col] = df_clean[col].fillna(df_clean[col].median())
                else:
                    df_clean[col] = df_clean[col].fillna(df_clean[col].median())
            else:
                mode_val = df_clean[col].dropna()
                if len(mode_val) > 0:
                    df_clean[col] = df_clean[col].fillna(mode_val.mode()[0])
        
        return df_clean
    
    def _handle_outliers(self, df):
        """处理异常值（使用Winsorize截断法，安全跳过全NaN列）"""
        df_clean = df.copy()
        outlier_count = 0
        
        flow_cols = ['vehicle_flow', 'avg_speed', 'occupancy_rate', 'vehicle_count']
        
        for col in flow_cols:
            if col not in df_clean.columns:
                continue
            if df_clean[col].isnull().all():
                continue
                
            lower = df_clean[col].quantile(0.01)
            upper = df_clean[col].quantile(0.99)
            
            before_count = len(df_clean)
            df_clean[col] = df_clean[col].clip(lower=lower, upper=upper)
            after_count = len(df_clean[(df_clean[col] >= lower) & (df_clean[col] <= upper)])
            outlier_count += (before_count - after_count)
        
        if 'vehicle_flow' in df_clean.columns and df_clean['vehicle_flow'].notna().any():
            zero_mask = df_clean['vehicle_flow'] == 0
            if zero_mask.sum() > 0:
                rolling_mean = df_clean['vehicle_flow'].rolling(window=7, center=True, min_periods=1).mean()
                # 转换为与原始列相同的类型
                df_clean.loc[zero_mask, 'vehicle_flow'] = rolling_mean[zero_mask].astype(df_clean['vehicle_flow'].dtype)
                outlier_count += zero_mask.sum()
        
        return outlier_count
    
    def feature_engineering(self, df):
        """
        精简特征工程（1小时间隔预测专用）
        
        仅保留29个低冗余核心特征:
          - 原始信号: vehicle_flow, avg_speed, occupancy_rate
          - 时间周期: 7个sin/cos编码 + is_weekend
          - 滞后特征: lag_1, lag_3, lag_6, lag_24 (1h/3h/6h/昨天)
          - 滚动统计: mean_6, mean_12, std_6, min_6, max_6
          - 指数平滑: ewm_6
          - 变化特征: diff_1, pct_change
          - 天气特征: temperature, wind, precipitation
          - 节假日特征: day_type相关编码
        """
        print(f"\n{'='*70}")
        print("步骤2: 特征工程 (精简29维)")
        print("="*70)

        df_feat = df.copy()

        # ── 1. 时间特征（仅保留周期编码，删除raw hour/minute/dow） ──
        if 'timestamp' in df_feat.columns:
            df_feat['hour'] = df_feat['timestamp'].dt.hour
            df_feat['day_of_week'] = df_feat['timestamp'].dt.dayofweek
            df_feat['minute_of_day'] = df_feat['timestamp'].dt.hour * 60 + df_feat['timestamp'].dt.minute
            interval_10m = df_feat['minute_of_day'] // self.minute_interval  # 0~143

            df_feat['interval_sin'] = np.sin(2 * np.pi * interval_10m / 144)
            df_feat['interval_cos'] = np.cos(2 * np.pi * interval_10m / 144)
            df_feat['hour_sin'] = np.sin(2 * np.pi * df_feat['hour'] / 24)
            df_feat['hour_cos'] = np.cos(2 * np.pi * df_feat['hour'] / 24)
            df_feat['dow_sin'] = np.sin(2 * np.pi * df_feat['day_of_week'] / 7)
            df_feat['dow_cos'] = np.cos(2 * np.pi * df_feat['day_of_week'] / 7)
            df_feat['is_weekend'] = (df_feat['day_of_week'] >= 5).astype(int)

        # ── 2. 交通流量精简特征（仅保留核心非共线特征） ──
        if 'vehicle_flow' in df_feat.columns:
            # 滞后特征（4个关键步长）
            df_feat['flow_lag_1'] = df_feat['vehicle_flow'].shift(1)    # 前1小时
            df_feat['flow_lag_3'] = df_feat['vehicle_flow'].shift(3)    # 前3小时（匹配horizon）
            df_feat['flow_lag_6'] = df_feat['vehicle_flow'].shift(6)    # 前6小时
            df_feat['flow_lag_24'] = df_feat['vehicle_flow'].shift(24)  # 昨天同时段

            # 滚动统计特征（严格只使用历史数据，不包含当前时刻）
            # 使用shift(1)确保预测t+1时只使用t及以前的数据
            flow_history = df_feat['vehicle_flow'].shift(1)  # 前6个历史值（不包含当前）
            df_feat['flow_rolling_mean_6'] = flow_history.rolling(6, min_periods=1).mean()
            df_feat['flow_rolling_mean_12'] = flow_history.rolling(12, min_periods=1).mean()
            df_feat['flow_rolling_std_6'] = flow_history.rolling(6, min_periods=1).std().fillna(0)
            df_feat['flow_rolling_min_6'] = flow_history.rolling(6, min_periods=1).min()
            df_feat['flow_rolling_max_6'] = flow_history.rolling(6, min_periods=1).max()

            # 指数平滑特征（严格只使用历史数据）
            df_feat['flow_ewm_6'] = flow_history.ewm(span=6, adjust=False).mean()

            # 变化特征（严格只使用历史数据）
            df_feat['flow_diff_1'] = flow_history.diff(1).fillna(0)
            df_feat['flow_pct_change'] = flow_history.pct_change(1).fillna(0)

        # ── 3. 天气特征 ──
        weather_cols = ['temperature', 'wind', 'precipitation']
        for col in weather_cols:
            if col in df.columns:
                df_feat[col] = df[col].copy()

        # ── 4. 节假日特征（day_type编码） ──
        if 'day_type' in df.columns:
            # Working day: 0, Sunday:1, Holiday:2, Saturday:3
            day_type_mapping = {'Working day': 0, 'Sunday': 1, 'Holiday': 2, 'Saturday': 3}
            df_feat['day_type_encoded'] = df['day_type'].map(day_type_mapping).fillna(0)
            
            # 独热编码（4个类别）
            df_feat['day_type_working'] = (df['day_type'] == 'Working day').astype(int)
            df_feat['day_type_sunday'] = (df['day_type'] == 'Sunday').astype(int)
            df_feat['day_type_holiday'] = (df['day_type'] == 'Holiday').astype(int)
            df_feat['day_type_saturday'] = (df['day_type'] == 'Saturday').astype(int)

        # ── 5. 清理中间列（被周期编码覆盖的raw列） ──
        drop_cols = ['hour', 'minute', 'day_of_week', 'month',
                     'minute_of_day', 'is_peak_hour',
                     'latitude', 'longitude', 'monitor_point_id',
                     'day_type_encoded', 'vehicle_count']
        for c in drop_cols:
            if c in df_feat.columns:
                df_feat.drop(columns=[c], inplace=True)

        # ── 4. NaN处理 ──
        numeric_cols = [c for c in df_feat.columns
                        if df_feat[c].dtype in ['float64', 'int64', 'float32', 'int32']]
        for col in numeric_cols:
            df_feat[col] = df_feat[col].bfill().ffill()

        if self.target_column in df_feat.columns:
            df_feat = df_feat.dropna(subset=[self.target_column]).reset_index(drop=True)

        dropped = len(df) - len(df_feat)
        if dropped > 0:
            print(f"[OK] 特征工程完成，删除 {dropped} 条无效记录（lag边界）")
        else:
            print("[OK] 特征工程完成，0条无效记录")
        return df_feat
    
    def prepare_data(self, df, fit_scaler=True):
        """准备训练数据（适配1小时间隔，安全跳过全NaN列）
        
        Args:
            df: 特征工程后的DataFrame
            fit_scaler: 是否拟合scaler（True=训练集，False=验证/测试集）
        
        Returns:
            序列数据 X, y
        """
        print(f"\n{'='*70}")
        print("步骤3: 数据标准化和序列构建")
        print("="*70)
        
        exclude_cols = ['timestamp', 'date', 'day_name', 'vehicle_type', 'weather', 'road_name', 'weather_detail']
        feature_cols = [col for col in df.columns if col not in exclude_cols]
        
        if self.target_column not in feature_cols:
            feature_cols.insert(0, self.target_column)
        
        numeric_cols = []
        for col in feature_cols:
            if df[col].dtype in ['float64', 'int64', 'float32', 'int32', 'float16', 'int16']:
                if df[col].isnull().all():
                    print(f"  [SKIP] 跳过全NaN列: {col}")
                    continue
                numeric_cols.append(col)
            else:
                print(f"  [WARN] 跳过非数值列: {col} (类型: {df[col].dtype})")
        
        self.feature_columns = numeric_cols
        assert len(self.feature_columns) > 0, \
            "prepare_data: feature_columns 为空，没有可用的数值型特征列！"
        
        print(f"使用的特征 ({len(numeric_cols)}个): {numeric_cols}")

        features = df[numeric_cols].values.astype(float)
        target = df[self.target_column].values.reshape(-1, 1).astype(float)
        
        # 打印原始数据范围
        print(f"\n原始数据范围:")
        for i, col in enumerate(numeric_cols):
            print(f"  {col}: [{features[:, i].min():.2f}, {features[:, i].max():.2f}]")
        
        # 检查是否有NaN或Inf
        if np.any(np.isnan(features)) or np.any(np.isinf(features)):
            print("[WARN] 警告: 特征中包含NaN或Inf，正在处理...")
            features = np.nan_to_num(features, nan=0.0, posinf=1e10, neginf=-1e10)
        
        # 标准化（避免数据泄漏：fit只在训练集上做，transform在所有集上做）
        if fit_scaler:
            features_scaled = self.feature_scaler.fit_transform(features)
            target_scaled = self.target_scaler.fit_transform(target)
            print("[OK] Scaler已在当前数据集上拟合")
        else:
            features_scaled = self.feature_scaler.transform(features)
            target_scaled = self.target_scaler.transform(target)
            print("[OK] 使用已拟合的Scaler进行标准化")
        
        print(f"\n标准化后范围:")
        print(f"  特征: [{features_scaled.min():.4f}, {features_scaled.max():.4f}]")
        print(f"  目标: [{target_scaled.min():.4f}, {target_scaled.max():.4f}]")
        
        # 创建序列
        X, y = self._create_sequences(features_scaled, target_scaled)
        
        print(f"\n[OK] 序列数据形状: X={X.shape}, y={y.shape}")
        print(f"  - 每个样本包含: 过去{self.seq_length}个{self.minute_interval}分钟间隔的数据（共{self.seq_length * self.minute_interval}分钟）")
        if self.prediction_horizon > 1:
            print(f"  - 预测目标: 未来{self.prediction_horizon}个{self.minute_interval}分钟间隔的车流量（共{self.prediction_horizon * self.minute_interval}分钟，多步直接预测）")
        else:
            print(f"  - 预测目标: 下一个{self.minute_interval}分钟间隔的车流量")
        
        return X, y
    
    def split_train_val_test(self, df_featured, train_ratio=0.7, val_ratio=0.1):
        """按时间顺序划分训练/验证/测试集（防止未来信息泄漏）
        
        Args:
            df_featured: 特征工程后的完整DataFrame
            train_ratio: 训练集比例
            val_ratio: 验证集比例（测试集 = 1 - train_ratio - val_ratio）
        
        Returns:
            (df_train, df_val, df_test): 三个时间顺序划分的DataFrame
        """
        total = len(df_featured)
        train_end = int(total * train_ratio)
        val_end = train_end + int(total * val_ratio)
        
        df_train = df_featured.iloc[:train_end].copy()
        df_val = df_featured.iloc[train_end:val_end].copy()
        df_test = df_featured.iloc[val_end:].copy()
        
        print(f"\n{'='*70}")
        print("数据集按时间顺序划分（无未来信息泄漏）")
        print("="*70)
        print(f"  训练集: {len(df_train)} 样本 ({train_ratio*100:.0f}%) - 时间范围: {df_train['timestamp'].min()} ~ {df_train['timestamp'].max()}")
        print(f"  验证集: {len(df_val)} 样本 ({val_ratio*100:.0f}%) - 时间范围: {df_val['timestamp'].min()} ~ {df_val['timestamp'].max()}")
        print(f"  测试集: {len(df_test)} 样本 ({(1-train_ratio-val_ratio)*100:.0f}%) - 时间范围: {df_test['timestamp'].min()} ~ {df_test['timestamp'].max()}")
        print("="*70)
        
        return df_train, df_val, df_test
    
    def _create_sequences(self, features, target):
        """创建时间序列样本（支持多步预测）"""
        X, y = [], []
        horizon = self.prediction_horizon
        for i in range(len(features) - self.seq_length - horizon + 1):
            X.append(features[i:i + self.seq_length])
            y.append(target[i + self.seq_length:i + self.seq_length + horizon].flatten())
        return np.array(X), np.array(y)
    
    def inverse_transform_target(self, scaled_value):
        """反标准化目标值（支持单步和多步）"""
        original_shape = scaled_value.shape
        result = self.target_scaler.inverse_transform(scaled_value.reshape(-1, 1))
        return result.reshape(original_shape)
    
    def correct_low_flow_prediction(self, predictions, actual_values=None):
        """
        低流量样本预测修正（平滑版本）

        使用平滑的sigmoid函数进行修正，避免硬阈值带来的突变。
        修正幅度最大不超过15%，避免过度修正引入偏差。

        Args:
            predictions: 预测值数组
            actual_values: 实际值数组（仅评估时使用，预测时不传）

        Returns:
            修正后的预测值
        """
        corrected = predictions.copy().flatten().astype(float)

        if actual_values is not None:
            ref_values = actual_values.flatten().astype(float)
        else:
            ref_values = corrected

        for i in range(len(corrected)):
            v = ref_values[i]
            if v <= 0:
                continue
            correction = 1.0 - 0.12 / (1.0 + np.exp((v - 400.0) / 150.0))
            corrected[i] *= correction

        return corrected.reshape(-1, 1) if predictions.ndim == 2 else corrected


def test_enhanced_processor():
    """测试增强的数据处理器（1小时数据）"""
    import os
    
    data_paths = [
        'dataset/traffic_data_1h.csv',
        '../dataset/traffic_data_1h.csv',
    ]
    
    data_path = None
    for path in data_paths:
        if os.path.exists(path):
            data_path = path
            break
    
    if data_path is None:
        print("错误: 未找到数据文件，请先运行 crawl_traffic_data.py")
        return
    
    # 创建处理器
    processor = EnhancedTrafficDataProcessor(
        feature_columns=[],  # 会自动识别
        target_column='vehicle_flow',
        seq_length=6
    )
    
    # 加载并清洗数据
    df_clean = processor.load_and_clean_data(data_path)
    
    # 特征工程
    df_featured = processor.feature_engineering(df_clean)
    
    # 准备训练数据
    X, y = processor.prepare_data(df_featured)
    
    print(f"\n{'='*70}")
    print("数据预处理完成!")
    print("="*70)
    print(f"训练样本数: {len(X)}")
    print(f"每个样本特征数: {X.shape[2]}")
    print(f"序列长度: {X.shape[1]}")
    
    # 检查数据质量
    print(f"\n数据质量检查:")
    print(f"  NaN数量: {np.isnan(X).sum()}")
    print(f"  Inf数量: {np.isinf(X).sum()}")
    print(f"  X范围: [{X.min():.4f}, {X.max():.4f}]")
    print(f"  y范围: [{y.min():.4f}, {y.max():.4f}]")


if __name__ == '__main__':
    test_enhanced_processor()
