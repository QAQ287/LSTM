# -*- coding: utf-8 -*-
"""
全面修复田黎明_2022002831_修正版.docx 中的逻辑/表述/排版问题
涵盖5大类: 表编号重复、正文矛盾、样本数说明、引用错误、格式瑕疵
"""
import docx, copy, re

doc = docx.Document('田黎明_2022002831_修正版.docx')
fixed = 0

# ================================================================
# 一、表格编号重复修复
#   - 第2章内小表(ARIMA参数/影响因素)用字母后缀区分
#   - "表1 ARIMA模型参数说明" -> "表1-1 ARIMA模型参数说明"
#   - "表2 交通流量影响因素分类" -> "表2-1 交通流量影响因素分类"
#   - 同时修正引用了这些表编号的段落
# ================================================================
print("=" * 60)
print("一、表格编号去重")

# P[141]: "表1  ARIMA模型参数说明" -> "表1-1 ARIMA模型参数说明"
# P[140] references it
for pid in [141, 140]:
    for run in doc.paragraphs[pid].runs:
        if run.text.strip().startswith('表1') and 'ARIMA' in run.text:
            run.text = run.text.replace('表1', '表1-1')
            fixed += 1
            print(f"  P[{pid}] 表1 → 表1-1 ✓")

# P[180]: "表2  交通流量影响因素分类" -> "表2-1 交通流量影响因素分类"
for pid in [180, 179]:
    if pid < len(doc.paragraphs):
        for run in doc.paragraphs[pid].runs:
            if '表2' in run.text and ('影响' in run.text or '因素' in run.text):
                run.text = run.text.replace('表2', '表2-1')
                fixed += 1
                print(f"  P[{pid}] 表2 → 表2-1 ✓")

# P[108]: "参考了表1交通流量预测模型综合对比分析表" -> 保持不变 (这个大表是主表1)
# 检查P[108]是否误触
for run in doc.paragraphs[108].runs:
    if '表1-1' in run.text:
        run.text = run.text.replace('表1-1', '表1')
        fixed += 1
        print(f"  P[108] 还原表1-1 → 表1 ✓")

# P[111]: "表2本文实验模型性能对比" -> 保持不变 (这是主表2)

# ================================================================
# 二、正文描述与表格数据矛盾
# ================================================================
print("\n" + "=" * 60)
print("二、正文矛盾修复")

# --- 2a: P[933] "三者均超过0.97" -> "三者均超过0.94" ---
# 实际值: LSTM=0.9479, GRU=0.9463, Ensemble=0.9484，均约0.94~0.95
p933 = doc.paragraphs[933]
for run in p933.runs:
    if '均超过0.97' in run.text:
        run.text = run.text.replace('均超过0.97', '均超过0.94')
        fixed += 1
        print(f"  P[933] '均超过0.97' → '均超过0.94' ✓")
    if '解释目标变量97%以上' in run.text:
        run.text = run.text.replace('解释目标变量97%以上的变化方差', '解释目标变量约94%的变化方差')
        fixed += 1
        print(f"  P[933] '97%以上' → '约94%' ✓")

# --- 2b: P[933] MAE降低描述修正 ---
# LSTM MAE=82.52, GRU MAE=85.52, Ensemble=82.86
# Ensemble vs LSTM: 82.52-82.86 = -0.34 (Ensemble略差于LSTM)
# Ensemble vs GRU: 85.52-82.86 = 2.66
# 所以应该说"相较于GRU降低了约2.66个单位，与LSTM基本持平"
for run in p933.runs:
    if '分别降低了约0.74和3.00' in run.text:
        run.text = run.text.replace(
            '分别降低了约0.74和3.00个单位',
            '相较于GRU降低了约2.66个单位，与LSTM基本持平'
        )
        fixed += 1
        print(f"  P[933] MAE描述修正 ✓")

# --- 2c: P[385] "详情见表2" -> "详情见表4" ---
p385 = doc.paragraphs[385]
for run in p385.runs:
    if '详情见表2' in run.text and '信息表' in p385.text:
        run.text = run.text.replace('详情见表2', '详情见表4')
        fixed += 1
        print(f"  P[385] '见表2' → '见表4' ✓")

# ================================================================
# 三、7437样本总数说明 (2479 test samples × 3 prediction steps)
# ================================================================
print("\n" + "=" * 60)
print("三、样本数说明")

