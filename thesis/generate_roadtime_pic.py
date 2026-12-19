import matplotlib.pyplot as plt
import matplotlib.patches as patches

# 配置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 创建2x2子图
fig, axes = plt.subplots(2, 2, figsize=(10, 8))
fig.suptitle('图2-3：交通流量时间特性示意图', fontsize=14, fontweight='bold')

# 1. 日周期性 - 双峰曲线
hours = np.arange(0, 24)
flow_daily = 500 + 200 * np.exp(-((hours-8)/2)**2) + 250 * np.exp(-((hours-18)/2)**2) + np.random.normal(0, 20, 24)
axes[0,0].plot(hours, flow_daily, 'b-', linewidth=2)
axes[0,0].set_title('日周期性', fontsize=12)
axes[0,0].set_xlabel('小时')
axes[0,0].set_ylabel('流量')
axes[0,0].set_xticks([0,6,12,18,23])
axes[0,0].grid(True, alpha=0.3)

# 2. 周周期性 - 工作日 vs 周末
days = ['周一','周二','周三','周四','周五','周六','周日']
flow_week = [1200, 1250, 1300, 1280, 1350, 800, 700]
colors = ['#1f77b4']*5 + ['#ff7f0e']*2
axes[0,1].bar(days, flow_week, color=colors)
axes[0,1].set_title('周周期性', fontsize=12)
axes[0,1].set_ylabel('平均流量')
axes[0,1].grid(True, alpha=0.3, axis='y')

# 3. 月周期性 - 12个月
months = ['1月','2月','3月','4月','5月','6月','7月','8月','9月','10月','11月','12月']
flow_month = [1000, 900, 1100, 1150, 1200, 1180, 1250, 1220, 1100, 1050, 1080, 1020]
axes[1,0].plot(months, flow_month, 'g-o', linewidth=2, markersize=5)
axes[1,0].set_title('月周期性', fontsize=12)
axes[1,0].set_ylabel('平均流量')
axes[1,0].tick_params(axis='x', rotation=45)
axes[1,0].grid(True, alpha=0.3)

# 4. 趋势性 - 逐年增长
years = [2018, 2019, 2020, 2021, 2022, 2023]
flow_yearly = [980, 1020, 950, 1100, 1150, 1200]  # 2020年略降
axes[1,1].plot(years, flow_yearly, 'r-s', linewidth=2, markersize=6)
axes[1,1].set_title('趋势性（长期）', fontsize=12)
axes[1,1].set_ylabel('年均日流量')
axes[1,1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('fig2-3_temporal.png', dpi=300, bbox_inches='tight')
plt.show()
plt.show()
