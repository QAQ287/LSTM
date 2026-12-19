# -*- coding: utf-8 -*-
"""Analyze run structure of table and figure title paragraphs"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

with open('thesis/title_runs.txt', 'w', encoding='utf-8') as f:
    f.write("=== TABLE TITLES ===\n")
    for i, para in enumerate(doc.paragraphs):
        t = para.text.strip()
        if re.match(r'表\d', t):
            f.write(f"\nP[{i}]: '{t[:120]}'\n")
            for ri, run in enumerate(para.runs):
                f.write(f"  run[{ri}]: '{run.text}'\n")

    f.write("\n\n=== FIGURE TITLES ===\n")
    for i, para in enumerate(doc.paragraphs):
        t = para.text.strip()
        if re.match(r'图\d', t):
            f.write(f"\nP[{i}]: '{t[:120]}'\n")
            for ri, run in enumerate(para.runs):
                f.write(f"  run[{ri}]: '{run.text}'\n")

print("Done - thesis/title_runs.txt")