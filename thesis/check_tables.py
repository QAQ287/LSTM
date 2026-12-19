# -*- coding: utf-8 -*-
"""Find table titles between P[180] and P[400]"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

print("=== All paragraphs P[180]-P[410] containing '表' ===")
for i in range(180, 410):
    t = doc.paragraphs[i].text.strip()
    if '表' in t:
        # Show first 120 chars
        print(f"P[{i}]: '{t[:120]}'")

print("\n=== All table titles P[1]-P[1000] ===")
for i, para in enumerate(doc.paragraphs):
    t = para.text.strip()
    if re.match(r'表\d', t):
        print(f"P[{i}]: '{t[:100]}'")