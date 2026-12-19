"""
训练可视化模块
用于绘制训练过程中的各种指标图表
"""

import matplotlib.pyplot as plt
import numpy as np
from typing import List, Optional
import os


class TrainingVisualizer:
    """训练可视化工具类"""

    def __init__(self, save_dir: str = '.'):
        self.save_dir = save_dir
        os.makedirs(save_dir, exist_ok=True)

    def plot_training_history(
        self,
        train_losses: List[float],
        val_losses: List[float],
        learning_rates: Optional[List[float]] = None,
        filename: str = 'training_history.png'
    ):
        """绘制训练历史（损失和学习率）"""
        fig, axes = plt.subplots(1, 3 if learning_rates else 2, figsize=(18, 5))

        epochs = range(1, len(train_losses) + 1)

        axes[0].plot(epochs, train_losses, 'b-', linewidth=2, label='Training Loss')
        axes[0].plot(epochs, val_losses, 'orange', linewidth=2, label='Validation Loss')
        axes[0].set_xlabel('Epoch', fontsize=12)
        axes[0].set_ylabel('Loss', fontsize=12)
        axes[0].set_title('Training & Validation Loss', fontsize=14, fontweight='bold')
        axes[0].legend(fontsize=10)
        axes[0].grid(True, alpha=0.3)

        axes[1].plot(epochs, val_losses, 'r-', linewidth=2, label='Validation Loss')
        axes[1].axhline(y=min(val_losses), color='g', linestyle='--', label=f'Best: {min(val_losses):.6f}')
        axes[1].set_xlabel('Epoch', fontsize=12)
        axes[1].set_ylabel('Validation Loss', fontsize=12)
        axes[1].set_title('Validation Loss Over Epochs', fontsize=14, fontweight='bold')
        axes[1].legend(fontsize=10)
        axes[1].grid(True, alpha=0.3)

        if learning_rates:
            axes[2].plot(epochs, learning_rates, 'purple', linewidth=2)
            axes[2].set_xlabel('Epoch', fontsize=12)
            axes[2].set_ylabel('Learning Rate', fontsize=12)
            axes[2].set_title('Learning Rate Schedule', fontsize=14, fontweight='bold')
            axes[2].set_yscale('log')
            axes[2].grid(True, alpha=0.3)

        plt.tight_layout()
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"训练历史图已保存: {filepath}")

    def plot_loss_comparison(
        self,
        losses_dict: dict,
        filename: str = 'loss_comparison.png'
    ):
        """绘制多模型损失对比图"""
        plt.figure(figsize=(12, 6))

        for name, losses in losses_dict.items():
            epochs = range(1, len(losses) + 1)
            plt.plot(epochs, losses, linewidth=2, label=name)

        plt.xlabel('Epoch', fontsize=12)
        plt.ylabel('Validation Loss', fontsize=12)
        plt.title('Model Validation Loss Comparison', fontsize=14, fontweight='bold')
        plt.legend(fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()

        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"损失对比图已保存: {filepath}")

    def plot_prediction_samples(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        n_samples: int = 200,
        filename: str = 'prediction_samples.png'
    ):
        """绘制预测样本对比图"""
        n_samples = min(n_samples, len(y_true))
        indices = np.arange(n_samples)

        fig, axes = plt.subplots(2, 1, figsize=(14, 10))

        axes[0].plot(indices, y_true[:n_samples], 'b-', linewidth=2, label='Actual', alpha=0.7)
        axes[0].plot(indices, y_pred[:n_samples], 'r--', linewidth=2, label='Predicted', alpha=0.7)
        axes[0].set_xlabel('Time Step', fontsize=12)
        axes[0].set_ylabel('Traffic Flow', fontsize=12)
        axes[0].set_title('Traffic Flow Prediction: Actual vs Predicted', fontsize=14, fontweight='bold')
        axes[0].legend(fontsize=10)
        axes[0].grid(True, alpha=0.3)

        errors = y_true[:n_samples] - y_pred[:n_samples]
        axes[1].bar(indices, errors, alpha=0.6, color='green')
        axes[1].axhline(y=0, color='r', linestyle='-', linewidth=1)
        axes[1].set_xlabel('Time Step', fontsize=12)
        axes[1].set_ylabel('Prediction Error', fontsize=12)
        axes[1].set_title('Prediction Errors (Actual - Predicted)', fontsize=14, fontweight='bold')
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"预测样本图已保存: {filepath}")

    def plot_scatter_analysis(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        filename: str = 'scatter_analysis.png'
    ):
        """绘制实际值vs预测值的散点图分析"""
        fig, axes = plt.subplots(1, 2, figsize=(14, 6))

        axes[0].scatter(y_true, y_pred, alpha=0.5, s=10, c='blue')
        min_val = min(y_true.min(), y_pred.min())
        max_val = max(y_true.max(), y_pred.max())
        axes[0].plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='Perfect Prediction')
        axes[0].set_xlabel('Actual Values', fontsize=12)
        axes[0].set_ylabel('Predicted Values', fontsize=12)
        axes[0].set_title('Actual vs Predicted Scatter Plot', fontsize=14, fontweight='bold')
        axes[0].legend(fontsize=10)
        axes[0].grid(True, alpha=0.3)

        errors = y_true - y_pred
        axes[1].hist(errors, bins=50, alpha=0.7, color='green', edgecolor='black')
        axes[1].axvline(x=0, color='r', linestyle='--', linewidth=2)
        axes[1].set_xlabel('Prediction Error', fontsize=12)
        axes[1].set_ylabel('Frequency', fontsize=12)
        axes[1].set_title('Prediction Error Distribution', fontsize=14, fontweight='bold')
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"散点分析图已保存: {filepath}")

    def plot_error_heatmap(
        self,
        errors: np.ndarray,
        filename: str = 'error_heatmap.png'
    ):
        """绘制误差热力图（按时间段）"""
        plt.figure(figsize=(12, 6))

        hours = errors.shape[0] if len(errors.shape) > 0 else len(errors)
        plt.bar(range(hours), errors, alpha=0.7, color='coral')
        plt.axhline(y=np.mean(errors), color='blue', linestyle='--', label=f'Mean: {np.mean(errors):.2f}')
        plt.xlabel('Hour of Day', fontsize=12)
        plt.ylabel('Average Error', fontsize=12)
        plt.title('Prediction Error by Hour of Day', fontsize=14, fontweight='bold')
        plt.legend(fontsize=10)
        plt.grid(True, alpha=0.3)

        plt.tight_layout()
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        print(f"误差热力图已保存: {filepath}")

    def generate_training_report(
        self,
        train_losses: List[float],
        val_losses: List[float],
        learning_rates: Optional[List[float]] = None,
        metrics: Optional[dict] = None
    ) -> str:
        """生成训练报告"""
        report = []
        report.append("=" * 70)
        report.append("训练报告")
        report.append("=" * 70)
        report.append(f"总训练轮数: {len(train_losses)}")
        report.append(f"最终训练损失: {train_losses[-1]:.6f}")
        report.append(f"最终验证损失: {val_losses[-1]:.6f}")
        report.append(f"最佳验证损失: {min(val_losses):.6f}")
        report.append(f"最佳验证损失epoch: {val_losses.index(min(val_losses)) + 1}")
        
        if learning_rates:
            report.append(f"初始学习率: {learning_rates[0]:.2e}")
            report.append(f"最终学习率: {learning_rates[-1]:.2e}")
        
        if metrics:
            report.append("\n模型评估指标:")
            for key, value in metrics.items():
                report.append(f"  {key}: {value:.6f}" if isinstance(value, float) else f"  {key}: {value}")
        
        report.append("=" * 70)
        return "\n".join(report)
