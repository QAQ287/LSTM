"""
交通流量预测模型训练脚本（仅支持1小时间隔数据）
使用增强的数据处理器（包含缺失值处理、异常值处理、特征工程）

数据要求: 1小时间隔CSV，必须包含 timestamp, vehicle_flow 列
运行方式: python -m models.train_traffic_model
"""

import sys
import os
sys.stdout.reconfigure(encoding='utf-8')

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.svm import SVR
from sklearn.preprocessing import MinMaxScaler as SVRScaler
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
import warnings
warnings.filterwarnings('ignore')

try:
    from .main import (
        LSTMTrafficPredictor,
        GRUTrafficPredictor,
        TrainingManager,
        EnsemblePredictor,
        StandardMSELoss,
        evaluate_model
    )
    from .enhanced_data_processor import EnhancedTrafficDataProcessor
except ImportError:
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from models.main import (
        LSTMTrafficPredictor,
        GRUTrafficPredictor,
        TrainingManager,
        EnsemblePredictor,
        StandardMSELoss,
        evaluate_model
    )
    from models.enhanced_data_processor import EnhancedTrafficDataProcessor


def _run_baselines(X_test, y_test, processor):
    """运行三个基线模型并返回指标（仅评估第1步 = t+1）"""
    results = {}
    # 多步目标时只取第一步 (t+1)
    y_step1 = y_test[:, :1] if y_test.ndim > 1 else y_test.reshape(-1, 1)
    yt_raw = processor.inverse_transform_target(y_step1).flatten()
    yf = y_step1.ravel()

    # Persistence: 用最后一个已知值
    pers_pred = X_test[:, -1, 0]
    results['Persistence'] = evaluate_model(yt_raw, processor.inverse_transform_target(pers_pred.reshape(-1, 1)).flatten(), title="Persistence 基线")

    # 历史均值: 用窗口内均值
    hist_pred = np.mean(X_test[:, :, 0], axis=1)
    results['HistoricalMean'] = evaluate_model(yt_raw, processor.inverse_transform_target(hist_pred.reshape(-1, 1)).flatten(), title="历史均值 基线")

    # SVR (仅用流量特征避免维度爆炸, LinearSVR快速)
    svr_scaler = SVRScaler()
    Xf_svr = X_test[:, -1, :4]  # 最后一步的 flow/speed/occ/count
    X_svr = svr_scaler.fit_transform(Xf_svr)
    svr = SVR(kernel='linear', C=1.0, epsilon=0.1, max_iter=5000)
    svr.fit(X_svr, yf)
    svr_pred = svr.predict(X_svr)
    results['SVR'] = evaluate_model(yt_raw, processor.inverse_transform_target(svr_pred.reshape(-1, 1)).flatten(), title="SVR 基线")

    return results


def _print_comparison_table(lstm_m, gru_m, ens_m, baselines):
    """打印所有模型对比表"""
    print("\n" + "=" * 80)
    print("模型预测性能对比 (预测 t+1, 第1步)")
    print("=" * 80)
    header = f"{'模型':<20} {'RMSE':>10} {'MAE':>10} {'R²':>10} {'MAPE':>10}"
    print(header)
    print("-" * 80)

    all_m = {'LSTM+Attention': lstm_m, 'GRU+Attention': gru_m, 'Ensemble(L+G)': ens_m}
    all_m.update(baselines)
    best_rmse = min(v['RMSE'] for v in all_m.values())
    best_r2 = max(v['R2'] for v in all_m.values())

    for name, m in all_m.items():
        marker = ''
        if abs(m['RMSE'] - best_rmse) < 1e-6:
            marker = ' ★'
        if abs(m['R2'] - best_r2) < 1e-6 and not marker:
            marker = ' ☆'
        print(f"{name+marker:<20} {m['RMSE']:>10.2f} {m['MAE']:>10.2f} {m['R2']:>10.4f} {m['MAPE']:>10.2f}")
    print("-" * 80)
    print("★ 最优RMSE  ☆ 最优R²")
    print("=" * 80)


