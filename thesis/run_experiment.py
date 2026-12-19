"""
论文实验脚本
使用论文参数在MAD_4051数据集上运行完整实验
"""
import sys
import os
import time
import json
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import ReduceLROnPlateau
from sklearn.svm import SVR
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import model_config, data_config
from models.enhanced_data_processor import EnhancedTrafficDataProcessor
from models.main import LSTMTrafficPredictor, GRUTrafficPredictor, EnsemblePredictor


class ExperimentRunner:
    def __init__(self):
        # 论文实验参数
        self.seq_length = 6
        self.prediction_horizon = 3
        self.batch_size = 64
        self.learning_rate = 0.001
        self.epochs = 100
        self.weight_decay = 1e-4
        self.hidden_size = 128
        self.num_layers = 2
        self.dropout = 0.2
        
        # 数据路径 - 使用MAD_4051
        self.data_path = r'd:\Data\py\LSTM_vehicle\dataset\madrid_3sensors\MAD_4051.csv'
        
        # 设备
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"使用设备: {self.device}")
        
        self.results = {}
        self.processor = None
        self.X_train = None
        self.X_val = None
        self.X_test = None
        self.y_train = None
        self.y_val = None
        self.y_test = None
        self.feature_scaler = None
        self.target_scaler = None
        
    def load_and_preprocess_data(self):
        """加载和预处理数据"""
        print("\n" + "="*60)
        print("步骤1: 数据加载和预处理")
        print("="*60)
        
        self.processor = EnhancedTrafficDataProcessor(
            feature_columns=['vehicle_flow', 'avg_speed', 'occupancy_rate', 'vehicle_count'],
            target_column='vehicle_flow',
            seq_length=self.seq_length,
            prediction_horizon=self.prediction_horizon
        )
        
        df = self.processor.load_and_clean_data(self.data_path)
        print(f"数据加载完成，记录数: {len(df)}")
        
        df_features = self.processor.feature_engineering(df)
        print(f"特征工程完成，特征数: {len([col for col in df_features.columns if col != 'vehicle_flow'])}")
        
        X, y = self.processor.prepare_data(df_features)
        print(f"序列构建完成，X形状: {X.shape}, y形状: {y.shape}")
        
        # 按时间顺序划分数据集：70%训练，10%验证，20%测试
        n = len(X)
        train_end = int(n * 0.7)
        val_end = int(n * 0.8)
        
        self.X_train = X[:train_end]
        self.y_train = y[:train_end]
        self.X_val = X[train_end:val_end]
        self.y_val = y[train_end:val_end]
        self.X_test = X[val_end:]
        self.y_test = y[val_end:]
        
        self.feature_scaler = self.processor.feature_scaler
        self.target_scaler = self.processor.target_scaler
        
        print(f"数据集划分: 训练集={len(self.X_train)}, 验证集={len(self.X_val)}, 测试集={len(self.X_test)}")
        print(f"特征维度: {self.X_train.shape[2]}")
        
        return df
    
    def persistence_model(self):
        """Persistence模型：使用上一个时间步的值作为预测"""
        print("\n" + "="*60)
        print("基线模型1: Persistence")
        print("="*60)
        
        y_test_np = self.target_scaler.inverse_transform(self.y_test)
        # Persistence预测：使用序列最后一个时间步的值
        X_test_orig = self.target_scaler.inverse_transform(self.X_test[:, -1, 0:1])
        y_pred_persistence = np.repeat(X_test_orig, self.prediction_horizon, axis=1)
        
        metrics = self.calculate_metrics(y_test_np, y_pred_persistence)
        self.print_metrics("Persistence", metrics)
        self.results['persistence'] = metrics
        self.results['pred_persistence'] = y_pred_persistence
        return metrics, y_pred_persistence
    
    def historical_mean_model(self):
        """历史均值模型"""
        print("\n" + "="*60)
        print("基线模型2: 历史均值")
        print("="*60)
        
        y_test_np = self.target_scaler.inverse_transform(self.y_test)
        # 使用训练集的均值
        y_train_np = self.target_scaler.inverse_transform(self.y_train)
        train_mean = np.mean(y_train_np)
        y_pred_mean = np.full_like(y_test_np, train_mean)
        
        metrics = self.calculate_metrics(y_test_np, y_pred_mean)
        self.print_metrics("历史均值", metrics)
        self.results['historical_mean'] = metrics
        self.results['pred_historical_mean'] = y_pred_mean
        return metrics, y_pred_mean
    
    def svr_model(self):
        """SVR模型"""
        print("\n" + "="*60)
        print("基线模型3: SVR (线性核)")
        print("="*60)
        
        # 简化版：使用最后一个时间步的流量特征
        X_train_flat = self.X_train[:, -1, 0:1]  # 只取vehicle_flow特征
        X_test_flat = self.X_test[:, -1, 0:1]
        
        svr_model = SVR(kernel='linear', C=1.0, epsilon=0.1, max_iter=5000)
        
        # 训练
        start_time = time.time()
        svr_model.fit(X_train_flat, self.y_train[:, 0])
        train_time = time.time() - start_time
        print(f"SVR训练时间: {train_time:.2f}秒")
        
        # 预测
        y_pred_svr_scaled = []
        for i in range(len(X_test_flat)):
            pred = [svr_model.predict([X_test_flat[i]])[0]]
            # 简单的多步预测：重复第一步的预测
            while len(pred) < self.prediction_horizon:
                pred.append(pred[-1])
            y_pred_svr_scaled.append(pred)
        
        y_pred_svr_scaled = np.array(y_pred_svr_scaled)
        y_test_np = self.target_scaler.inverse_transform(self.y_test)
        y_pred_svr = self.target_scaler.inverse_transform(y_pred_svr_scaled)
        
        metrics = self.calculate_metrics(y_test_np, y_pred_svr)
        self.print_metrics("SVR", metrics)
        self.results['svr'] = metrics
        self.results['pred_svr'] = y_pred_svr
        return metrics, y_pred_svr
    
    def train_deep_learning_model(self, model, model_name, X_train, y_train, X_val, y_val):
        """训练深度学习模型"""
        print(f"\n开始训练{model_name}...")
        
        criterion = nn.MSELoss()
        optimizer = optim.Adam(model.parameters(), lr=self.learning_rate, weight_decay=self.weight_decay)
        scheduler = ReduceLROnPlateau(optimizer, 'min', patience=8, factor=0.5)
        
        best_val_loss = float('inf')
        patience_counter = 0
        early_stop_patience = 25
        
        X_train_t = torch.FloatTensor(X_train).to(self.device)
        y_train_t = torch.FloatTensor(y_train).to(self.device)
        X_val_t = torch.FloatTensor(X_val).to(self.device)
        y_val_t = torch.FloatTensor(y_val).to(self.device)
        
        train_losses = []
        val_losses = []
        
        start_time = time.time()
        
        for epoch in range(self.epochs):
            # 训练
            model.train()
            epoch_loss = 0
            num_batches = len(X_train_t) // self.batch_size + 1
            
            for i in range(0, len(X_train_t), self.batch_size):
                batch_X = X_train_t[i:i+self.batch_size]
                batch_y = y_train_t[i:i+self.batch_size]
                
                optimizer.zero_grad()
                outputs = model(batch_X)
                loss = criterion(outputs, batch_y)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
                optimizer.step()
                epoch_loss += loss.item()
            
            # 验证
            model.eval()
            with torch.no_grad():
                val_outputs = model(X_val_t)
                val_loss = criterion(val_outputs, y_val_t).item()
            
            avg_train_loss = epoch_loss / num_batches
            train_losses.append(avg_train_loss)
            val_losses.append(val_loss)
            
            scheduler.step(val_loss)
            
            if epoch % 10 == 0:
                print(f'Epoch {epoch}/{self.epochs} - 训练损失: {avg_train_loss:.6f}, 验证损失: {val_loss:.6f}')
            
            # 早停
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                patience_counter = 0
                # 保存最佳模型
                torch.save(model.state_dict(), f'best_{model_name.lower()}_temp.pth')
            else:
                patience_counter += 1
                if patience_counter >= early_stop_patience:
                    print(f'早停触发在 epoch {epoch}')
                    break
        
        total_time = time.time() - start_time
        print(f'{model_name}训练完成，总耗时: {total_time:.2f}秒')
        
        # 加载最佳模型
        model.load_state_dict(torch.load(f'best_{model_name.lower()}_temp.pth', map_location=self.device))
        model.eval()
        
        # 清理临时文件
        try:
            os.remove(f'best_{model_name.lower()}_temp.pth')
        except:
            pass
        
        return model, train_losses, val_losses
    
    def lstm_model(self):
        """LSTM+Attention模型"""
        print("\n" + "="*60)
        print("深度学习模型1: LSTM+Attention")
        print("="*60)
        
        input_size = self.X_train.shape[2]
        
        lstm_model = LSTMTrafficPredictor(
            input_size=input_size,
            hidden_size=self.hidden_size,
            num_layers=self.num_layers,
            output_size=self.prediction_horizon,
            dropout=self.dropout
        ).to(self.device)
        
        lstm_model, train_losses, val_losses = self.train_deep_learning_model(
            lstm_model, "LSTM", self.X_train, self.y_train, self.X_val, self.y_val
        )
        
        # 预测
        X_test_t = torch.FloatTensor(self.X_test).to(self.device)
        with torch.no_grad():
            y_pred_lstm_scaled = lstm_model(X_test_t).cpu().numpy()
        
        y_test_np = self.target_scaler.inverse_transform(self.y_test)
        y_pred_lstm = self.target_scaler.inverse_transform(y_pred_lstm_scaled)
        
        metrics = self.calculate_metrics(y_test_np, y_pred_lstm)
        num_params = sum(p.numel() for p in lstm_model.parameters())
        metrics['num_params'] = num_params
        self.print_metrics("LSTM+Attention", metrics)
        print(f"LSTM参数数量: {num_params:,}")
        self.results['lstm'] = metrics
        self.results['pred_lstm'] = y_pred_lstm
        
        return metrics, y_pred_lstm, lstm_model, train_losses, val_losses
    
    def gru_model(self):
        """GRU+Attention模型"""
        print("\n" + "="*60)
        print("深度学习模型2: GRU+Attention")
        print("="*60)
        
        input_size = self.X_train.shape[2]
        
        gru_model = GRUTrafficPredictor(
            input_size=input_size,
            hidden_size=self.hidden_size,
            num_layers=self.num_layers,
            output_size=self.prediction_horizon,
            dropout=self.dropout
        ).to(self.device)
        
        gru_model, train_losses, val_losses = self.train_deep_learning_model(
            gru_model, "GRU", self.X_train, self.y_train, self.X_val, self.y_val
        )
        
        # 预测
        X_test_t = torch.FloatTensor(self.X_test).to(self.device)
        with torch.no_grad():
            y_pred_gru_scaled = gru_model(X_test_t).cpu().numpy()
        
        y_test_np = self.target_scaler.inverse_transform(self.y_test)
        y_pred_gru = self.target_scaler.inverse_transform(y_pred_gru_scaled)
        
        metrics = self.calculate_metrics(y_test_np, y_pred_gru)
        num_params = sum(p.numel() for p in gru_model.parameters())
        metrics['num_params'] = num_params
        self.print_metrics("GRU+Attention", metrics)
        print(f"GRU参数数量: {num_params:,}")
        self.results['gru'] = metrics
        self.results['pred_gru'] = y_pred_gru
        
        return metrics, y_pred_gru, gru_model, train_losses, val_losses
    
    def ensemble_model(self, lstm_model, gru_model):
        """Ensemble集成模型"""
        print("\n" + "="*60)
        print("深度学习模型3: Ensemble (LSTM+GRU)")
        print("="*60)
        
        ensemble = EnsemblePredictor([lstm_model, gru_model], [0.3, 0.7])
        
        X_test_t = torch.FloatTensor(self.X_test).to(self.device)
        with torch.no_grad():
            y_pred_ensemble_scaled = ensemble.predict(X_test_t.cpu().numpy())
        
        y_test_np = self.target_scaler.inverse_transform(self.y_test)
        y_pred_ensemble = self.target_scaler.inverse_transform(y_pred_ensemble_scaled)
        
        metrics = self.calculate_metrics(y_test_np, y_pred_ensemble)
        lstm_params = sum(p.numel() for p in lstm_model.parameters())
        gru_params = sum(p.numel() for p in gru_model.parameters())
        metrics['num_params'] = lstm_params + gru_params
        self.print_metrics("Ensemble", metrics)
        print(f"总参数数量: {lstm_params + gru_params:,} (LSTM: {lstm_params:,}, GRU: {gru_params:,})")
        self.results['ensemble'] = metrics
        self.results['pred_ensemble'] = y_pred_ensemble
        
        # 按预测步数分析
        step_metrics = []
        for step in range(self.prediction_horizon):
            step_true = y_test_np[:, step]
            step_pred = y_pred_ensemble[:, step]
            step_mse = mean_squared_error(step_true, step_pred)
            step_rmse = np.sqrt(step_mse)
            step_mae = mean_absolute_error(step_true, step_pred)
            step_mape = np.mean(np.abs((step_true - step_pred) / step_true[step_true != 0])) * 100
            step_metrics.append({
                'step': step + 1,
                'mae': step_mae,
                'rmse': step_rmse,
                'mape': step_mape
            })
        print(f"\n按预测步数分析:")
        for sm in step_metrics:
            print(f"Step{sm['step']}: MAE={sm['mae']:.2f}, RMSE={sm['rmse']:.2f}, MAPE={sm['mape']:.2f}%")
        self.results['step_metrics'] = step_metrics
        
        # 误差分布统计
        abs_errors = np.abs(y_test_np - y_pred_ensemble)
        
        # 处理0值并计算百分比误差
        mask = y_test_np != 0
        percent_errors = np.zeros_like(y_test_np)
        percent_errors[mask] = np.abs((y_test_np[mask] - y_pred_ensemble[mask]) / y_test_np[mask]) * 100
        valid_percent_errors = percent_errors[mask].flatten()
        
        error_dist = {
            '<10%': np.sum(valid_percent_errors < 10),
            '10%-20%': np.sum((valid_percent_errors >= 10) & (valid_percent_errors < 20)),
            '20%-30%': np.sum((valid_percent_errors >= 20) & (valid_percent_errors < 30)),
            '30%-50%': np.sum((valid_percent_errors >= 30) & (valid_percent_errors < 50)),
            '50%-100%': np.sum((valid_percent_errors >= 50) & (valid_percent_errors < 100)),
            '>100%': np.sum(valid_percent_errors >= 100),
        }
        total_samples = len(valid_percent_errors)
        print(f"\n误差分布统计 (总样本: {total_samples}):")
        for range_str, count in error_dist.items():
            print(f"{range_str}: {count} ({count/total_samples*100:.1f}%)")
        self.results['error_distribution'] = error_dist
        
        return metrics, y_pred_ensemble, ensemble
    
    def calculate_metrics(self, y_true, y_pred):
        """计算评估指标"""
        mse = mean_squared_error(y_true, y_pred)
        rmse = np.sqrt(mse)
        mae = mean_absolute_error(y_true, y_pred)
        
        mask = y_true != 0
        mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100
        
        r2 = r2_score(y_true.flatten(), y_pred.flatten())
        
        return {
            'mse': mse,
            'rmse': rmse,
            'mae': mae,
            'mape': mape,
            'r2': r2
        }
    
    def print_metrics(self, model_name, metrics):
        """打印评估指标"""
        print(f"\n{model_name} 测试集指标:")
        print(f"  MSE:  {metrics['mse']:.2f}")
        print(f"  RMSE: {metrics['rmse']:.2f}")
        print(f"  MAE:  {metrics['mae']:.2f}")
        print(f"  MAPE: {metrics['mape']:.2f}%")
        print(f"  R²:   {metrics['r2']:.4f}")
    
    def generate_summary_table(self):
        """生成对比表格"""
        print("\n" + "="*80)
        print("所有模型性能对比总结")
        print("="*80)
        print(f"\n{'模型':<20} {'MSE':>12} {'RMSE':>10} {'MAE':>10} {'MAPE(%)':>10} {'R²':>10} {'参数量':>12}")
        print("-" * 80)
        
        model_order = ['persistence', 'historical_mean', 'svr', 'lstm', 'gru', 'ensemble']
        model_names = {
            'persistence': 'Persistence',
            'historical_mean': '历史均值',
            'svr': 'SVR (线性)',
            'lstm': 'LSTM+Attention',
            'gru': 'GRU+Attention',
            'ensemble': 'Ensemble'
        }
        
        for key in model_order:
            if key in self.results:
                m = self.results[key]
                params = f"{m.get('num_params', '-'):,}" if 'num_params' in m else '-'
                print(f"{model_names[key]:<20} {m['mse']:>12.2f} {m['rmse']:>10.2f} {m['mae']:>10.2f} {m['mape']:>10.2f} {m['r2']:>10.4f} {params:>12}")
        
        print("-" * 80)
    
    def save_results(self):
        """保存实验结果"""
        # 添加元数据
        self.results['metadata'] = {
            'dataset': 'MAD_4051',
            'seq_length': self.seq_length,
            'prediction_horizon': self.prediction_horizon,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'device': str(self.device)
        }
        
        # 保存为JSON
        output_file = os.path.join(os.path.dirname(__file__), 'experiment_results.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            # 处理numpy类型
            def convert(obj):
                if isinstance(obj, np.integer):
                    return int(obj)
                elif isinstance(obj, np.floating):
                    return float(obj)
                elif isinstance(obj, np.ndarray):
                    return obj.tolist()
                return obj
            
            json.dump(self.results, f, ensure_ascii=False, indent=2, default=convert)
        
        print(f"\n实验结果已保存至: {output_file}")
        
        # 保存预测数据和损失曲线到npz文件
        plot_data_file = os.path.join(os.path.dirname(__file__), 'plot_data.npz')
        np.savez(plot_data_file,
            y_test=self.target_scaler.inverse_transform(self.y_test),
            pred_persistence=self.results.get('pred_persistence'),
            pred_historical_mean=self.results.get('pred_historical_mean'),
            pred_svr=self.results.get('pred_svr'),
            pred_lstm=self.results.get('pred_lstm'),
            pred_gru=self.results.get('pred_gru'),
            pred_ensemble=self.results.get('pred_ensemble'),
            lstm_train_losses=np.array(getattr(self, 'lstm_train_losses', [])),
            lstm_val_losses=np.array(getattr(self, 'lstm_val_losses', [])),
            gru_train_losses=np.array(getattr(self, 'gru_train_losses', [])),
            gru_val_losses=np.array(getattr(self, 'gru_val_losses', [])),
        )
        print(f"绘图数据已保存至: {plot_data_file}")
        
        return output_file
    
    def run(self):
        """运行完整实验"""
        print("="*80)
        print("论文实验 - 城市短期交通流量预测")
        print("="*80)
        print(f"实验参数:")
        print(f"  序列长度: {self.seq_length}")
        print(f"  预测步长: {self.prediction_horizon}")
        print(f"  批次大小: {self.batch_size}")
        print(f"  学习率: {self.learning_rate}")
        print(f"  训练轮数: {self.epochs}")
        print(f"  隐藏层大小: {self.hidden_size}")
        print(f"  LSTM层数: {self.num_layers}")
        print(f"  Dropout: {self.dropout}")
        print(f"  数据集: MAD_4051")
        
        total_start_time = time.time()
        
        # 步骤1: 数据加载
        self.load_and_preprocess_data()
        
        # 步骤2: 基线模型
        self.persistence_model()
        self.historical_mean_model()
        self.svr_model()
        
        # 步骤3: 深度学习模型
        lstm_metrics, _, lstm_model, self.lstm_train_losses, self.lstm_val_losses = self.lstm_model()
        gru_metrics, _, gru_model, self.gru_train_losses, self.gru_val_losses = self.gru_model()
        
        # 步骤4: 集成模型
        self.ensemble_model(lstm_model, gru_model)
        
        # 生成总结
        self.generate_summary_table()
        
        # 保存结果
        self.save_results()
        
        total_time = time.time() - total_start_time
        print(f"\n实验完成，总耗时: {total_time:.2f}秒 ({total_time/60:.1f}分钟)")
        
        return self.results


if __name__ == "__main__":
    runner = ExperimentRunner()
    results = runner.run()
