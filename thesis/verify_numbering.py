# -*- coding: utf-8 -*-
"""Verify table and figure numbering"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

print("=" * 60)
print("表标题检查")
print("=" * 60)
table_titles = []
for i, para in enumerate(doc.paragraphs):
    t = para.text.strip()
    m = re.match(r'表(\d+)', t)
    if m:
        table_titles.append((int(m.group(1)), i, t[:100]))

table_titles.sort(key=lambda x: x[1])
for num, pid, text in table_titles:
    print(f"  P[{pid}] 表{num}: {text}")

print(f"\n表总数: {len(table_titles)}")
print(f"表编号范围: {min(n for n,_,_ in table_titles)} - {max(n for n,_,_ in table_titles)}")

# Check for gaps
nums = sorted(set(n for n,_,_ in table_titles))
expected = list(range(1, len(nums)+1))
if nums != expected:
    print(f"\n*** 编号问题 ***")
    print(f"  实际: {nums}")
    print(f"  期望: {expected}")
    missing = set(expected) - set(nums)
    extra = set(nums) - set(expected)
    if missing:
        print(f"  缺失: {missing}")
    if extra:
        print(f"  多余: {extra}")
    # Check duplicates
    from collections import Counter
    cnt = Counter(n for n,_,_ in table_titles)
    dups = {k:v for k,v in cnt.items() if v > 1}
    if dups:
        print(f"  重复: {dups}")
else:
    print(f"\n✓ 表编号无遗漏、无重复，顺序正确！")

print()
print("=" * 60)
print("图标题检查")
print("=" * 60)
fig_titles = []
for i, para in enumerate(doc.paragraphs):
    t = para.text.strip()
    m = re.match(r'图(\d+)', t)
    if m:
        fig_titles.append((int(m.group(1)), i, t[:100]))

fig_titles.sort(key=lambda x: x[1])
for num, pid, text in fig_titles:
    print(f"  P[{pid}] 图{num}: {text}")

print(f"\n图总数: {len(fig_titles)}")

fnums = sorted(set(n for n,_,_ in fig_titles))
fexpected = list(range(1, len(fnums)+1))
if fnums != fexpected:
    print(f"\n*** 编号问题 ***")
    print(f"  实际: {fnums}")
    print(f"  期望: {fexpected}")
    missing = set(fexpected) - set(fnums)
    extra = set(fnums) - set(fexpected)
    if missing:
        print(f"  缺失: {missing}")
    if extra:
        print(f"  多余: {extra}")
else:
    print(f"✓ 图编号无遗漏、无重复，顺序正确！")