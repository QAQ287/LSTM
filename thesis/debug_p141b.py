# -*- coding: utf-8 -*-
"""Debug: test fix_paragraph on P[141] and P[180]"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

TABLE_MAP = {
    '1': '1', '2': '2',
    '1-1': '3', '2-1': '4',
    '3': '5', '4': '6', '5': '7', '6': '8', '7': '9', '8': '10',
    '9': '11', '10': '12', '11': '13', '12': '14',
    '13': '15', '14': '16', '15': '17', '16': '18', '17': '19', '18': '20',
    '19': '21', '20': '22', '21': '23', '22': '24', '23': '25', '24': '26',
}

PLACEHOLDER_MAP = {}
for old_num in TABLE_MAP:
    placeholder = f'【TBL_{old_num.replace("-", "_")}】'
    PLACEHOLDER_MAP[old_num] = placeholder

def build_patterns(mapping, prefix='表'):
    patterns = []
    for old_num in mapping:
        if '-' in old_num:
            pat = re.escape(prefix + old_num)
        else:
            pat = re.escape(prefix + old_num) + r'(?!\d)'
        patterns.append((re.compile(pat), old_num))
    patterns.sort(key=lambda x: len(x[0].pattern), reverse=True)
    return patterns

TABLE_PATTERNS = build_patterns(PLACEHOLDER_MAP, '表')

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

for pid in [141, 180]:
    para = doc.paragraphs[pid]
    full_text = para.text
    print(f"P[{pid}] original: '{full_text}'")
    step1 = replace_in_text(full_text, TABLE_PATTERNS, PLACEHOLDER_MAP)
    print(f"  step1: '{step1}'")
    step2 = replace_placeholders(step1)
    print(f"  step2: '{step2}'")
    print(f"  equal: {step2 == full_text}")
    print(f"  runs count: {len(para.runs)}")

# Also list all patterns in order
print("\n=== Patterns (in order) ===")
for pat, old_num in TABLE_PATTERNS[:10]:
    print(f"  '{pat.pattern}' -> PLACEHOLDER_MAP['{old_num}']")
print(f"  ... ({len(TABLE_PATTERNS)} total)")