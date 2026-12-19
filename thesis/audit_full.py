# -*- coding: utf-8 -*-
"""全面扫描修正版docx: 段落+表格完整索引"""
import docx
import re

doc = docx.Document('田黎明_2022002831_修正版.docx')

with open('thesis/full_audit.txt', 'w', encoding='utf-8') as f:
    # 所有段落
    f.write("="*80 + "\nALL PARAGRAPHS\n" + "="*80 + "\n")
    for i, para in enumerate(doc.paragraphs):
        t = para.text.strip()
        if t:
            # 标记包含"表"或"图"的段落
            marker = ''
            if re.search(r'表\s*\d', t): marker = ' [TABLE-REF]'
            if re.search(r'图\s*\d', t): marker += ' [FIGURE-REF]'
            f.write(f"P[{i}]{marker}: {t[:200]}\n")
    
    # 所有表格
    f.write("\n\n" + "="*80 + "\nALL TABLES (with preceding paragraph context)\n" + "="*80 + "\n")
    for ti, table in enumerate(doc.tables):
        f.write(f"\n--- TABLE[{ti}] ---\n")
        for ri, row in enumerate(table.rows):
            cells = [c.text.strip().replace('\n','|')[:80] for c in row.cells]
            f.write(f"  R{ri}: {' || '.join(cells)}\n")

print("Done - thesis/full_audit.txt")
