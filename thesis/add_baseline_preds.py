"""
轻量脚本：仅运行基线模型（Persistence、历史均值、SVR），
将预测值追加到已有的 plot_data.npz 中。
无需重新训练 LSTM/GRU/Ensemble。
"""
import sys
import os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from thesis.run_experiment import ExperimentRunner

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PLOT_DATA_NPZ = os.path.join(BASE_DIR, 'plot_data.npz')


def main():
    print("=" * 60)
    print("仅运行基线模型，补充 plot_data.npz 中的预测数据")
    print("=" * 60)

    runner = ExperimentRunner()

    print("\n步骤1: 加载和预处理数据...")
    runner.load_and_preprocess_data()

    print("\n步骤2: 运行基线模型...")
    _, pred_persistence = runner.persistence_model()
    _, pred_historical_mean = runner.historical_mean_model()
    _, pred_svr = runner.svr_model()

    print("\n步骤3: 合并到 plot_data.npz...")
    if os.path.exists(PLOT_DATA_NPZ):
        existing = dict(np.load(PLOT_DATA_NPZ, allow_pickle=True))
    else:
        existing = {}

    existing['y_test'] = runner.target_scaler.inverse_transform(runner.y_test)
    existing['pred_persistence'] = pred_persistence
    existing['pred_historical_mean'] = pred_historical_mean
    existing['pred_svr'] = pred_svr

    np.savez(PLOT_DATA_NPZ, **existing)
    print(f"已更新: {PLOT_DATA_NPZ}")
    print("新增键: pred_persistence, pred_historical_mean, pred_svr")

    print("\n完成! 现在可以运行 plot_all_figures.py 生成完整图表。")


if __name__ == '__main__':
    main()