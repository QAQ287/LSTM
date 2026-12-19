"""
模型结构图绘制脚本
图X: LSTM + Attention 模型结构图
图Y: GRU + Attention 模型结构图
图Z: Ensemble 融合模型结构图

基于项目 models/main.py 实际代码绘制
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch
import numpy as np

plt.rcParams['font.family'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 14


def draw_rounded_box(ax, xy, width, height, facecolor, edgecolor='#333333',
                     linewidth=1.5, text='', text_color='white', fontsize=15,
                     fontweight='bold', boxstyle='round,pad=0.15'):
    bbox = dict(boxstyle=boxstyle, facecolor=facecolor, edgecolor=edgecolor,
                linewidth=linewidth, alpha=0.95)
    ax.text(xy[0] + width / 2, xy[1] + height / 2, text,
            ha='center', va='center', fontsize=fontsize,
            fontweight=fontweight, color=text_color, bbox=bbox)


def draw_arrow(ax, start, end, color='#555555', linewidth=1.5, style='->',
               connectionstyle='arc3,rad=0'):
    ax.annotate('', xy=end, xytext=start,
                arrowprops=dict(arrowstyle=style, color=color,
                                lw=linewidth, connectionstyle=connectionstyle))


def draw_layer_box(ax, xy, width, height, color, label, sublabel='',
                   text_color='white', fontsize=15):
    draw_rounded_box(ax, xy, width, height, color, text=label,
                     text_color=text_color, fontsize=fontsize)
    if sublabel:
        ax.text(xy[0] + width / 2, xy[1] - 0.12, sublabel,
                ha='center', va='top', fontsize=11, color='#666666',
                style='italic')


# ============================================================
# 图X: LSTM + Attention 模型结构图
# ============================================================
def plot_lstm_attention():
    fig, ax = plt.subplots(1, 1, figsize=(14, 10))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis('off')
    ax.set_title('LSTM + Attention 模型结构图\n', fontsize=18, fontweight='bold',
                 color='#1a237e')

    # ---- 输入层 ----
    draw_layer_box(ax, (0.5, 6.8), 2.8, 1.2, '#1565C0',
                   '输入序列\n(Batch, 6, 20)', '20维特征 × 6个时间步',
                   fontsize=13)

    # ---- 时间嵌入分支 ----
    ax.text(4.2, 8.4, '时间嵌入分支', fontsize=12, fontweight='bold',
            color='#6A1B9A', ha='center')
    draw_layer_box(ax, (4.0, 7.5), 2.2, 0.7, '#8E24AA',
                   'Minute Embed\n(1440→16)', fontsize=12)
    draw_layer_box(ax, (6.25, 7.5), 2.2, 0.7, '#8E24AA',
                   'Hour Embed\n(24→8)', fontsize=12)

    # ---- LSTM 层 ----
    ax.text(4.2, 6.2, 'LSTM 分支', fontsize=12, fontweight='bold',
            color='#00695C', ha='center')
    draw_layer_box(ax, (3.8, 4.6), 2.0, 1.0, '#00897B',
                   'LSTM Layer 1\nHidden=128', fontsize=12)
    draw_layer_box(ax, (5.9, 4.6), 2.0, 1.0, '#00897B',
                   'LSTM Layer 2\nHidden=128', fontsize=12)
    draw_layer_box(ax, (8.1, 4.6), 3.0, 1.0, '#00897B',
                   'LSTM 输出序列\n(Batch, 6, 128)', fontsize=12)

    # ---- 拼接 ----
    draw_layer_box(ax, (7.0, 3.0), 3.5, 0.7, '#FF8F00',
                   'Concat: [LSTM_out, Time_emb]\n(Batch, 6, 152)',
                   fontsize=12)

    # ---- 注意力机制 ----
    ax.text(9.3, 3.35, 'Attention 机制', fontsize=12, fontweight='bold',
            color='#BF360C', ha='center')

    draw_layer_box(ax, (7.0, 1.8), 3.5, 0.6, '#E64A19',
                   'Linear(152→64) + Tanh', fontsize=12)
    draw_layer_box(ax, (7.0, 0.9), 3.5, 0.6, '#E64A19',
                   'Linear(64→1) + Softmax\n→ 注意力权重 α (6,)',
                   fontsize=12)

    # ---- 加权求和 ----
    draw_layer_box(ax, (4.0, 1.2), 2.5, 0.8, '#D84315',
                   'Σ αᵢ · hᵢ\n加权上下文向量\n(Batch, 128)',
                   fontsize=12)

    # ---- 全连接输出层 ----
    ax.text(2.2, 0.2, '输出层', fontsize=12, fontweight='bold',
            color='#283593', ha='center')
    draw_layer_box(ax, (0.5, 0.15), 2.5, 0.7, '#3949AB',
                   'Linear(128→64)\nBN + ReLU + Drop(0.2)', fontsize=12)
    draw_layer_box(ax, (0.5, -0.8), 2.5, 0.7, '#1A237E',
                   'Linear(64→3)\n输出: 未来3小时流量', fontsize=12)

    # ---- 箭头连线 ----
    draw_arrow(ax, (1.9, 7.4), (4.0, 7.85), '#6A1B9A', 1.3)
    draw_arrow(ax, (1.9, 7.4), (6.25, 7.85), '#6A1B9A', 1.3)
    draw_arrow(ax, (1.9, 6.8), (3.8, 5.1), '#00695C', 1.3)
    draw_arrow(ax, (4.8, 5.1), (5.9, 5.1), '#00695C', 1.3)
    draw_arrow(ax, (6.9, 5.1), (8.1, 5.1), '#00695C', 1.3)
    draw_arrow(ax, (7.35, 7.5), (8.75, 3.7), '#FF8F00', 1.3,
               connectionstyle='arc3,rad=-0.3')
    draw_arrow(ax, (9.6, 4.6), (8.75, 3.7), '#FF8F00', 1.3)
    draw_arrow(ax, (8.75, 3.0), (8.75, 2.4), '#BF360C', 1.3)
    draw_arrow(ax, (8.75, 1.8), (8.75, 1.5), '#BF360C', 1.3)
    draw_arrow(ax, (7.0, 1.2), (6.5, 1.6), '#D84315', 1.3)
    draw_arrow(ax, (9.0, 4.6), (5.5, 1.6), '#888888', 1.0,
               connectionstyle='arc3,rad=0.5')
    draw_arrow(ax, (5.25, 1.2), (1.75, 0.85), '#283593', 1.3)
    draw_arrow(ax, (1.75, 0.15), (1.75, -0.1), '#283593', 1.3)

    # 图例
    legend_elements = [
        mpatches.Patch(color='#1565C0', label='输入层 (20维特征 × 6步)'),
        mpatches.Patch(color='#00897B', label='LSTM层 (2层, Hidden=128)'),
        mpatches.Patch(color='#8E24AA', label='时间嵌入 (Minute+Hour)'),
        mpatches.Patch(color='#FF8F00', label='拼接层 (Concat)'),
        mpatches.Patch(color='#E64A19', label='注意力权重计算'),
        mpatches.Patch(color='#D84315', label='加权上下文向量'),
        mpatches.Patch(color='#3949AB', label='全连接输出层'),
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=12,
              ncol=1, framealpha=0.9, edgecolor='#cccccc')

    plt.tight_layout()
    plt.savefig('LSTM_Attention_Structure.png', dpi=200, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    plt.close()
    print('[OK] 图X: LSTM+Attention 结构图已保存')


# ============================================================
# 图Y: GRU + Attention 模型结构图
# ============================================================
def plot_gru_attention():
    fig, ax = plt.subplots(1, 1, figsize=(14, 10))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis('off')
    ax.set_title('GRU + Attention 模型结构图\n', fontsize=18, fontweight='bold',
                 color='#004D40')

    # ---- 输入层 ----
    draw_layer_box(ax, (0.5, 6.8), 2.8, 1.2, '#0277BD',
                   '输入序列\n(Batch, 6, 20)', '20维特征 × 6个时间步',
                   fontsize=13)

    # ---- 时间嵌入分支 ----
    ax.text(4.2, 8.4, '时间嵌入分支', fontsize=12, fontweight='bold',
            color='#6A1B9A', ha='center')
    draw_layer_box(ax, (4.0, 7.5), 2.2, 0.7, '#7B1FA2',
                   'Minute Embed\n(1440→16)', fontsize=12)
    draw_layer_box(ax, (6.25, 7.5), 2.2, 0.7, '#7B1FA2',
                   'Hour Embed\n(24→8)', fontsize=12)

    # ---- GRU 层 ----
    ax.text(4.2, 6.2, 'GRU 分支', fontsize=12, fontweight='bold',
            color='#00695C', ha='center')
    draw_layer_box(ax, (3.8, 4.6), 2.0, 1.0, '#00695C',
                   'GRU Layer 1\nHidden=128', fontsize=12)
    draw_layer_box(ax, (5.9, 4.6), 2.0, 1.0, '#00695C',
                   'GRU Layer 2\nHidden=128', fontsize=12)
    draw_layer_box(ax, (8.1, 4.6), 3.0, 1.0, '#00695C',
                   'GRU 输出序列\n(Batch, 6, 128)', fontsize=12)

    # ---- 拼接 ----
    draw_layer_box(ax, (7.0, 3.0), 3.5, 0.7, '#FF8F00',
                   'Concat: [GRU_out, Time_emb]\n(Batch, 6, 152)',
                   fontsize=12)

    # ---- 注意力机制 ----
    ax.text(9.3, 3.35, 'Attention 机制', fontsize=12, fontweight='bold',
            color='#BF360C', ha='center')

    draw_layer_box(ax, (7.0, 1.8), 3.5, 0.6, '#E64A19',
                   'Linear(152→64) + Tanh', fontsize=12)
    draw_layer_box(ax, (7.0, 0.9), 3.5, 0.6, '#E64A19',
                   'Linear(64→1) + Softmax\n→ 注意力权重 α (6,)',
                   fontsize=12)

    # ---- 加权求和 ----
    draw_layer_box(ax, (4.0, 1.2), 2.5, 0.8, '#D84315',
                   'Σ αᵢ · hᵢ\n加权上下文向量\n(Batch, 128)',
                   fontsize=12)

    # ---- 全连接输出层 ----
    ax.text(2.2, 0.2, '输出层', fontsize=12, fontweight='bold',
            color='#283593', ha='center')
    draw_layer_box(ax, (0.5, 0.15), 2.5, 0.7, '#3949AB',
                   'Linear(128→64)\nBN + ReLU + Drop(0.2)', fontsize=12)
    draw_layer_box(ax, (0.5, -0.8), 2.5, 0.7, '#1A237E',
                   'Linear(64→3)\n输出: 未来3小时流量', fontsize=12)

    # ---- 箭头连线 ----
    draw_arrow(ax, (1.9, 7.4), (4.0, 7.85), '#6A1B9A', 1.3)
    draw_arrow(ax, (1.9, 7.4), (6.25, 7.85), '#6A1B9A', 1.3)
    draw_arrow(ax, (1.9, 6.8), (3.8, 5.1), '#00695C', 1.3)
    draw_arrow(ax, (4.8, 5.1), (5.9, 5.1), '#00695C', 1.3)
    draw_arrow(ax, (6.9, 5.1), (8.1, 5.1), '#00695C', 1.3)
    draw_arrow(ax, (7.35, 7.5), (8.75, 3.7), '#FF8F00', 1.3,
               connectionstyle='arc3,rad=-0.3')
    draw_arrow(ax, (9.6, 4.6), (8.75, 3.7), '#FF8F00', 1.3)
    draw_arrow(ax, (8.75, 3.0), (8.75, 2.4), '#BF360C', 1.3)
    draw_arrow(ax, (8.75, 1.8), (8.75, 1.5), '#BF360C', 1.3)
    draw_arrow(ax, (7.0, 1.2), (6.5, 1.6), '#D84315', 1.3)
    draw_arrow(ax, (9.0, 4.6), (5.5, 1.6), '#888888', 1.0,
               connectionstyle='arc3,rad=0.5')
    draw_arrow(ax, (5.25, 1.2), (1.75, 0.85), '#283593', 1.3)
    draw_arrow(ax, (1.75, 0.15), (1.75, -0.1), '#283593', 1.3)

    # GRU内部结构标注
    ax.annotate('更新门 z\n重置门 r', xy=(4.8, 5.6),
                xytext=(5.3, 6.6),
                fontsize=11, color='#00695C',
                ha='center',
                bbox=dict(boxstyle='round,pad=0.2', facecolor='#E0F2F1',
                          edgecolor='#00695C', linewidth=0.8),
                arrowprops=dict(arrowstyle='->', color='#00695C', lw=1.0))

    # 图例
    legend_elements = [
        mpatches.Patch(color='#0277BD', label='输入层 (20维特征 × 6步)'),
        mpatches.Patch(color='#00695C', label='GRU层 (2层, Hidden=128)'),
        mpatches.Patch(color='#7B1FA2', label='时间嵌入 (Minute+Hour)'),
        mpatches.Patch(color='#FF8F00', label='拼接层 (Concat)'),
        mpatches.Patch(color='#E64A19', label='注意力权重计算'),
        mpatches.Patch(color='#D84315', label='加权上下文向量'),
        mpatches.Patch(color='#3949AB', label='全连接输出层'),
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=12,
              ncol=1, framealpha=0.9, edgecolor='#cccccc')

    plt.tight_layout()
    plt.savefig('GRU_Attention_Structure.png', dpi=200, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    plt.close()
    print('[OK] 图Y: GRU+Attention 结构图已保存')


# ============================================================
# 图Z: Ensemble 融合模型结构图
# ============================================================
def plot_ensemble():
    fig, ax = plt.subplots(1, 1, figsize=(16, 9))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.axis('off')
    ax.set_title('Ensemble 融合模型结构图\n', fontsize=18, fontweight='bold',
                 color='#311B92')

    # ============ 输入层 ============
    draw_layer_box(ax, (5.5, 7.2), 4.5, 1.0, '#37474F',
                   '输入序列 (Batch, 6, 20)\n20维特征: flow, speed, occupancy + time + lag + rolling',
                   fontsize=11)

    # ============ 左分支: LSTM+Attention ============
    ax.text(2.5, 6.5, 'LSTM 分支', fontsize=13, fontweight='bold',
            color='#0D47A1', ha='center')

    draw_layer_box(ax, (0.5, 5.3), 3.5, 0.7, '#1565C0',
                   '2×LSTM Layer (Hidden=128)', fontsize=12)
    draw_layer_box(ax, (0.5, 4.2), 3.5, 0.7, '#FF8F00',
                   'Concat: [LSTM_out, Time_emb]', fontsize=11)
    draw_layer_box(ax, (0.5, 3.1), 3.5, 0.7, '#E64A19',
                   'Attention (152→64→1)\n+ Softmax + Weighted Sum', fontsize=11)

    lstm_rect = mpatches.FancyBboxPatch((0.2, 2.7), 4.1, 3.6,
                                         boxstyle='round,pad=0.1',
                                         facecolor='none', edgecolor='#1565C0',
                                         linewidth=1.5, linestyle='--', alpha=0.6)
    ax.add_patch(lstm_rect)
    ax.text(2.25, 6.5, 'LSTM + Attention\n可训练参数: 251,076', ha='center',
            va='bottom', fontsize=10, color='#1565C0', fontweight='bold')

    draw_layer_box(ax, (0.8, 1.8), 2.8, 0.6, '#3949AB',
                   'FC: 128→64→3', fontsize=12)
    draw_layer_box(ax, (0.8, 0.9), 2.8, 0.6, '#0D47A1',
                   '预测值 ŷ_LSTM\n(Batch, 3)', fontsize=12)

    # ============ 右分支: GRU+Attention ============
    ax.text(13.5, 6.5, 'GRU 分支', fontsize=13, fontweight='bold',
            color='#1B5E20', ha='center')

    draw_layer_box(ax, (12.0, 5.3), 3.5, 0.7, '#00695C',
                   '2×GRU Layer (Hidden=128)', fontsize=12)
    draw_layer_box(ax, (12.0, 4.2), 3.5, 0.7, '#FF8F00',
                   'Concat: [GRU_out, Time_emb]', fontsize=11)
    draw_layer_box(ax, (12.0, 3.1), 3.5, 0.7, '#E64A19',
                   'Attention (152→64→1)\n+ Softmax + Weighted Sum', fontsize=11)

    gru_rect = mpatches.FancyBboxPatch((11.7, 2.7), 4.1, 3.6,
                                        boxstyle='round,pad=0.1',
                                        facecolor='none', edgecolor='#00695C',
                                        linewidth=1.5, linestyle='--', alpha=0.6)
    ax.add_patch(gru_rect)
    ax.text(13.75, 6.5, 'GRU + Attention\n可训练参数: 198,724', ha='center',
            va='bottom', fontsize=10, color='#00695C', fontweight='bold')

    draw_layer_box(ax, (12.4, 1.8), 2.8, 0.6, '#3949AB',
                   'FC: 128→64→3', fontsize=12)
    draw_layer_box(ax, (12.4, 0.9), 2.8, 0.6, '#1B5E20',
                   '预测值 ŷ_GRU\n(Batch, 3)', fontsize=12)

    # ============ 融合层 ============
    ax.text(8.0, 0.9, '加权融合', fontsize=13, fontweight='bold',
            color='#B71C1C', ha='center')

    ens_rect = mpatches.FancyBboxPatch((5.0, -0.2), 6.0, 1.6,
                                        boxstyle='round,pad=0.15',
                                        facecolor='#FFF3E0', edgecolor='#E65100',
                                        linewidth=2, alpha=0.9)
    ax.add_patch(ens_rect)

    ax.text(8.0, 1.1, '加权平均融合',
            ha='center', va='center', fontsize=14, fontweight='bold',
            color='#BF360C')
    ax.text(8.0, 0.65, 'Final = 0.3 × ŷ_LSTM + 0.7 × ŷ_GRU',
            ha='center', va='center', fontsize=12, color='#E65100',
            fontweight='bold')
    ax.text(8.0, 0.2, '最终预测: 未来3小时交通流量',
            ha='center', va='center', fontsize=11, color='#333333')

    # ============ 箭头连线 ============
    draw_arrow(ax, (6.5, 7.2), (2.25, 6.0), '#1565C0', 1.5,
               connectionstyle='arc3,rad=0.3')
    draw_arrow(ax, (9.0, 7.2), (13.75, 6.0), '#00695C', 1.5,
               connectionstyle='arc3,rad=-0.3')
    draw_arrow(ax, (2.25, 5.3), (2.25, 4.9), '#1565C0', 1.2)
    draw_arrow(ax, (2.25, 4.2), (2.25, 3.8), '#1565C0', 1.2)
    draw_arrow(ax, (2.25, 3.1), (2.2, 2.4), '#1565C0', 1.2)
    draw_arrow(ax, (13.75, 5.3), (13.75, 4.9), '#00695C', 1.2)
    draw_arrow(ax, (13.75, 4.2), (13.75, 3.8), '#00695C', 1.2)
    draw_arrow(ax, (13.75, 3.1), (13.8, 2.4), '#00695C', 1.2)
    draw_arrow(ax, (2.2, 0.9), (5.0, 0.8), '#0D47A1', 1.5,
               connectionstyle='arc3,rad=0.2')
    draw_arrow(ax, (13.8, 0.9), (11.0, 0.8), '#1B5E20', 1.5,
               connectionstyle='arc3,rad=-0.2')

    # 性能标注
    ax.text(8.0, -0.55, 'Ensemble 性能: RMSE=78.15 | MAE=57.82 | MAPE=19.52% | R²=0.9727',
            ha='center', fontsize=11, fontweight='bold', color='#B71C1C')

    # 图例
    legend_elements = [
        mpatches.Patch(color='#37474F', label='共享输入层'),
        mpatches.Patch(color='#1565C0', label='LSTM+Attention (权重 0.3)'),
        mpatches.Patch(color='#00695C', label='GRU+Attention (权重 0.7)'),
        mpatches.Patch(color='#E65100', label='加权平均融合层'),
    ]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=12,
              ncol=1, framealpha=0.9, edgecolor='#cccccc')

    plt.tight_layout()
    plt.savefig('Ensemble_Structure.png', dpi=200, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    plt.close()
    print('[OK] 图Z: Ensemble 融合结构图已保存')


if __name__ == '__main__':
    print('=' * 60)
    print('开始绘制模型结构图...')
    print('=' * 60)

    plot_lstm_attention()
    plot_gru_attention()
    plot_ensemble()

    print('\n' + '=' * 60)
    print('三张模型结构图全部绘制完成!')
    print('=' * 60)
