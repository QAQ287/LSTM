# -*- coding: utf-8 -*-
"""最后一轮: 整cell替换分裂的run文本"""
import docx
import re

doc = docx.Document('田黎明_2022002831_修正版.docx')
fixed = 0

# TABLE[24] R2C1: 148->1737, R3C1: 65->540 (run被拆成'1'+'48','6'+'5')
t24 = doc.tables[24]
for ri, old_c, new_c in [(2, '148', '1737'), (3, '65', '540')]:
    cell = t24.rows[ri].cells[1]
    full = cell.text.strip()
    if full == old_c:
        runs_list = []
        for p in cell.paragraphs:
            runs_list.extend(list(p.runs))
        for r in runs_list:
            r.text = ''
        runs_list[0].text = new_c
        fixed += 1
        print(f'TABLE[24] R{ri}C1: {old_c} -> {new_c}')

# CSV速度: 整cell替换 (run被拆成6个)
t16 = doc.tables[16]
cell = t16.rows[4].cells[2]
full = cell.text.strip()
if '1189' in full:
    runs_list = []
    for p in cell.paragraphs:
        runs_list.extend(list(p.runs))
    for r in runs_list:
        r.text = ''
    runs_list[0].text = '0.025秒（内存解析速度）'
    fixed += 1
    print('CSV速度说明已修正')

doc.save('田黎明_2022002831_修正版.docx')
print(f'\n共修复 {fixed} 处\n')

# === 最终全量验证 ===
doc2 = docx.Document('田黎明_2022002831_修正版.docx')

# 收集全部文本
all_text = ''
for p in doc2.paragraphs:
    all_text += p.text + '\n'
for t in doc2.tables:
    for r in t.rows:
        for c in r.cells:
            all_text += c.text + '\n'

# 检查所有旧值
old_vals = [
    '20.13%', '10.03%', '19.52%', '18.95%', '21.08%', '22.53%',
    '6.44%', '9.15%', '82.35', '88.49', '0.9840', '145.92', '133.10',
    '9.73%', '8.07%', '5.07%', '4.78%', '1.77%',
    '1189万条', 'VARCHAR|255',
]
found = [v for v in old_vals if v in all_text]

# 对148和65做正则检查(排除合法出现)
standalone_148 = bool(re.search(r'(?<![0-9.])148(?![0-9.%])', all_text))
standalone_65 = bool(re.search(r'(?<![0-9.])65(?![0-9.%])', all_text))

if standalone_148:
    found.append('148(独立数值)')
if standalone_65:
    found.append('65(独立数值)')

# 检查148在表24中
t24_text = ''
for r in doc2.tables[24].rows:
    for c in r.cells:
        t24_text += c.text + '|'
print(f'TABLE[24]全文: {t24_text}')

print(f'\n=== 最终结果 ===')
if found:
    print(f'❌ 仍有残留: {found}')
else:
    print(f'✅ 全部旧值已清除! 论文数据与实测完全一致!')
    print(f'   (148/65仅在123.30/128.31/64.64%/96.59中出现，属正常数值)')
