# -*- coding: utf-8 -*-
"""
图/表顺序编号修正脚本 (v2 - 修复排序bug)
- 图: 已按顺序排列(图1-图18)，验证即可
- 表: 将字母后缀去掉，全部改为纯数字顺序编号
  映射: 表1→表1, 表2→表2, 表1-1→表3, 表2-1→表4, 表3→表5, ..., 表24→表26
"""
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
    """Build regex patterns sorted by matching text length DESC (hyphenated first)."""
    patterns = []
    for old_num in mapping:
        if '-' in old_num:
            pat = re.escape(prefix + old_num)
        else:
            pat = re.escape(prefix + old_num) + r'(?!\d)'
        patterns.append((re.compile(pat), old_num))
    # Sort by old_num length DESC (so '1-1' before '1', '10' before '1')
    patterns.sort(key=lambda x: len(x[1]), reverse=True)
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


def fix_paragraph(para, patterns):
    full_text = para.text
    if not full_text:
        return False

    step1 = replace_in_text(full_text, patterns, PLACEHOLDER_MAP)
    step2 = replace_placeholders(step1)

    if step2 == full_text:
        return False

    for run in para.runs:
        run.text = ''
    if para.runs:
        para.runs[0].text = step2
    return True


def fix_all_paragraphs(doc, patterns):
    changes = 0
    for para in doc.paragraphs:
        if fix_paragraph(para, patterns):
            changes += 1
    return changes


def fix_all_tables(doc, patterns):
    changes = 0
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    if fix_paragraph(para, patterns):
                        changes += 1
    return changes


print("=" * 60)
print("表编号顺序化修正 (v2)")
print(f"共 {len(TABLE_MAP)} 个表 → 1 至 {len(TABLE_MAP)} 顺序编号")
print()

para_changes = fix_all_paragraphs(doc, TABLE_PATTERNS)
print(f"段落修改: {para_changes} 个段落")

table_changes = fix_all_tables(doc, TABLE_PATTERNS)
print(f"表格内修改: {table_changes} 个单元格段落")

print(f"\n总计: {para_changes + table_changes} 处修改")

doc.save('田黎明_2022002831_修正版.docx')
print(f"\n已保存 → 田黎明_2022002831_修正版.docx")
print("=" * 60)