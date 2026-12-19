# -*- coding: utf-8 -*-
"""Debug: check P[109] and P[111] - why aren't they in the table titles?"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

for pid in [108, 109, 110, 111]:
    para = doc.paragraphs[pid]
    t = para.text.strip()
    print(f"P[{pid}]: '{t[:120]}'")
    for ri, run in enumerate(para.runs):
        print(f"  run[{ri}]: '{run.text}'")
    print()