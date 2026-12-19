# main.py - 模型定义和训练管理器（仅支持1小时间隔数据）
# 数据处理器请见 enhanced_data_processor.py
# 训练脚本请见 train_traffic_model.py

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


class LSTMTrafficPredictor(nn.Module):
    """LSTM交通流量预测模型（1小时级短时序预测）

    专为段时日间尺度（1-6小时）预测设计：
    - 较小的隐藏层尺寸，适合快速推理
    - 较少的网络层数，避免过拟合
    - 小时级时间嵌入（24小时=1天 + 7天嵌入）
    - 轻量级注意力机制
    """

    def __init__(self, input_size, hidden_size=128, num_layers=2, output_size=1,
                 dropout=0.2, use_attention=True):
        super(LSTMTrafficPredictor, self).__init__()

        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.use_attention = use_attention

        self.rnn = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )

        self.minute_embed = nn.Embedding(1440, 16)
        self.hour_embed = nn.Embedding(24, 8)

        if use_attention:
            self.attention = nn.Sequential(
                nn.Linear(hidden_size + 24, hidden_size // 2),
                nn.Tanh(),
                nn.Linear(hidden_size // 2, 1)
            )

        self.fc_layers = nn.Sequential(
            nn.Linear(hidden_size, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, output_size)
        )

    def forward(self, x, time_features=None):
        device = x.device
        batch_size, seq_len, _ = x.size()

        h0 = torch.zeros(self.num_layers, batch_size, self.hidden_size).to(device)
        c0 = torch.zeros(self.num_layers, batch_size, self.hidden_size).to(device)

        rnn_out, _ = self.rnn(x, (h0, c0))

        if time_features is not None and self.use_attention:
            if time_features.dim() == 2:
                time_features = time_features.unsqueeze(1).expand(-1, seq_len, -1)

            combined = torch.cat([rnn_out, time_features], dim=-1)

            attn_scores = self.attention(combined)
            attn_weights = torch.softmax(attn_scores, dim=1)

            out = torch.sum(attn_weights * rnn_out, dim=1)
        else:
            out = rnn_out[:, -1, :]

        out = self.fc_layers(out)
        return out


class GRUTrafficPredictor(nn.Module):
    """GRU交通流量预测模型（1小时级短时序预测）"""

    def __init__(self, input_size, hidden_size=128, num_layers=2, output_size=1,
                 dropout=0.2, use_attention=True):
        super(GRUTrafficPredictor, self).__init__()

        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.use_attention = use_attention

        self.rnn = nn.GRU(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=dropout if num_layers > 1 else 0
        )

        self.minute_embed = nn.Embedding(1440, 16)
        self.hour_embed = nn.Embedding(24, 8)

        if use_attention:
            self.attention = nn.Sequential(
                nn.Linear(hidden_size + 24, hidden_size // 2),
                nn.Tanh(),
                nn.Linear(hidden_size // 2, 1)
            )

        self.fc_layers = nn.Sequential(
            nn.Linear(hidden_size, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, output_size)
        )

    def forward(self, x, time_features=None):
        device = x.device
        batch_size, seq_len, _ = x.size()

        h0 = torch.zeros(self.num_layers, batch_size, self.hidden_size).to(device)

        rnn_out, _ = self.rnn(x, h0)

        if time_features is not None and self.use_attention:
            if time_features.dim() == 2:
                time_features = time_features.unsqueeze(1).expand(-1, seq_len, -1)

            combined = torch.cat([rnn_out, time_features], dim=-1)
            attn_scores = self.attention(combined)
            attn_weights = torch.softmax(attn_scores, dim=1)
            out = torch.sum(attn_weights * rnn_out, dim=1)
        else:
            out = rnn_out[:, -1, :]

        out = self.fc_layers(out)
        return out


class EnsemblePredictor:
    """多模型融合预测器"""

    def __init__(self, models, weights=None):
        self.models = models
        self.weights = weights or [1.0 / len(models)] * len(models)

    def predict(self, X, time_features=None):
        """加权融合预测"""
        # 输入维度验证
        expected_seq_length = 6

        if len(X.shape) != 3:
            raise ValueError(f"输入X的维度应为3维，实际为{len(X.shape)}维，形状: {X.shape}")

        batch_size, seq_length, feature_dim = X.shape

        if seq_length != expected_seq_length:
            raise ValueError(f"输入序列长度应为{expected_seq_length}，实际为{seq_length}，形状: {X.shape}")

        predictions = []

        for model in self.models:
            model.eval()
            X_tensor = torch.FloatTensor(X).to(next(model.parameters()).device)

            with torch.no_grad():
                if time_features is not None:
                    time_tensor = torch.FloatTensor(time_features).to(next(model.parameters()).device)
                    if time_tensor.dim() == 1:
                        time_tensor = time_tensor.unsqueeze(0)
                    pred = model(X_tensor, time_features=time_tensor).cpu().numpy()
                else:
                    pred = model(X_tensor).cpu().numpy()
                predictions.append(pred)

        final_prediction = np.average(predictions, weights=self.weights, axis=0)
        return final_prediction

    def add_model(self, model, weight=1.0):
        """添加新模型到融合器"""
        self.models.append(model)
        total_weight = sum(self.weights) + weight
        self.weights = [w / total_weight for w in self.weights]
        self.weights.append(weight / total_weight)


class StandardMSELoss(nn.Module):
    """标准MSE损失"""

    def __init__(self):
        super(StandardMSELoss, self).__init__()

    def forward(self, outputs, targets):
        return torch.mean((outputs - targets) ** 2)


class StackingEnsemble(nn.Module):
    """Stacking堆叠集成模型"""

    def __init__(self, base_models, meta_hidden_size=64):
        super(StackingEnsemble, self).__init__()
        self.base_models = nn.ModuleList(base_models)

        self.meta_learner = nn.Sequential(
            nn.Linear(len(base_models), meta_hidden_size),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(meta_hidden_size, 1)
        )

    def forward(self, x):
        base_preds = []
        for model in self.base_models:
            model.eval()
            with torch.no_grad():
                pred = model(x)
            base_preds.append(pred)

        stacked = torch.cat(base_preds, dim=1)
        final_pred = self.meta_learner(stacked)
        return final_pred


class TrainingManager:
    """训练管理器（带Early Stopping、梯度裁剪和Scheduled Sampling）"""

    def __init__(self, model, device='cpu', noise_schedule=None):
        self.model = model.to(device)
        self.device = device
        self.criterion = StandardMSELoss()
        self.optimizer = torch.optim.Adam(
            model.parameters(),
            lr=0.001,
            weight_decay=1e-4
        )
        self.scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer, mode='min', factor=0.5, patience=8
        )
        self.train_losses = []
        self.val_losses = []
        self.best_val_loss = float('inf')
        self.early_stop_counter = 0
        self.early_stop_patience = 25
        self.noise_schedule = noise_schedule or {}

    def _get_noise_std(self, epoch, total_epochs):
        if not self.noise_schedule:
            return 0.0
        max_noise = self.noise_schedule.get('max_noise_std', 0.03)
        warmup_ratio = self.noise_schedule.get('warmup_ratio', 0.5)
        warmup_end = int(total_epochs * warmup_ratio)
        if epoch >= warmup_end:
            return max_noise
        return max_noise * (epoch / max(warmup_end, 1))

    def train(self, train_loader, val_loader, epochs=120):
        """训练模型（带Early Stopping和Scheduled Sampling噪声）"""
        print("开始训练...")
        if self.noise_schedule:
            print(f"Scheduled Sampling: max_noise={self.noise_schedule.get('max_noise_std', 0.03)}, "
                  f"warmup={self.noise_schedule.get('warmup_ratio', 0.5)}")
        print("=" * 60)

        for epoch in range(epochs):
            self.model.train()
            train_loss = 0
            noise_std = self._get_noise_std(epoch, epochs)

            for batch_X, batch_y in train_loader:
                batch_X = batch_X.to(self.device)
                batch_y = batch_y.to(self.device)

                if noise_std > 0:
                    noise = torch.randn_like(batch_X) * noise_std
                    batch_X = batch_X + noise

                self.optimizer.zero_grad()
                outputs = self.model(batch_X)

                if torch.isnan(outputs).any():
                    print(f"[警告] 模型输出包含 NaN，跳过此批次")
                    continue

                neg_penalty = torch.clamp(-outputs, min=0).mean() * 0.1
                loss = self.criterion(outputs, batch_y) + neg_penalty

                if torch.isnan(loss) or torch.isinf(loss):
                    print(f"[警告] 损失为 NaN/Inf，跳过此批次")
                    continue

                loss.backward()

                grad_norm = 0.0
                has_nan_grad = False
                for p in self.model.parameters():
                    if p.grad is not None:
                        if torch.isnan(p.grad).any():
                            has_nan_grad = True
                            break
                        grad_norm += p.grad.data.norm(2).item() ** 2
                if has_nan_grad:
                    print(f"[警告] 梯度包含 NaN，跳过此批次")
                    self.optimizer.zero_grad()
                    continue

                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=1.0)
                self.optimizer.step()

                train_loss += loss.item()

            avg_train_loss = train_loss / len(train_loader)
            self.train_losses.append(avg_train_loss)

            avg_val_loss = self.validate(val_loader)
            self.val_losses.append(avg_val_loss)
            self.scheduler.step(avg_val_loss)

            if avg_val_loss < self.best_val_loss:
                self.best_val_loss = avg_val_loss
                self.early_stop_counter = 0
                torch.save(self.model.state_dict(), f'best_{type(self.model).__name__}.pth')
            else:
                self.early_stop_counter += 1
                if self.early_stop_counter >= self.early_stop_patience:
                    print(f"\nEarly Stopping触发! 连续{self.early_stop_patience}轮验证损失未下降")
                    print(f"最佳验证损失: {self.best_val_loss:.6f}")
                    self.model.load_state_dict(torch.load(f'best_{type(self.model).__name__}.pth'))
                    break

            if (epoch + 1) % 5 == 0:
                print(f'Epoch [{epoch+1}/{epochs}], '
                      f'Train Loss: {avg_train_loss:.6f}, '
                      f'Val Loss: {avg_val_loss:.6f}, '
                      f'LR: {self.optimizer.param_groups[0]["lr"]:.6f}')

        print("=" * 60)
        print("训练完成!")

    def validate(self, val_loader):
        """验证模型"""
        self.model.eval()
        val_loss = 0

        with torch.no_grad():
            for batch_X, batch_y in val_loader:
                batch_X = batch_X.to(self.device)
                batch_y = batch_y.to(self.device)
                outputs = self.model(batch_X)
                loss = self.criterion(outputs, batch_y)
                val_loss += loss.item()

        return val_loss / len(val_loader)

    def predict(self, X):
        """预测"""
        self.model.eval()
        X_tensor = torch.FloatTensor(X).to(self.device)

        with torch.no_grad():
            predictions = self.model(X_tensor)

        return predictions.cpu().numpy()

    def plot_training_history(self):
        """绘制训练历史"""
        plt.figure(figsize=(12, 5))

        plt.subplot(1, 2, 1)
        plt.plot(self.train_losses, label='Training Loss', linewidth=2)
        plt.xlabel('Epoch')
        plt.ylabel('Loss')
        plt.title('Training Loss Over Epochs')
        plt.legend()
        plt.grid(True)

        plt.subplot(1, 2, 2)
        plt.plot(self.val_losses, label='Validation Loss', linewidth=2, color='orange')
        plt.xlabel('Epoch')
        plt.ylabel('Loss')
        plt.title('Validation Loss Over Epochs')
        plt.legend()
        plt.grid(True)

        plt.tight_layout()
        plt.savefig('training_history.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("训练历史图已保存为 'training_history.png'")


def evaluate_model(y_true, y_pred, title="Model Performance"):
    """评估模型性能（返回5指标）"""
    yt = np.asarray(y_true).flatten()
    yp = np.asarray(y_pred).flatten()
    mse = mean_squared_error(yt, yp)
    rmse = np.sqrt(mse)
    mae = mean_absolute_error(yt, yp)
    r2 = r2_score(yt, yp)
    mape = np.mean(np.where(yt != 0, np.abs((yt - yp) / yt) * 100, 0))

    print("\n" + "=" * 60)
    print(f"{title}")
    print("=" * 60)
    print(f"均方误差 (MSE):  {mse:.6f}")
    print(f"均方根误差 (RMSE): {rmse:.6f}")
    print(f"平均绝对误差 (MAE): {mae:.6f}")
    print(f"MAPE:             {mape:.2f}%")
    print(f"R² 分数:          {r2:.6f}")
    print("=" * 60)

    return {'MSE': mse, 'RMSE': rmse, 'MAE': mae, 'MAPE': mape, 'R2': r2}


def plot_predictions(y_true, y_pred, title="Prediction vs Actual"):
    """绘制预测结果对比图"""
    plt.figure(figsize=(14, 6))

    plt.subplot(1, 2, 1)
    plt.plot(y_true[:200], label='Actual Values', linewidth=2, alpha=0.7)
    plt.plot(y_pred[:200], label='Predicted Values', linewidth=2, alpha=0.7)
    plt.xlabel('Time Step')
    plt.ylabel('Value')
    plt.title(title)
    plt.legend()
    plt.grid(True, alpha=0.3)

    plt.subplot(1, 2, 2)
    plt.scatter(y_true, y_pred, alpha=0.5, s=10)
    min_val = min(y_true.min(), y_pred.min())
    max_val = max(y_true.max(), y_pred.max())
    plt.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='Perfect Prediction')
    plt.xlabel('Actual Values')
    plt.ylabel('Predicted Values')
    plt.title('Actual vs Predicted Scatter Plot')
    plt.legend()
    plt.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig('predictions_result.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("预测结果图已保存为 'predictions_result.png'")