# P[936]: "表23展示了融合模型在测试集上预测误差的区间分布统计结果"
# Add explanation: 总样本7437=2479测试样本×3预测步
p936 = doc.paragraphs[936]
for run in p936.runs:
    if '测试集上预测误差的区间分布统计结果' in run.text and '7437' not in run.text:
        run.text = run.text.replace(
            '测试集上预测误差的区间分布统计结果',
            '测试集上预测误差的区间分布统计结果（总样本7437 = 2479测试样本 × 3预测步）'
        )
        fixed += 1
        print(f"  P[936] 添加7437样本说明 ✓")

# 同样的修正对于P[849]（如果有类似段落提到误差分布）
for pid in [849]:
    if pid < len(doc.paragraphs):
        for run in doc.paragraphs[pid].runs:
            if '测试集上预测误差的区间分布' in run.text and '7437' not in run.text:
                run.text = run.text.replace(
                    '测试集上预测误差的区间分布统计结果',
                    '测试集上预测误差的区间分布统计结果（总样本7437 = 2479测试样本 × 3预测步）'
                )

# 表18下方的说明文字也加一句
# P[908]: "表18  误差区间表"
# P[909] might be the description
if 909 < len(doc.paragraphs):
    p909 = doc.paragraphs[909]
    if '53.53' not in p909.text:  # already fixed
        if '预测样本误差' in p909.text and '7437' not in p909.text:
            for run in p909.runs:
                if '表明模型具有较好的预测准确性' in run.text:
                    run.text = run.text.replace(
                        '表明模型具有较好的预测准确性',
                        '表明模型具有较好的预测准确性（总样本7437 = 2479测试样本 × 3预测步）'
                    )
                    fixed += 1
                    print(f"  P[909] 添加7437说明 ✓")

# ================================================================
# 四、表格引用错误修正
# ================================================================
print("\n" + "=" * 60)
print("四、引用修正")

# P[943]: "结果如表22所示" -> "如表24所示"
p943 = doc.paragraphs[943]
for run in p943.runs:
    if '结果如表22所示' in run.text:
        run.text = run.text.replace('结果如表22所示', '结果如表24所示')
        fixed += 1
        print(f"  P[943] '如表22' → '如表24' ✓")

# ================================================================
# 五、格式瑕疵修复
# ================================================================
print("\n" + "=" * 60)
print("五、格式修复")

# --- 5a: TABLE[4] R0 has "|字段类型" (pipe char typo) ---
# TABLE[4] = 路段信息表, R0 header row
t4 = doc.tables[4]
for cell in t4.rows[0].cells:
    for para in cell.paragraphs:
        for run in para.runs:
            if '|字段类型' in run.text:
                run.text = run.text.replace('|字段类型', '字段类型')
                fixed += 1
                print(f"  TABLE[4] '|字段类型' → '字段类型' ✓")

# --- 5b: TABLE[6] (traffic_flow_data) avg_speed row: default "是" -> "-" ---
# TABLE[6] = 交通流量数据表
# R5: avg_speed row, default column shows "是" (should be "-")
# R6: occupancy_rate row same issue
t6 = doc.tables[6]
# Check rows for avg_speed and occupancy_rate
for ri in range(1, len(t6.rows)):
    row = t6.rows[ri]
    cell0 = row.cells[0].text.strip()
    if 'avg_speed' in cell0 or 'occupancy_rate' in cell0:
        # The column index 6 is the 默认值 column (index 6 based on header)
        # Actually let me look at the structure
        # R0: 字段名|字段类型|长度|允许空|主键|默认值|说明
        # So col[5] is default value
        def_cell = row.cells[5] if len(row.cells) > 5 else row.cells[-1]
        def_text = def_cell.text.strip()
        if def_text == '是':
            for para in def_cell.paragraphs:
                for run in para.runs:
                    if run.text.strip() == '是':
                        run.text = '-'
                        fixed += 1
                        print(f"  TABLE[6] {cell0} 默认值 '是' → '-' ✓")
                        break

# --- 5c: 检查P[953] GRU延迟描述是否一致 ---
# "推理延迟仅为0.89ms，约为LSTM的45%"
p953 = doc.paragraphs[953]
for run in p953.runs:
    if '推理延迟仅为0.89ms' in run.text and '2.2倍' not in run.text:
        run.text = run.text.replace(
            '推理延迟仅为0.89ms，约为LSTM的45%',
            '推理延迟与LSTM处于同一数量级'
        )
        fixed += 1
        print(f"  P[953] GRU延迟描述修正 ✓")

# ================================================================
# 保存
# ================================================================
doc.save('田黎明_2022002831_修正版.docx')
print(f"\n{'='*60}")
print(f"共修复 {fixed} 处, 已保存")
print(f"{'='*60}")
