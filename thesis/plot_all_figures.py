"""
论文图表生成脚本
使用 run_experiment.py 运行后产生的 experiment_results.json 和 plot_data.npz 绘图
"""
import json
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from matplotlib.gridspec import GridSpec

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

R2_LABEL = 'R2'  # 避免 SimHei 字体不支持 ² 字符

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_JSON = os.path.join(BASE_DIR, 'experiment_results.json')
PLOT_DATA_NPZ = os.path.join(BASE_DIR, 'plot_data.npz')

MODEL_NAMES_CN = {
    'persistence': 'Persistence',
    'historical_mean': 'Historical Mean',
    'svr': 'SVR',
    'lstm': 'LSTM+Attention',
    'gru': 'GRU+Attention',
    'ensemble': 'Ensemble',
}
MODEL_ORDER = ['persistence', 'historical_mean', 'svr', 'lstm', 'gru', 'ensemble']
MODEL_COLORS = {
    'persistence': '#d62728',
    'historical_mean': '#ff7f0e',
    'svr': '#2ca02c',
    'lstm': '#1f77b4',
    'gru': '#9467bd',
    'ensemble': '#8c564b',
}


def _get_or_alt(plot_data, *keys):
    """尝试多个键名获取数据，兼容新旧格式"""
    for key in keys:
        val = plot_data.get(key)
        if val is not None:
            return val
    return None


def load_data():
    with open(RESULTS_JSON, 'r', encoding='utf-8') as f:
        results = json.load(f)

    if os.path.exists(PLOT_DATA_NPZ):
        plot_data = np.load(PLOT_DATA_NPZ, allow_pickle=True)
        y_test = plot_data.get('y_test')
        pred_persistence = _get_or_alt(plot_data, 'pred_persistence')
        pred_historical_mean = _get_or_alt(plot_data, 'pred_historical_mean')
        pred_svr = _get_or_alt(plot_data, 'pred_svr')
        pred_lstm = _get_or_alt(plot_data, 'pred_lstm', 'y_pred_lstm')
        pred_gru = _get_or_alt(plot_data, 'pred_gru', 'y_pred_gru')
        pred_ensemble = _get_or_alt(plot_data, 'pred_ensemble', 'y_pred_ensemble')
        lstm_train_losses = _get_or_alt(plot_data, 'lstm_train_losses')
        lstm_val_losses = _get_or_alt(plot_data, 'lstm_val_losses')
        gru_train_losses = _get_or_alt(plot_data, 'gru_train_losses')
        gru_val_losses = _get_or_alt(plot_data, 'gru_val_losses')
    else:
        print(f"警告: {PLOT_DATA_NPZ} 不存在，部分图片将无法生成。")
        print("请先运行 run_experiment.py 生成 plot_data.npz 文件。")
        y_test = None
        pred_persistence = None
        pred_historical_mean = None
        pred_svr = None
        pred_lstm = None
        pred_gru = None
        pred_ensemble = None
        lstm_train_losses = None
        lstm_val_losses = None
        gru_train_losses = None
        gru_val_losses = None

    return results, {
        'y_test': y_test,
        'pred_persistence': pred_persistence,
        'pred_historical_mean': pred_historical_mean,
        'pred_svr': pred_svr,
        'pred_lstm': pred_lstm,
        'pred_gru': pred_gru,
        'pred_ensemble': pred_ensemble,
        'lstm_train_losses': lstm_train_losses,
        'lstm_val_losses': lstm_val_losses,
        'gru_train_losses': gru_train_losses,
        'gru_val_losses': gru_val_losses,
    }


