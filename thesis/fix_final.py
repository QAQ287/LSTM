# -*- coding: utf-8 -*-
"""最后修正: TABLE[24]旧样本数 + CSV说明 + VARCHAR笔误"""
import docx

doc = docx.Document('田黎明_2022002831_修正版.docx')
fixed = 0

# --- 1. TABLE[24] R2C1: 148 -> 1737 ---
t24 = doc.tables[24]
for ri, old_c, new_c in [(2, '148', '1737'), (3, '65', '540')]:
    cell = t24.rows[ri].cells[1]
    for p in cell.paragraphs:
        for r in p.runs:
            if r.text.strip() == old_c:
                r.text = new_c
                fixed += 1
                print(f"TABLE[24] R{ri}C1: {old_c} -> {new_c} ✓")

# --- 2. CSV导入速度说明修正 ---
for t in doc.tables:
    for row in t.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                for r in p.runs:
                    if '1189万条/分钟' in r.text:
                        r.text = r.text.replace(
                            '0.025秒（约1189万条/分钟）',
                            '0.025秒（内存解析速度）'
                        )
                        fixed += 1
                        print(f"CSV速度说明已修正 ✓")
                    if 'VARCHAR|255' in r.text:
                        r.text = r.text.replace('VARCHAR|255', 'VARCHAR(255)')
                        fixed += 1
                        print(f"VARCHAR笔误已修正 ✓")

# 段落中也可能有
for para in doc.paragraphs:
    for r in para.runs:
        if '1189万条/分钟' in r.text:
            r.text = r.text.replace(
                '0.025秒（约1189万条/分钟）',
                '0.025秒（内存解析速度）'
            )
            fixed += 1

doc.save('田黎明_2022002831_修正版.docx')
print(f"\n共修复 {fixed} 处, 已保存")

# --- 最终全量验证 ---
doc2 = docx.Document('田黎明_2022002831_修正版.docx')
text = ''
for p in doc2.paragraphs:
    text += p.text + '\n'
for t in doc2.tables:
    for r in t.rows:
        for c in r.cells:
            text += c.text + '\n'

# 全面的旧值检查
OLD_VALS = [
    '20.13%', '10.03%', '19.52%', '18.95%', '21.08%', '22.53%',
    '6.44%',  '9.15%',
    '82.35', '88.49', '0.9840', '145.92', '133.10',
    '53.53%', '22.12%', '75.65%', '85.38%', '86.57%',
    '9.73%', '8.07%', '5.07%', '4.78%', '1.77%',
    'VARCHAR|255', '1189万条/分钟',
]

remaining = [v for v in OLD_VALS if v in text]
if remaining:
    print(f"❌ 仍有残留: {remaining}")
else:
    print("✅ 全部旧值已清除! 论文数据完全一致!")

# 展示核心表最终状态
for ti in [1, 17, 18, 19, 22, 23, 24, 25]:
    t = doc2.tables[ti]
    print(f"\nTABLE[{ti}]:")
    for ri, row in enumerate(t.rows):
        if ri > 6:
            break
        cells = [c.text.strip() for c in row.cells]
        print(f"  {cells}")
