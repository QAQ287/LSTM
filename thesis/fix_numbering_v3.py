# -*- coding: utf-8 -*-
"""
全面修正表编号（标题+正文引用）
当前状态 → 正确顺序(1-26):
  1-4: 正确,无需修改
  7,8,...,24: 需要-2 (7→5, 8→6, ..., 24→22)
  P[932]表25→23, P[935]表26→24
  P[937]表25→25 (不变), P[944]表26→26 (不变)
"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

# ================================================================
# 修正表标题 (按段落索引)
# ================================================================
TITLE_FIXES = {
    # P索引: (旧编号, 新编号)
    383: ('7', '5'),
    386: ('8', '6'),
    390: ('9', '7'),
    392: ('10', '8'),
    394: ('11', '9'),
    398: ('12', '10'),
    403: ('13', '11'),
    407: ('14', '12'),
    411: ('15', '13'),
    415: ('16', '14'),
    889: ('17', '15'),
    892: ('18', '16'),
    896: ('19', '17'),
    901: ('20', '18'),
    903: ('21', '19'),
    908: ('22', '20'),
    914: ('23', '21'),
    920: ('24', '22'),
    932: ('25', '23'),
    935: ('26', '24'),
    937: ('25', '25'),
    944: ('26', '26'),
}

print("修正表标题...")
for pid, (old, new) in TITLE_FIXES.items():
    para = doc.paragraphs[pid]
    title_text = para.text.strip()
    # Find and replace the table number in the text
    # The table number is at the beginning: "表X ..."
    new_text = re.sub(r'^表' + re.escape(old), '表' + new, para.text)
    if new_text != para.text:
        for run in para.runs:
            run.text = ''
        if para.runs:
            para.runs[0].text = new_text
        print(f"  P[{pid}]: 表{old} → 表{new}")
    else:
        print(f"  P[{pid}]: (无变化，标题中的编号可能不在runs起始位置)")

# ================================================================
# 修正正文引用 - 使用占位符两遍替换
# ================================================================

# 通用映射: 当前编号 → 正确编号
BODY_MAP = {}
# 7→5, 8→6, ..., 24→22
for old in range(7, 25):
    BODY_MAP[str(old)] = str(old - 2)

# 构建占位符
PLACEHOLDER_MAP = {}
for old in BODY_MAP:
    PLACEHOLDER_MAP[old] = f'【TBLREF_{old}】'

def build_patterns_descending(mapping):
    patterns = []
    for old_num in mapping:
        pat = re.compile(re.escape('表' + old_num) + r'(?!\d)')
        patterns.append((pat, old_num))
    patterns.sort(key=lambda x: len(x[1]), reverse=True)
    return patterns

BODY_PATTERNS = build_patterns_descending(PLACEHOLDER_MAP)

def apply_general_mapping(para_text):
    """Apply the general body text mapping (two-pass)."""
    if not para_text:
        return para_text, False

    # Pass 1: current → placeholder
    step1 = para_text
    for pat, old_num in BODY_PATTERNS:
        placeholder = PLACEHOLDER_MAP[old_num]
        step1 = pat.sub(placeholder, step1)

    if step1 == para_text:
        return para_text, False

    # Pass 2: placeholder → correct
    step2 = step1
    for old_num, new_num in BODY_MAP.items():
        placeholder = PLACEHOLDER_MAP[old_num]
        step2 = step2.replace(placeholder, '表' + new_num)

    return step2, True

def fix_paragraph_text(para):
    """Fix table numbers in a paragraph's text using general mapping."""
    new_text, changed = apply_general_mapping(para.text)
    if changed:
        for run in para.runs:
            run.text = ''
        if para.runs:
            para.runs[0].text = new_text
        return True
    return False

# Fix all paragraphs with general mapping (EXCEPT special-case paragraphs)
SPECIAL_PARAS = {923, 934}

print("\n修正正文引用（通用映射 表7-24→表5-22）...")
body_changes = 0
for i, para in enumerate(doc.paragraphs):
    if i in SPECIAL_PARAS:
        continue
    if fix_paragraph_text(para):
        body_changes += 1
        # print(f"  P[{i}]")

# Fix table cells
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for para in cell.paragraphs:
                if fix_paragraph_text(para):
                    body_changes += 1

print(f"  正文引用修正: {body_changes} 处")

# ================================================================
# 修正特殊段落 P[923] 和 P[934]
# ================================================================
print("\n修正特殊段落（P[923]和P[934]中重复的25/26）...")

# P[923]: "汇总于表25，...如表26所示，...如表25所示"
# → "汇总于表23，...如表24所示，...如表25所示"
p923 = doc.paragraphs[923]
text923 = p923.text
# First, apply general mapping (7-24→5-22)
text923_fixed, _ = apply_general_mapping(text923)

# Then fix the 表25/表26 occurrences in order
# Find all occurrences
import re as re2
all_25 = [(m.start(), m.end()) for m in re2.finditer(r'表25(?!\d)', text923_fixed)]
all_26 = [(m.start(), m.end()) for m in re2.finditer(r'表26(?!\d)', text923_fixed)]

print(f"  P[923] 表25出现次数: {len(all_25)}, 表26: {len(all_26)}")

# 1st 表25 → 表23, 2nd 表25 → 表25 (no change)
if len(all_25) >= 2:
    # Replace from right to left
    for idx, (start, end) in enumerate(reversed(all_25)):
        if idx == 1:  # second-to-last = 1st occurrence
            text923_fixed = text923_fixed[:start] + '表23' + text923_fixed[end:]

# 1st 表26 → 表24
if len(all_26) >= 1:
    text923_fixed = text923_fixed[:all_26[0][0]] + '表24' + text923_fixed[all_26[0][1]:]

if text923_fixed != p923.text:
    for run in p923.runs:
        run.text = ''
    if p923.runs:
        p923.runs[0].text = text923_fixed
    print(f"  P[923]: 已修正")
else:
    print(f"  P[923]: 无变化")

# P[934]: "表26列出了融合模型按三个预测步..."
# → "表24列出了..."
p934 = doc.paragraphs[934]
text934 = p934.text
text934_fixed, _ = apply_general_mapping(text934)

# Replace 表26 → 表24
text934_fixed = re.sub(r'表26(?!\d)', '表24', text934_fixed, count=1)

if text934_fixed != p934.text:
    for run in p934.runs:
        run.text = ''
    if p934.runs:
        p934.runs[0].text = text934_fixed
    print(f"  P[934]: 已修正")
else:
    print(f"  P[934]: 无变化")

# ================================================================
# 保存
# ================================================================
doc.save('田黎明_2022002831_修正版.docx')
print(f"\n已保存 → 田黎明_2022002831_修正版.docx")
print("=" * 60)