def _evaluate_singlestep(y_test_actual, y_pred_actual, processor):
    """单步预测评估"""
    y_pred_actual = processor.correct_low_flow_prediction(y_pred_actual, y_test_actual)
    
    mse = mean_squared_error(y_test_actual, y_pred_actual)
    rmse = np.sqrt(mse)
    mae = mean_absolute_error(y_test_actual, y_pred_actual)
    r2 = r2_score(y_test_actual, y_pred_actual)
    
    absolute_errors = np.abs(y_test_actual - y_pred_actual)
    relative_errors = np.where(y_test_actual != 0,
                               absolute_errors / np.abs(y_test_actual) * 100,
                               np.abs(y_pred_actual) * 100)
    
    error_bins = [0, 10, 20, 30, 50, 100, float('inf')]
    error_labels = ['<10%', '10-20%', '20-30%', '30-50%', '50-100%', '>100%']
    error_counts, _ = np.histogram(relative_errors, bins=error_bins)
    error_percentages = error_counts / len(relative_errors) * 100
    
    print("\n" + "=" * 70)
    print("融合模型性能评估（单步预测）")
    print("=" * 70)
    print(f"均方误差 (MSE):     {mse:.2f}")
    print(f"均方根误差 (RMSE):  {rmse:.2f}")
    print(f"平均绝对误差 (MAE): {mae:.2f}")
    print(f"R² 分数:            {r2:.4f}")
    print("-" * 70)
    print("误差分布统计:")
    for label, count, percentage in zip(error_labels, error_counts, error_percentages):
        print(f"  {label:8} : {count:6d} 样本 ({percentage:5.2f}%)")
    print("-" * 70)
    print(f"平均相对误差: {np.mean(relative_errors):.2f}%")
    print(f"最小相对误差: {np.min(relative_errors):.2f}%")
    print(f"最大相对误差: {np.max(relative_errors):.2f}%")
    print(f"误差标准差:   {np.std(relative_errors):.2f}%")
    print("=" * 70)


def _evaluate_multistep(y_test_actual, y_pred_actual, horizon):
    """多步直接预测评估（按预测步数分析误差）"""
    print("\n" + "=" * 70)
    print(f"融合模型性能评估（多步直接预测，horizon={horizon}）")
    print("=" * 70)
    
    mse = mean_squared_error(y_test_actual.flatten(), y_pred_actual.flatten())
    rmse = np.sqrt(mse)
    mae = mean_absolute_error(y_test_actual.flatten(), y_pred_actual.flatten())
    r2 = r2_score(y_test_actual.flatten(), y_pred_actual.flatten())
    
    print(f"整体 MSE:  {mse:.2f}")
    print(f"整体 RMSE: {rmse:.2f}")
    print(f"整体 MAE:  {mae:.2f}")
    print(f"整体 R²:   {r2:.4f}")
    
    print("\n" + "-" * 70)
    print("按预测步数分析（第1步=最近）:")
    print(f"{'步数':<6} {'MAE':<10} {'RMSE':<10} {'MAPE':<10}")
    print("-" * 70)
    
    for step in range(horizon):
        step_mae = mean_absolute_error(y_test_actual[:, step], y_pred_actual[:, step])
        step_rmse = np.sqrt(mean_squared_error(y_test_actual[:, step], y_pred_actual[:, step]))
        step_mape = np.mean(np.where(
            y_test_actual[:, step] != 0,
            np.abs(y_test_actual[:, step] - y_pred_actual[:, step]) / np.abs(y_test_actual[:, step]) * 100,
            np.abs(y_pred_actual[:, step]) * 100
        ))
        print(f"t+{step+1:<4} {step_mae:<10.2f} {step_rmse:<10.2f} {step_mape:<10.2f}%")
    
    print("-" * 70)
    
    absolute_errors = np.abs(y_test_actual.flatten() - y_pred_actual.flatten())
    relative_errors = np.where(y_test_actual.flatten() != 0,
                               absolute_errors / np.abs(y_test_actual.flatten()) * 100,
                               np.abs(y_pred_actual.flatten()) * 100)
    
    error_bins = [0, 10, 20, 30, 50, 100, float('inf')]
    error_labels = ['<10%', '10-20%', '20-30%', '30-50%', '50-100%', '>100%']
    error_counts, _ = np.histogram(relative_errors, bins=error_bins)
    error_percentages = error_counts / len(relative_errors) * 100
    
    print("\n误差分布统计:")
    for label, count, percentage in zip(error_labels, error_counts, error_percentages):
        print(f"  {label:8} : {count:6d} 样本 ({percentage:5.2f}%)")
    print("-" * 70)
    print(f"平均相对误差: {np.mean(relative_errors):.2f}%")
    print(f"误差标准差:   {np.std(relative_errors):.2f}%")
    print("=" * 70)


