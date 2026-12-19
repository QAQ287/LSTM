# -*- coding: utf-8 -*-
"""
全面修正表编号 v4
v3 的 body fix 已将非标题段落的正文引用修正为正确编号
v4 只需修正被 cascading 破坏的标题编号
"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

# 表标题段落索引 → 正确的表编号
CORRECT_TITLES = {
    109: '1', 111: '2',
    141: '3', 180: '4',
    383: '5', 386: '6',
    390: '7', 392: '8',
    394: '9', 398: '10',
    403: '11', 407: '12',
    411: '13', 415: '14',
    889: '15', 892: '16',
    896: '17', 901: '18',
    903: '19', 908: '20',
    914: '21', 920: '22',
    932: '23', 935: '24',
    937: '25', 944: '26',
}

print("修正表标题...")
for pid, correct in CORRECT_TITLES.items():
    para = doc.paragraphs[pid]
    t = para.text.strip()
    # Extract current number
    m = re.match(r'表(\d+(?:-\d+)?)', t)
    if not m:
        print(f"  P[{pid}]: 无法解析标题 '{t[:60]}'")
        continue
    current = m.group(1)
    if current == correct:
        continue
    
    # Replace the number at the beginning
    old_prefix = '表' + current
    new_prefix = '表' + correct
    # Find the position of old_prefix in the full text
    full_text = para.text
    idx = full_text.find(old_prefix)
    if idx == -1:
        # Try regex
        new_text = re.sub(r'^表' + re.escape(current), '表' + correct, full_text)
    else:
        new_text = full_text[:idx] + new_prefix + full_text[idx + len(old_prefix):]
    
    if new_text != full_text:
        for run in para.runs:
            run.text = ''
        if para.runs:
            para.runs[0].text = new_text
        print(f"  P[{pid}]: 表{current} → 表{correct}")
    else:
        print(f"  P[{pid}]: 替换失败")

doc.save('田黎明_2022002831_修正版.docx')
print(f"\n已保存")
print("=" * 60)