def figure1_model_comparison(results, pdict):
    """图1: 六个模型预测对比图"""
    print("生成图1: 六个模型预测对比图...")
    if pdict['y_test'] is None:
        print("  跳过: 缺少 plot_data.npz 数据")
        return

    y_test = pdict['y_test']
    preds = {
        'persistence': pdict['pred_persistence'],
        'historical_mean': pdict['pred_historical_mean'],
        'svr': pdict['pred_svr'],
        'lstm': pdict['pred_lstm'],
        'gru': pdict['pred_gru'],
        'ensemble': pdict['pred_ensemble'],
    }

    n_sample = min(100, len(y_test))
    y_test_sample = y_test[:n_sample, 0]  # 只展示第1步预测
    x_range = np.arange(n_sample)

    fig, axes = plt.subplots(3, 2, figsize=(16, 14))
    fig.suptitle('Six-Model Prediction Comparison Chart', fontsize=16, fontweight='bold')

    for idx, (model_key, pred) in enumerate(preds.items()):
        row, col = idx // 2, idx % 2
        ax = axes[row][col]

        r2_val = results.get(model_key, {}).get('r2', 0)
        rmse_val = results.get(model_key, {}).get('rmse', 0)

        if pred is not None:
            pred_sample = pred[:n_sample, 0]
            ax.plot(x_range, y_test_sample, 'k-', linewidth=1.2, label='True Value', alpha=0.8)
            ax.plot(x_range, pred_sample, '--', color=MODEL_COLORS[model_key],
                    linewidth=1.2, label='Prediction')
            ax.fill_between(x_range, y_test_sample, pred_sample,
                            alpha=0.2, color=MODEL_COLORS[model_key])
            ax.legend(loc='upper right', fontsize=8)
        else:
            ax.text(0.5, 0.5, 'No Data', transform=ax.transAxes,
                    ha='center', va='center', fontsize=14, color='gray')
            ax.set_title(f'{MODEL_NAMES_CN[model_key]} ({R2_LABEL}={r2_val:.3f}, RMSE={rmse_val:.1f})',
                         fontsize=12)
            ax.set_xlabel('Sample Sequence', fontsize=9)
            ax.set_ylabel('Vehicle Flow', fontsize=9)
            ax.grid(True, alpha=0.3)
            continue

    plt.tight_layout()
    fig.savefig(os.path.join(BASE_DIR, 'fig1_model_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)
    print("  图1已保存: fig1_model_comparison.png")


def figure2_step_metrics(results, pdict):
    """图2: 融合模型三个预测步MAE/RMSE/MAPE分层对比图"""
    print("生成图2: 融合模型三个预测步分层对比图...")

    step_metrics = results.get('step_metrics', [])
    if not step_metrics:
        print("  跳过: 缺少 step_metrics 数据")
        return

    steps = [sm['step'] for sm in step_metrics]
    mae_vals = [sm['mae'] for sm in step_metrics]
    rmse_vals = [sm['rmse'] for sm in step_metrics]
    mape_vals = [sm['mape'] for sm in step_metrics]

    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    fig.suptitle('Ensemble Model Performance by Prediction Step', fontsize=14, fontweight='bold')

    colors = ['#1f77b4', '#ff7f0e', '#2ca02c']

    # MAE
    ax = axes[0]
    bars = ax.bar(steps, mae_vals, color=colors[0], alpha=0.85, edgecolor='black', linewidth=0.8)
    for bar, val in zip(bars, mae_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f'{val:.2f}', ha='center', va='bottom', fontsize=10, fontweight='bold')
    ax.set_title('MAE by Prediction Step', fontsize=12)
    ax.set_xlabel('Prediction Step', fontsize=10)
    ax.set_ylabel('MAE', fontsize=10)
    ax.set_xticks(steps)
    ax.grid(True, alpha=0.3, axis='y')

    # RMSE
    ax = axes[1]
    bars = ax.bar(steps, rmse_vals, color=colors[1], alpha=0.85, edgecolor='black', linewidth=0.8)
    for bar, val in zip(bars, rmse_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f'{val:.2f}', ha='center', va='bottom', fontsize=10, fontweight='bold')
    ax.set_title('RMSE by Prediction Step', fontsize=12)
    ax.set_xlabel('Prediction Step', fontsize=10)
    ax.set_ylabel('RMSE', fontsize=10)
    ax.set_xticks(steps)
    ax.grid(True, alpha=0.3, axis='y')

    # MAPE
    ax = axes[2]
    bars = ax.bar(steps, mape_vals, color=colors[2], alpha=0.85, edgecolor='black', linewidth=0.8)
    for bar, val in zip(bars, mape_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
                f'{val:.2f}%', ha='center', va='bottom', fontsize=10, fontweight='bold')
    ax.set_title('MAPE by Prediction Step', fontsize=12)
    ax.set_xlabel('Prediction Step', fontsize=10)
    ax.set_ylabel('MAPE (%)', fontsize=10)
    ax.set_xticks(steps)
    ax.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    fig.savefig(os.path.join(BASE_DIR, 'fig2_ensemble_step_metrics.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)
    print("  图2已保存: fig2_ensemble_step_metrics.png")


def figure3_error_distribution(results, pdict):
    """图3: 融合模型误差分布直方图"""
    print("生成图3: 融合模型误差分布直方图...")

    error_dist = results.get('error_distribution', {})
    if not error_dist:
        print("  跳过: 缺少 error_distribution 数据")
        return

    if pdict['y_test'] is not None and pdict['pred_ensemble'] is not None:
        y_test = pdict['y_test']
        y_pred = pdict['pred_ensemble']

        abs_errors = np.abs(y_test - y_pred)
        flat_abs_errors = abs_errors.flatten()

        mask = y_test != 0
        percent_errors = np.zeros_like(y_test)
        percent_errors[mask] = np.abs((y_test[mask] - y_pred[mask]) / y_test[mask]) * 100
        valid_pe = percent_errors[mask].flatten()
    else:
        flat_abs_errors = None
        valid_pe = None

    categories = list(error_dist.keys())
    counts = list(error_dist.values())
    total = sum(counts)
    percentages = [c / total * 100 for c in counts]

    fig = plt.figure(figsize=(16, 10))
    gs = GridSpec(2, 2, figure=fig, hspace=0.35, wspace=0.3)

    # 子图1: 误差分布饼图
    ax1 = fig.add_subplot(gs[0, 0])
    colors_pie = ['#2ecc71', '#27ae60', '#f1c40f', '#e67e22', '#e74c3c', '#8e44ad']
    wedges, texts, autotexts = ax1.pie(counts, labels=categories, colors=colors_pie,
                                        autopct='%1.1f%%', startangle=90, textprops={'fontsize': 9})
    for at in autotexts:
        at.set_fontweight('bold')
        at.set_fontsize(8)
    ax1.set_title('Ensemble Model Error Distribution (Percentage Error)', fontsize=12, fontweight='bold')

    # 子图2: 误差分布柱状图
    ax2 = fig.add_subplot(gs[0, 1])
    colors_bar = ['#2ecc71', '#27ae60', '#f1c40f', '#e67e22', '#e74c3c', '#8e44ad']
    bars = ax2.bar(range(len(categories)), counts, color=colors_bar, alpha=0.85,
                   edgecolor='black', linewidth=0.8)
    for bar, count, pct in zip(bars, counts, percentages):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(counts) * 0.01,
                 f'{count}\n({pct:.1f}%)', ha='center', va='bottom', fontsize=8)
    ax2.set_xticks(range(len(categories)))
    ax2.set_xticklabels(categories, fontsize=8)
    ax2.set_title('Ensemble Model Error Distribution Count', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Sample Count', fontsize=10)
    ax2.grid(True, alpha=0.3, axis='y')

    # 子图3: 绝对误差分布直方图
    ax3 = fig.add_subplot(gs[1, :])
    if flat_abs_errors is not None:
        ax3.hist(flat_abs_errors, bins=60, color='steelblue', edgecolor='black',
                 alpha=0.75, linewidth=0.5, density=True)
        ax3.axvline(np.mean(flat_abs_errors), color='red', linestyle='--', linewidth=1.5,
                    label=f'Mean={np.mean(flat_abs_errors):.1f}')
        ax3.axvline(np.median(flat_abs_errors), color='orange', linestyle='-', linewidth=1.5,
                    label=f'Median={np.median(flat_abs_errors):.1f}')
        ax3.legend(fontsize=10)
    ax3.set_title('Ensemble Model Absolute Error Distribution Histogram', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Absolute Error', fontsize=10)
    ax3.set_ylabel('Density', fontsize=10)
    ax3.grid(True, alpha=0.3, axis='y')

    fig.savefig(os.path.join(BASE_DIR, 'fig3_error_distribution.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)
    print("  图3已保存: fig3_error_distribution.png")


def figure4_metrics_comparison(results, pdict):
    """图4: 六个模型在RMSE/MAE/R²三个核心指标上的数值对比图"""
    print("生成图4: 六个模型核心指标对比图...")

    fig, axes = plt.subplots(1, 3, figsize=(16, 5.5))
    fig.suptitle('Six-Model Core Metrics Comparison', fontsize=14, fontweight='bold')

    metric_names = ['rmse', 'mae', 'r2']
    metric_labels = ['RMSE', 'MAE', R2_LABEL]
    metric_colors = ['#e74c3c', '#3498db', '#2ecc71']

    for ax_idx, (metric_key, metric_label, color) in enumerate(
        zip(metric_names, metric_labels, metric_colors)):
        ax = axes[ax_idx]
        values = []
        labels = []
        bar_colors = []

        for mkey in MODEL_ORDER:
            if mkey in results:
                values.append(results[mkey].get(metric_key, 0))
                labels.append(MODEL_NAMES_CN[mkey])
                bar_colors.append(MODEL_COLORS[mkey])

        x_pos = np.arange(len(values))
        bars = ax.bar(x_pos, values, color=bar_colors, alpha=0.85, edgecolor='black', linewidth=0.8)

        for bar, val in zip(bars, values):
            if metric_key == 'r2':
                text_y = max(bar.get_height(), 0) + 0.02
            else:
                text_y = bar.get_height() + max(values) * 0.01
            ax.text(bar.get_x() + bar.get_width() / 2, text_y,
                    f'{val:.2f}' if metric_key != 'r2' else f'{val:.4f}',
                    ha='center', va='bottom', fontsize=8, fontweight='bold')

        ax.set_title(metric_label, fontsize=12, fontweight='bold')
        ax.set_xticks(x_pos)
        ax.set_xticklabels(labels, rotation=30, ha='right', fontsize=8)
        ax.set_ylabel(metric_label, fontsize=10)
        ax.grid(True, alpha=0.3, axis='y')

        # 对于RMSE和MAE，标记"越低越好"
        if metric_key != 'r2':
            ax.text(0.98, 0.95, 'Lower is better', transform=ax.transAxes,
                    fontsize=8, ha='right', va='top', style='italic', color='gray')
        else:
            ax.text(0.98, 0.95, 'Higher is better', transform=ax.transAxes,
                    fontsize=8, ha='right', va='top', style='italic', color='gray')

    plt.tight_layout()
    fig.savefig(os.path.join(BASE_DIR, 'fig4_metrics_comparison.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)
    print("  图4已保存: fig4_metrics_comparison.png")


def figure5_loss_curves(results, pdict):
    """图5: LSTM与GRU训练过程损失曲线图"""
    print("生成图5: LSTM与GRU训练过程损失曲线图...")

    lstm_train = pdict.get('lstm_train_losses')
    lstm_val = pdict.get('lstm_val_losses')
    gru_train = pdict.get('gru_train_losses')
    gru_val = pdict.get('gru_val_losses')

    if lstm_train is None or gru_train is None:
        print("  跳过: 缺少训练损失数据")
        return

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    fig.suptitle('LSTM and GRU Training Loss Curves', fontsize=14, fontweight='bold')

    # LSTM损失曲线
    ax = axes[0]
    epochs_lstm = range(1, len(lstm_train) + 1)
    ax.plot(epochs_lstm, lstm_train, 'b-', linewidth=1.5, label='Training Loss', alpha=0.8)
    ax.plot(epochs_lstm, lstm_val, 'r-', linewidth=1.5, label='Validation Loss', alpha=0.8)

    # 标注最佳验证损失
    best_val_idx = np.argmin(lstm_val)
    best_val = lstm_val[best_val_idx]
    ax.annotate(f'Best: {best_val:.4f}',
                xy=(best_val_idx + 1, best_val),
                xytext=(best_val_idx + 8, best_val * 1.5),
                arrowprops=dict(arrowstyle='->', color='darkred', lw=1.2),
                fontsize=9, color='darkred', fontweight='bold')

    ax.set_title('LSTM+Attention Training Process', fontsize=12)
    ax.set_xlabel('Epoch', fontsize=10)
    ax.set_ylabel('Loss (MSE)', fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    # GRU损失曲线
    ax = axes[1]
    epochs_gru = range(1, len(gru_train) + 1)
    ax.plot(epochs_gru, gru_train, 'b-', linewidth=1.5, label='Training Loss', alpha=0.8)
    ax.plot(epochs_gru, gru_val, 'r-', linewidth=1.5, label='Validation Loss', alpha=0.8)

    best_val_idx = np.argmin(gru_val)
    best_val = gru_val[best_val_idx]
    ax.annotate(f'Best: {best_val:.4f}',
                xy=(best_val_idx + 1, best_val),
                xytext=(best_val_idx + 8, best_val * 1.5),
                arrowprops=dict(arrowstyle='->', color='darkred', lw=1.2),
                fontsize=9, color='darkred', fontweight='bold')

    ax.set_title('GRU+Attention Training Process', fontsize=12)
    ax.set_xlabel('Epoch', fontsize=10)
    ax.set_ylabel('Loss (MSE)', fontsize=10)
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    fig.savefig(os.path.join(BASE_DIR, 'fig5_loss_curves.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)
    print("  图5已保存: fig5_loss_curves.png")


def figure6_residual_distribution_and_timeseries(results, pdict):
    """图6: 融合模型预测残差分布及残差时序图"""
    print("生成图6: 预测残差分布及残差时序图...")

    y_test = pdict.get('y_test')
    y_pred = pdict.get('pred_ensemble')

    if y_test is None or y_pred is None:
        print("  跳过: 缺少预测数据")
        return

    residuals = y_test - y_pred

    fig = plt.figure(figsize=(16, 12))
    gs = GridSpec(2, 2, figure=fig, hspace=0.35, wspace=0.3)

    # 子图1: 残差分布直方图 - 第1步
    ax1 = fig.add_subplot(gs[0, 0])
    res_step1 = residuals[:, 0]
    ax1.hist(res_step1, bins=50, color='steelblue', edgecolor='black',
             alpha=0.75, linewidth=0.5, density=True)
    ax1.axvline(0, color='black', linestyle='-', linewidth=0.8)
    ax1.axvline(np.mean(res_step1), color='red', linestyle='--', linewidth=1.5,
                label=f'Mean={np.mean(res_step1):.2f}')
    ax1.axvline(np.median(res_step1), color='orange', linestyle='-', linewidth=1.5,
                label=f'Median={np.median(res_step1):.2f}')
    ax1.legend(fontsize=9)
    ax1.set_title('Step 1 Residual Distribution', fontsize=11, fontweight='bold')
    ax1.set_xlabel('Residual', fontsize=9)
    ax1.set_ylabel('Density', fontsize=9)
    ax1.grid(True, alpha=0.3, axis='y')

    # 子图2: 残差分布直方图 - 所有步
    ax2 = fig.add_subplot(gs[0, 1])
    res_all = residuals.flatten()
    ax2.hist(res_all, bins=60, color='darkgreen', edgecolor='black',
             alpha=0.75, linewidth=0.5, density=True)
    ax2.axvline(0, color='black', linestyle='-', linewidth=0.8)
    ax2.axvline(np.mean(res_all), color='red', linestyle='--', linewidth=1.5,
                label=f'Mean={np.mean(res_all):.2f}')
    ax2.axvline(np.median(res_all), color='orange', linestyle='-', linewidth=1.5,
                label=f'Median={np.median(res_all):.2f}')
    ax2.legend(fontsize=9)
    ax2.set_title('All Steps Residual Distribution', fontsize=11, fontweight='bold')
    ax2.set_xlabel('Residual', fontsize=9)
    ax2.set_ylabel('Density', fontsize=9)
    ax2.grid(True, alpha=0.3, axis='y')

    # 子图3: 残差时序图 - Step 1
    ax3 = fig.add_subplot(gs[1, :])
    n_show = min(200, len(res_step1))
    x_ts = np.arange(n_show)
    ax3.fill_between(x_ts, 0, res_step1[:n_show], alpha=0.3, color='steelblue')
    ax3.plot(x_ts, res_step1[:n_show], 'b-', linewidth=0.8, alpha=0.9)
    ax3.axhline(0, color='black', linestyle='-', linewidth=0.8)
    ax3.axhline(np.mean(res_step1), color='red', linestyle='--', linewidth=1,
                label=f'Mean={np.mean(res_step1):.2f}')
    ax3.axhline(np.mean(res_step1) + np.std(res_step1), color='orange', linestyle=':',
                linewidth=1, label=f'±1σ=[{np.mean(res_step1)-np.std(res_step1):.1f}, {np.mean(res_step1)+np.std(res_step1):.1f}]')
    ax3.axhline(np.mean(res_step1) - np.std(res_step1), color='orange', linestyle=':',
                linewidth=1)
    ax3.legend(fontsize=9)
    ax3.set_title('Step 1 Residual Time Series', fontsize=11, fontweight='bold')
    ax3.set_xlabel('Sample Sequence', fontsize=9)
    ax3.set_ylabel('Residual', fontsize=9)
    ax3.grid(True, alpha=0.3)

    fig.savefig(os.path.join(BASE_DIR, 'fig6_residual_analysis.png'), dpi=300, bbox_inches='tight')
    plt.close(fig)
    print("  图6已保存: fig6_residual_analysis.png")


def main():
    print("=" * 60)
    print("论文图表批量生成脚本")
    print("=" * 60)

    if not os.path.exists(RESULTS_JSON):
        print(f"错误: 找不到 {RESULTS_JSON}")
        print("请先运行 run_experiment.py 生成实验结果。")
        return

    results, pdict = load_data()

    if pdict['y_test'] is None:
        print("\n注意: plot_data.npz 不存在。")
        print("仅基于 experiment_results.json 生成图表...")

    figure1_model_comparison(results, pdict)
    figure2_step_metrics(results, pdict)
    figure3_error_distribution(results, pdict)
    figure4_metrics_comparison(results, pdict)
    figure5_loss_curves(results, pdict)
    figure6_residual_distribution_and_timeseries(results, pdict)

    print("\n" + "=" * 60)
    print("所有图表生成完成!")
    print(f"输出目录: {BASE_DIR}")
    print("生成文件:")
    for fname in [
        'fig1_model_comparison.png',
        'fig2_ensemble_step_metrics.png',
        'fig3_error_distribution.png',
        'fig4_metrics_comparison.png',
        'fig5_loss_curves.png',
        'fig6_residual_analysis.png',
    ]:
        fpath = os.path.join(BASE_DIR, fname)
        if os.path.exists(fpath):
            print(f"  ✓ {fname}")
        else:
            print(f"  ✗ {fname} (未生成)")
    print("=" * 60)


if __name__ == '__main__':
    main()