def train_traffic_model(data_path='dataset/madrid_3sensors/MAD_4051.csv',
                       seq_length=6,
                       prediction_horizon=3,
                       epochs=120,
                       batch_size=64,
                       use_cuda=True):
    """
    训练交通预测模型（仅支持1小时间隔数据）

    Args:
        data_path: 1小时间隔数据文件路径
        seq_length: 序列长度（输入历史时间步数，默认6=6小时）
        prediction_horizon: 预测 horizon（输出未来时间步数，默认3=3小时）
        epochs: 训练轮数
        batch_size: 批次大小
        use_cuda: 是否使用GPU
    """
    print("=" * 70)
    print("城市交通流量预测模型训练 - 1小时间隔")
    print("=" * 70)
    
    # 检查数据文件是否存在（支持从项目根目录或models目录运行）
    if not os.path.exists(data_path):
        # 尝试从父目录查找
        alt_path = '../' + data_path
        if os.path.exists(alt_path):
            data_path = alt_path
            print(f"使用备用路径: {data_path}")
        else:
            print(f"错误: 数据文件 {data_path} 不存在")
            print("请先运行 crawl_traffic_data.py 生成数据")
            return None
    
    # 设置设备
    device = torch.device('cuda' if torch.cuda.is_available() and use_cuda else 'cpu')
    print(f"\n使用设备: {device}")
    
    # 加载数据
    df = pd.read_csv(data_path)
    print(f"\n数据形状: {df.shape}")
    print(f"数据列: {list(df.columns)}")
    
    # 验证数据为1小时间隔（取唯一时间戳检测，兼容多监测点合并数据）
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        unique_ts = df['timestamp'].drop_duplicates().sort_values()
        if len(unique_ts) >= 2:
            diffs = unique_ts.diff().dropna()
            typical_diff = diffs.mode().iloc[0] if len(diffs.mode()) > 0 else diffs.median()
            diff_hours = typical_diff.total_seconds() / 3600
            if not (30 <= diff_hours <= 90):
                print(f"[WARN] 数据间隔 {diff_hours:.0f} 小时, 建议30~90分钟")
            print(f"[OK] 确认数据间隔: {diff_hours:.0f} 小时")
    
    # 使用增强的数据处理器（包含缺失值处理、异常值处理、特征工程）
    print("\n使用增强的数据处理器...")
    processor = EnhancedTrafficDataProcessor(
        feature_columns=[],
        target_column='vehicle_flow',
        seq_length=seq_length,
        prediction_horizon=prediction_horizon
    )
    
    # 加载、清洗、特征工程（一步完成）
    df_clean = processor.load_and_clean_data(data_path)
    df_featured = processor.feature_engineering(df_clean)
    
    # 【关键步骤1】先按时间顺序划分数据集，防止未来信息泄漏
    df_train, df_val, df_test = processor.split_train_val_test(df_featured, train_ratio=0.7, val_ratio=0.1)
    
    # 【关键步骤2】只在训练集上fit scaler，然后transform所有集
    # 注意：此处顺序非常重要！绝对不能先fit全数据再划分！
    X_train, y_train = processor.prepare_data(df_train, fit_scaler=True)
    X_val, y_val = processor.prepare_data(df_val, fit_scaler=False)
    X_test, y_test = processor.prepare_data(df_test, fit_scaler=False)
    
    print(f"\n最终样本数:")
    print(f"  训练集: {X_train.shape[0]}")
    print(f"  验证集: {X_val.shape[0]}")
    print(f"  测试集: {X_test.shape[0]}")
    print(f"  特征维度: {X_train.shape[2]}")
    
    # 计算每个epoch的批次数
    batches_per_epoch = len(X_train) // batch_size
    total_batches = batches_per_epoch * epochs
    print(f"\n训练配置:")
    print(f"  每Epoch批次数: {batches_per_epoch}")
    print(f"  总训练批次数: {total_batches} ({batches_per_epoch} 批/epoch × {epochs} epochs)")
    print(f"  预计训练时间: 约 {epochs * 2} 分钟（CPU）/ {epochs * 0.5} 分钟（GPU）")
    print(f"  时间尺度: 1小时级（段时日序）")
    
    # 创建数据加载器
    train_dataset = TensorDataset(
        torch.FloatTensor(X_train),
        torch.FloatTensor(y_train)
    )
    val_dataset = TensorDataset(
        torch.FloatTensor(X_val),
        torch.FloatTensor(y_val)
    )
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False)
    
    # 模型参数（1小时级短时序）
    input_size = X_train.shape[2]
    output_size = prediction_horizon
    hidden_size = 128
    num_layers = 2
    dropout = 0.2
    learning_rate = 0.001

    print(f"\n模型配置（1小时级短时序）:")
    print(f"  输入维度: {input_size} （增强特征）")
    print(f"  隐藏层大小: {hidden_size}")
    print(f"  RNN层数: {num_layers}")
    print(f"  序列长度: {seq_length}")
    print(f"  预测 horizon: {prediction_horizon} 步（1小时/步）")
    print(f"  学习率: {learning_rate}")
    print(f"  Dropout: {dropout}")

    print(f"\n正在构建LSTM模型...")
    lstm_model = LSTMTrafficPredictor(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        output_size=output_size,
        dropout=dropout,
        use_attention=True
    )
    lstm_model.to(device)
    print(lstm_model)
    print(f"\nLSTM模型参数总数: {sum(p.numel() for p in lstm_model.parameters()):,}\n")

    print(f"正在构建GRU模型...")
    gru_model = GRUTrafficPredictor(
        input_size=input_size,
        hidden_size=hidden_size,
        num_layers=num_layers,
        output_size=output_size,
        dropout=dropout,
        use_attention=True
    )
    gru_model.to(device)
    print(gru_model)
    print(f"\nGRU模型参数总数: {sum(p.numel() for p in gru_model.parameters()):,}\n")

    # 创建训练管理器
    noise_schedule = {'max_noise_std': 0.03, 'warmup_ratio': 0.5}

    trainer_lstm = TrainingManager(lstm_model, device=device, noise_schedule=noise_schedule)
    trainer_gru = TrainingManager(gru_model, device=device, noise_schedule=noise_schedule)

    trainer_lstm.criterion = StandardMSELoss()
    trainer_gru.criterion = StandardMSELoss()
    
    # 训练LSTM模型
    print("\n" + "=" * 70)
    print("开始训练LSTM模型")
    print("=" * 70)
    trainer_lstm.train(train_loader, val_loader, epochs=epochs)
    
    # 训练GRU模型
    print("\n" + "=" * 70)
    print("开始训练GRU模型")
    print("=" * 70)
    trainer_gru.train(train_loader, val_loader, epochs=epochs)
    
    # 创建融合模型（LSTM 30% + GRU 70%）
    print("\n" + "=" * 70)
    print("创建融合模型 (LSTM 30% + GRU 70%)")
    print("=" * 70)
    ensemble = EnsemblePredictor(
        models=[lstm_model, gru_model],
        weights=[0.3, 0.7]
    )
    
    # 评估模型
    print("\n正在评估融合模型...")
    y_pred_scaled = ensemble.predict(X_test)
    y_test_actual = processor.inverse_transform_target(y_test)
    y_pred_actual = processor.inverse_transform_target(y_pred_scaled)
    
    y_pred_actual = np.maximum(y_pred_actual, 0)
    
    # ---- 单独评估 LSTM 和 GRU ----
    print("\n" + "=" * 70)
    print("单独评估 LSTM 与 GRU")
    print("=" * 70)
    y_lstm_scaled = trainer_lstm.predict(X_test)
    y_lstm_actual = processor.inverse_transform_target(y_lstm_scaled)
    y_lstm_actual = np.maximum(y_lstm_actual, 0)

    y_gru_scaled = trainer_gru.predict(X_test)
    y_gru_actual = processor.inverse_transform_target(y_gru_scaled)
    y_gru_actual = np.maximum(y_gru_actual, 0)

    lstm_metrics = evaluate_model(y_test_actual[:, 0], y_lstm_actual[:, 0], title="LSTM+Attention")
    gru_metrics = evaluate_model(y_test_actual[:, 0], y_gru_actual[:, 0], title="GRU+Attention")
    ens_metrics = evaluate_model(y_test_actual[:, 0], y_pred_actual[:, 0], title="Ensemble")

    # ---- 运行三个基线模型 ----
    print("\n" + "=" * 70)
    print("运行基线模型 (Persistence / 历史均值 / SVR)")
    print("=" * 70)
    baseline_results = _run_baselines(X_test, y_test, processor)

    # ---- 打印对比表 ----
    _print_comparison_table(lstm_metrics, gru_metrics, ens_metrics, baseline_results)
    
    if prediction_horizon > 1:
        _evaluate_multistep(y_test_actual, y_pred_actual, prediction_horizon)
    else:
        _evaluate_singlestep(y_test_actual, y_pred_actual, processor)
    
    # 绘制预测结果对比图
    print("\n正在生成预测结果图表...")
    plt.figure(figsize=(16, 6))
    
    if prediction_horizon > 1:
        y_test_flat = y_test_actual.flatten()
        y_pred_flat = y_pred_actual.flatten()
        plot_n = min(500, len(y_test_flat))
    else:
        y_test_flat = y_test_actual.flatten()
        y_pred_flat = y_pred_actual.flatten()
        plot_n = min(200, len(y_test_flat))
    
    plt.subplot(1, 2, 1)
    plt.plot(y_test_flat[:plot_n], label='实际流量', linewidth=2, alpha=0.7)
    plt.plot(y_pred_flat[:plot_n], label='预测流量', linewidth=2, alpha=0.7)
    plt.xlabel('时间步')
    plt.ylabel('车流量 (辆/小时)')
    plt.title('交通流量预测对比')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.subplot(1, 2, 2)
    plt.scatter(y_test_flat, y_pred_flat, alpha=0.5, s=10)
    min_val = min(y_test_flat.min(), y_pred_flat.min())
    max_val = max(y_test_flat.max(), y_pred_flat.max())
    plt.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='完美预测')
    plt.xlabel('实际值')
    plt.ylabel('预测值')
    plt.title('实际值 vs 预测值')
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('traffic_prediction_result.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("预测结果图已保存为 'traffic_prediction_result.png'")
    
    # 绘制训练历史
    trainer_lstm.plot_training_history()
    
    # 保存模型到项目根目录
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print("\n正在保存模型...")
    lstm_save = os.path.join(project_root, 'best_LSTMTrafficPredictor.pth')
    gru_save = os.path.join(project_root, 'best_GRUTrafficPredictor.pth')
    torch.save(lstm_model.state_dict(), lstm_save)
    torch.save(gru_model.state_dict(), gru_save)
    print("模型已保存:")
    print(f"  - {lstm_save}")
    print(f"  - {gru_save}")
    
    # 保存 scaler 参数（用于预测时的数据标准化）
    import joblib

    feature_columns = processor.feature_columns
    feature_scaler = processor.feature_scaler
    target_scaler = processor.target_scaler

    assert len(feature_columns) > 0, \
        f"feature_columns 为空，无法保存 scaler！请确保 prepare_data() 已正确执行。"
    assert hasattr(feature_scaler, 'center_') and feature_scaler.center_ is not None, \
        "feature_scaler 未拟合，无法保存！"
    assert hasattr(target_scaler, 'data_min_') and target_scaler.data_min_ is not None, \
        "target_scaler 未拟合，无法保存！"
    assert len(feature_columns) == feature_scaler.center_.shape[0], \
        f"feature_columns 数量({len(feature_columns)})与 scaler 拟合维度({feature_scaler.center_.shape[0]})不一致！"

    scaler_data = {
        'feature_scaler': feature_scaler,
        'target_scaler': target_scaler,
        'feature_columns': feature_columns,
        'target_column': processor.target_column,
        'seq_length': processor.seq_length,
        'prediction_horizon': processor.prediction_horizon
    }
    scaler_path = os.path.join(project_root, 'scaler_params.pkl')
    joblib.dump(scaler_data, scaler_path)
    print("Scaler参数已保存:")
    print(f"  - scaler_params.pkl (特征列: {len(feature_columns)} 个)")
    
    # 显示示例预测
    print("\n示例预测结果:")
    print("-" * 70)
    sample_indices = [0, 10, 20, 30, 40]
    for idx in sample_indices:
        if idx < len(y_test_actual):
            actual = y_test_actual[idx][0]
            predicted = y_pred_actual[idx][0]
            # 修复误差计算：避免除以0
            if actual != 0:
                error = abs(actual - predicted) / abs(actual) * 100
            else:
                error = abs(predicted) * 100  # 如果实际值为0，用预测值作为误差参考
            
            print(f"样本 {idx+1:2d}: 实际 = {actual:8.0f} 辆, "
                  f"预测 = {predicted:8.0f} 辆, "
                  f"误差 = {error:5.2f}%")
    
    print("\n" + "=" * 70)
    print("模型训练完成!")
    print("=" * 70)
    
    return lstm_model, gru_model, processor, ensemble


if __name__ == '__main__':
    data_files = [
        'dataset/madrid_3sensors/MAD_4051.csv',
    ]

    for path in data_files:
        print(f'\n\n{"#"*70}')
        print(f'#  训练: {path}')
        print(f'{"#"*70}\n')
        train_traffic_model(
            data_path=path,
            seq_length=6,
            prediction_horizon=3,
            epochs=120,
            batch_size=64,
            use_cuda=True
        )
