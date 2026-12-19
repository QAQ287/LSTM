# -*- coding: utf-8 -*-
"""Debug: check why P[141] and P[180] weren't fixed"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

for pid in [141, 180]:
    para = doc.paragraphs[pid]
    print(f"\n=== P[{pid}] ===")
    print(f"  text: '{para.text}'")
    print(f"  runs:")
    for ri, run in enumerate(para.runs):
        print(f"    run[{ri}]: '{run.text}'")

# Test regex matching
text1 = doc.paragraphs[141].text
text2 = doc.paragraphs[180].text

pat_1_1 = re.compile(re.escape('表1-1'))
pat_2_1 = re.compile(re.escape('表2-1'))

print(f"\nRegex test:")
print(f"  '表1-1' pattern: {re.escape('表1-1')}")
print(f"  Match in P[141]: {pat_1_1.search(text1)}")
print(f"  '表2-1' pattern: {re.escape('表2-1')}")
print(f"  Match in P[180]: {pat_2_1.search(text2)}")

# Also test the full replacement logic
PLACEHOLDER_MAP = {'1-1': '【TBL_1_1】', '2-1': '【TBL_2_1】'}
TABLE_MAP = {'1-1': '3', '2-1': '4'}

def replace_in_text(text, patterns, mapping):
    for pat, old_num in patterns:
        placeholder = PLACEHOLDER_MAP[old_num]
        text = pat.sub(placeholder, text)
    return text

def replace_placeholders(text):
    for old_num, new_num in TABLE_MAP.items():
        placeholder = PLACEHOLDER_MAP[old_num]
        text = text.replace(placeholder, '表' + new_num)
    return text

patterns = [(pat_1_1, '1-1'), (pat_2_1, '2-1')]

print(f"\nFull test on P[141]:")
step1 = replace_in_text(text1, patterns, PLACEHOLDER_MAP)
print(f"  step1: '{step1}'")
step2 = replace_placeholders(step1)
print(f"  step2: '{step2}'")
print(f"  changed: {step2 != text1}")