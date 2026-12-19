# -*- coding: utf-8 -*-
"""
修复表5（交通流量数据表）与接口描述的矛盾
问题：
  1. avg_speed 和 occupancy_rate 字段"说明"列标注"（当前数据缺失）"——与5.1.3节响应示例矛盾
  2. "允许空"列为"是"——与5.3.1节必填参数要求矛盾
  3. "主键"列错误地标记为"是"——数据字段不应为主键
  4. P[387] 引用"详情见表3"应为"详情见表5"
"""
import docx

doc = docx.Document('田黎明_2022002831_修正版.docx')
fixed = 0

# ================================================================
# 一、修复 TABLE[6]（表5 交通流量数据表）
# ================================================================
print("=" * 60)
print("一、修复表5 avg_speed / occupancy_rate 字段")

t6 = doc.tables[6]
header = [c.text.strip() for c in t6.rows[0].cells]
print(f"  表头: {header}")

for ri in range(1, len(t6.rows)):
    row = t6.rows[ri]
    cell0_text = row.cells[0].text.strip()

    if cell0_text == 'avg_speed':
        cells_text = [c.text.strip() for c in row.cells]
        print(f"\n  修复前 R{ri}: {cells_text}")

        # col[3] = 允许空: 是 → 否
        for para in row.cells[3].paragraphs:
            for run in para.runs:
                if run.text.strip() == '是':
                    run.text = run.text.replace('是', '否')
                    fixed += 1
                    print(f"    avg_speed 允许空: 是 → 否 ✓")

        # col[4] = 主键: 是 → 否
        for para in row.cells[4].paragraphs:
            for run in para.runs:
                if run.text.strip() == '是':
                    run.text = run.text.replace('是', '否')
                    fixed += 1
                    print(f"    avg_speed 主键: 是 → 否 ✓")

        # col[6] = 说明: 去掉"（当前数据缺失）"
        for para in row.cells[6].paragraphs:
            for run in para.runs:
                if '（当前数据缺失）' in run.text:
                    run.text = run.text.replace('（当前数据缺失）', '')
                    fixed += 1
                    print(f"    avg_speed 说明: 去掉'（当前数据缺失）' ✓")

    if cell0_text == 'occupancy_rate':
        cells_text = [c.text.strip() for c in row.cells]
        print(f"\n  修复前 R{ri}: {cells_text}")

        # col[3] = 允许空: 是 → 否
        for para in row.cells[3].paragraphs:
            for run in para.runs:
                if run.text.strip() == '是':
                    run.text = run.text.replace('是', '否')
                    fixed += 1
                    print(f"    occupancy_rate 允许空: 是 → 否 ✓")

        # col[4] = 主键: 是 → 否
        for para in row.cells[4].paragraphs:
            for run in para.runs:
                if run.text.strip() == '是':
                    run.text = run.text.replace('是', '否')
                    fixed += 1
                    print(f"    occupancy_rate 主键: 是 → 否 ✓")

        # col[6] = 说明: 去掉"（当前数据缺失）"
        for para in row.cells[6].paragraphs:
            for run in para.runs:
                if '（当前数据缺失）' in run.text:
                    run.text = run.text.replace('（当前数据缺失）', '')
                    fixed += 1
                    print(f"    occupancy_rate 说明: 去掉'（当前数据缺失）' ✓")

# ================================================================
# 二、修复 P[387] 引用错误："详情见表3" → "详情见表5"
# ================================================================
print("\n" + "=" * 60)
print("二、修复段落引用错误")

p387 = doc.paragraphs[387]
print(f"  P[387] 原文: {p387.text[:150]}...")
for run in p387.runs:
    if '详情见表3' in run.text:
        run.text = run.text.replace('详情见表3', '详情见表5')
        fixed += 1
        print(f"  P[387] '详情见表3' → '详情见表5' ✓")

# 同时检查 P[391]："详情见表4" → "详情见表6"
p391 = doc.paragraphs[391]
print(f"  P[391] 原文: {p391.text[:150]}...")
for run in p391.runs:
    if '详情见表4' in run.text:
        run.text = run.text.replace('详情见表4', '详情见表6')
        fixed += 1
        print(f"  P[391] '详情见表4' → '详情见表6' ✓")

# 同时检查 P[393]："详情见表5" → "详情见表7"
p393 = doc.paragraphs[393]
print(f"  P[393] 原文: {p393.text[:150]}...")
for run in p393.runs:
    if '详情见表5' in run.text:
        run.text = run.text.replace('详情见表5', '详情见表7')
        fixed += 1
        print(f"  P[393] '详情见表5' → '详情见表7' ✓")

# ================================================================
# 保存
# ================================================================
doc.save('田黎明_2022002831_修正版.docx')
print(f"\n{'='*60}")
print(f"共修复 {fixed} 处")
print(f"已保存 → 田黎明_2022002831_修正版.docx")
print(f"{'='*60}")