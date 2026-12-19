# -*- coding: utf-8 -*-
"""精准修复剩余问题 - TABLE[23]和TABLE[24]"""
import docx

doc = docx.Document('田黎明_2022002831_修正版.docx')

# TABLE[23]: ['预测步', '对应时间跨度', 'MAE', 'RMSE', 'MAPE（%）']
# cell indices:  0=predict_step, 1=timespan, 2=MAE, 3=RMSE, 4=MAPE
t23 = doc.tables[23]
print("TABLE[23] (逐步分层):")

# R1: t+1 - MAPE col[4] = 18.95 -> 9.00
cell = t23.rows[1].cells[4]
full = cell.text.strip()
for p in cell.paragraphs:
    for r in p.runs:
        if '18.95' in r.text:
            r.text = r.text.replace('18.95', '9.00')
            print(f"  R1C4(t+1 MAPE): 18.95 -> 9.00 ✓")

# R2: t+2 - RMSE col[3] = 82.35 -> 123.30, MAPE col[4] = 21.08 -> 9.89
for ci, old_v, new_v, desc in [
    (3, '82.35', '123.30', 't+2 RMSE'),
    (4, '21.08', '9.89', 't+2 MAPE'),
]:
    cell = t23.rows[2].cells[ci]
    for p in cell.paragraphs:
        for r in p.runs:
            if old_v in r.text:
                r.text = r.text.replace(old_v, new_v)
                print(f"  R2C{ci}({desc}): {old_v} -> {new_v} ✓")

# R3: t+3 - RMSE col[3] = 88.49 -> 128.31, MAPE col[4] = 22.53 -> 10.82
for ci, old_v, new_v, desc in [
    (3, '88.49', '128.31', 't+3 RMSE'),
    (4, '22.53', '10.82', 't+3 MAPE'),
]:
    cell = t23.rows[3].cells[ci]
    for p in cell.paragraphs:
        for r in p.runs:
            if old_v in r.text:
                r.text = r.text.replace(old_v, new_v)
                print(f"  R3C{ci}({desc}): {old_v} -> {new_v} ✓")


# TABLE[24]: ['绝对百分比误差区间', '样本数量', '占比（%）']
t24 = doc.tables[24]
print("\nTABLE[24] (误差区间):")

# Columns: [0]=区间名, [1]=样本数量, [2]=占比
err_dist = [
    ('< 10%',     '4807', '64.64%'),
    ('10% - 20%', '1737', '23.36%'),
    ('20% - 30%', '540',  '7.26%'),
    ('30% - 50%', '293',  '3.94%'),
    ('50% - 100%','54',   '0.73%'),
    ('> 100%',    '6',    '0.08%'),
]

for ri in range(1, 7):
    exp_range, exp_count, exp_pct = err_dist[ri-1]
    # 修正 count
    cell_count = t24.rows[ri].cells[1]
    count_text = cell_count.text.strip()
    # 只在不是期望值时修正
    if count_text != exp_count:
        for p in cell_count.paragraphs:
            for r in p.runs:
                if r.text.strip() == count_text:
                    r.text = exp_count
                    print(f"  R{ri}C1 count: {count_text} -> {exp_count} ✓")
                    break
    # 修正 pct
    cell_pct = t24.rows[ri].cells[2]
    pct_text = cell_pct.text.strip()
    if pct_text != exp_pct:
        for p in cell_pct.paragraphs:
            for r in p.runs:
                if r.text.strip() == pct_text:
                    r.text = exp_pct
                    print(f"  R{ri}C2 pct: {pct_text} -> {exp_pct} ✓")
                    break

# 最终验证
doc.save('田黎明_2022002831_修正版.docx')
print("\n✅ TABLE[23]和TABLE[24]修复完成!")

# 验证所有关键表
print("\n=== 最终验证 ===")
doc2 = docx.Document('田黎明_2022002831_修正版.docx')

all_ok = True
for ti in [1, 17, 18, 19, 22, 23, 24, 25]:
    t = doc2.tables[ti]
    hdr = [c.text.strip()[:20] for c in t.rows[0].cells]
    print(f"\nTABLE[{ti}]: {hdr}")
    for ri in range(1, min(5, len(t.rows))):
        cells = [c.text.strip() for c in t.rows[ri].cells]
        print(f"  R{ri}: {cells}")

# 全局扫描旧残值
all_text = ''
for p in doc2.paragraphs:
    all_text += p.text + '\n'
for t in doc2.tables:
    for r in t.rows:
        for c in r.cells:
            all_text += c.text + '\n'

bad = []
for v in ['20.13%','10.03%','19.52%','18.95%','21.08%','22.53%','6.44%','9.15%',
           '82.35','88.49','0.9840','145.92','133.10',
           '9.73%','8.07%','5.07%','4.78%','1.77%']:
    if v in all_text:
        bad.append(v)

if bad:
    print(f"\n❌ 残留旧值: {bad}")
else:
    print(f"\n✅ 所有旧值已清除!")
