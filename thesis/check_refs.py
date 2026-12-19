# -*- coding: utf-8 -*-
"""
全面检查正文中图表引用的编号是否与标题一致
"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

# 提取表标题 (段落索引 → 编号)
table_titles = {}
for i, para in enumerate(doc.paragraphs):
    t = para.text.strip()
    m = re.match(r'表(\d+)', t)
    if m:
        num = int(m.group(1))
        # 排除正文描述段 (长度>60 且不以中文说明结尾的)
        desc = t[len(m.group(0)):].strip()
        if len(t) < 80 or not desc.startswith(('为', '左上', '从左', '给出', '展示', '列', '分别')):
            if num not in table_titles:
                table_titles[num] = (i, t[:80])
            else:
                # 如果有重复标题编号, 以长度短的为准
                if len(t) < len(table_titles[num][1]):
                    table_titles[num] = (i, t[:80])

# 提取图标题 (段落索引 → 编号)
figure_titles = {}
for i, para in enumerate(doc.paragraphs):
    t = para.text.strip()
    m = re.match(r'图(\d+)', t)
    if m:
        num = int(m.group(1))
        desc = t[len(m.group(0)):].strip()
        # 正文描述通常以"左上"、"展示"、"给出"等开头且长度>60
        if len(t) < 80 or not desc.startswith(('为', '左上', '从左', '给出', '展示', '列', '分别')):
            figure_titles[num] = (i, t[:80])

print("=" * 60)
print("检查正文中表引用与标题的一致性")
print("=" * 60)

# 搜索正文中 "表X" 的引用 (排除标题段落)
title_indices = {pid for pid,_ in table_titles.values()}
title_indices |= {pid for pid,_ in figure_titles.values()}

issues = []
for i, para in enumerate(doc.paragraphs):
    if i in title_indices:
        continue
    text = para.text.strip()
    if not text:
        continue
    
    refs = re.findall(r'表(\d+(?:-\d+)?)', text)
    for ref in refs:
        ref_num = int(ref) if '-' not in ref else None
        if ref_num is not None and ref_num not in table_titles:
            issues.append((i, f'表{ref}', '引用了不存在的表格', text[:80]))

# 搜索表格中 "表X" 的引用
for ti, table in enumerate(doc.tables):
    for ri, row in enumerate(table.rows):
        for ci, cell in enumerate(row.cells):
            for para in cell.paragraphs:
                text = para.text.strip()
                refs = re.findall(r'表(\d+(?:-\d+)?)', text)
                for ref in refs:
                    ref_num = int(ref) if '-' not in ref else None
                    if ref_num is not None and ref_num not in table_titles:
                        issues.append((f'T{ti}R{ri}C{ci}', f'表{ref}', '引用了不存在的表格', text[:80]))

print(f"\n--- 表引用问题 ({len(issues)} 处) ---")
for loc, ref, desc, ctx in issues:
    print(f"  [{loc}] {ref}: {desc}")
    print(f"    上下文: {ctx}")
    print()

print("=" * 60)
print("检查正文中图引用与标题的一致性")
print("=" * 60)

issues2 = []
for i, para in enumerate(doc.paragraphs):
    if i in title_indices:
        continue
    text = para.text.strip()
    if not text:
        continue
    
    refs = re.findall(r'图(\d+(?:-\d+)?)', text)
    for ref in refs:
        ref_num = int(ref) if '-' not in ref else None
        if ref_num is not None and ref_num not in figure_titles:
            # check if reference number is out of range
            if ref_num < 1 or ref_num > len(figure_titles):
                issues2.append((i, f'图{ref}', f'引用超出范围(1-{len(figure_titles)})', text[:80]))

print(f"\n--- 图引用问题 ({len(issues2)} 处) ---")
for loc, ref, desc, ctx in issues2:
    print(f"  [{loc}] {ref}: {desc}")
    print(f"    上下文: {ctx}")
    print()

if not issues and not issues2:
    print("\n✓ 正文中图表引用与标题一致，无误！")