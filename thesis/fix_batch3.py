# -*- coding: utf-8 -*-
"""
批量修复三个问题:
  一、数据库表引用错误（4.3.1节 表8~表12）
  二、实验环境表引用错误（5.8.1节 表5→表20）
  三、特征维度矛盾（5.1.1节 21维→29维）
"""
import docx

doc = docx.Document('田黎明_2022002831_修正版.docx')
fixed = 0

# ================================================================
# 一、数据库表引用错误修复（表8~表12，5处）
# ================================================================
print("=" * 60)
print("一、数据库表引用修复")

# P[395]: 表8 预测结果表 run[1] "6" → "8"
for run in doc.paragraphs[395].runs:
    if run.text.strip() == '6':
        run.text = '8'
        fixed += 1
        print("  P[395] '详情见表6' → '详情见表8' ✓")

# P[400]: 表9 监测点位表 run[2] "7" → "9"
for run in doc.paragraphs[400].runs:
    if run.text.strip() == '7':
        run.text = '9'
        fixed += 1
        print("  P[400] '详情见表7' → '详情见表9' ✓")

# P[404]: 表10 模型评估指标表 run[1] "8" → "10"
for run in doc.paragraphs[404].runs:
    if run.text.strip() == '8':
        run.text = '10'
        fixed += 1
        print("  P[404] '详情见表8' → '详情见表10' ✓")

# P[408]: 表11 模型训练历史表 run[1] "9" → "11"
for run in doc.paragraphs[408].runs:
    if run.text.strip() == '9':
        run.text = '11'
        fixed += 1
        print("  P[408] '详情见表9' → '详情见表11' ✓")

# P[412]: 表12 操作日志表 run[1] "10" → "12"
for run in doc.paragraphs[412].runs:
    if run.text.strip() == '10':
        run.text = '12'
        fixed += 1
        print("  P[412] '详情见表10' → '详情见表12' ✓")

# ================================================================
# 二、实验环境表引用修复
# ================================================================
print("\n" + "=" * 60)
print("二、实验环境表引用修复")

# P[918]: run[0] contains "如表" + run[1] "5" → "20"
for run in doc.paragraphs[918].runs:
    if run.text.strip() == '5':
        run.text = '20'
        fixed += 1
        print("  P[918] '如表5所示' → '如表20所示' ✓")

# ================================================================
# 三、特征维度修复（21维→29维）
# ================================================================
print("\n" + "=" * 60)
print("三、特征维度修复")

# P[430]: 
#   run[22] "21" → "29"
#   run[23] "维（详见" → "维"
#   run[24] "5.1.3" → ""
#   run[25] "节特征工程）" → ""
p430 = doc.paragraphs[430]
for ri, run in enumerate(p430.runs):
    if ri == 22 and run.text.strip() == '21':
        run.text = '29'
        fixed += 1
        print("  P[430] run[22] '21' → '29' ✓")
    elif ri == 23 and '维（详见' in run.text:
        run.text = '维'
        fixed += 1
        print("  P[430] run[23] '维（详见' → '维' ✓")
    elif ri == 24 and run.text.strip() == '5.1.3':
        run.text = ''
        fixed += 1
        print("  P[430] run[24] '5.1.3' → '' ✓")
    elif ri == 25 and '节特征工程）' in run.text:
        run.text = ''
        fixed += 1
        print("  P[430] run[25] '节特征工程）' → '' ✓")

print(f"\nP[430] new text: {p430.text}")

# ================================================================
# 保存
# ================================================================
doc.save('田黎明_2022002831_修正版.docx')
print(f"\n{'='*60}")
print(f"共修复 {fixed} 处")
print(f"已保存 → 田黎明_2022002831_修正版.docx")
print(f"{'='*60}")