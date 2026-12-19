# -*- coding: utf-8 -*-
"""最终验证脚本"""
import docx, re

doc = docx.Document('田黎明_2022002831_修正版.docx')

all_text = ''
for p in doc.paragraphs: all_text += p.text + '\n'
for t in doc.tables:
    for r in t.rows:
        for c in r.cells: all_text += c.text + '\n'

print('='*60)
print('最终验证: 5大类问题')
print('='*60)

# 1. 表编号去重
print('\n一、表格编号去重:')
for pat, desc in [(r'表1\s', '表1上下文'), (r'表2\s', '表2上下文')]:
    for m in re.finditer(pat, all_text):
        print(f'  {desc}: ...{all_text[m.start():m.start()+25].strip()}...')

# 2. 正文矛盾
print('\n二、正文矛盾:')
issues = {
    '均超过0.97': '残留',
    '97%以上': '残留',
    '0.74和3.00': '残留旧MAE描述',
}
for k, v in issues.items():
    if k in all_text: print(f'  FAIL: {v} - [{k}]')
good = {
    '均超过0.94': 'R2描述修正',
    '约94%': '方差解释修正',
    '2.66个单位': 'MAE描述修正',
    '详情见表4': '引用修正',
}
for k, v in good.items():
    if k not in all_text: print(f'  MISS: {v} - [{k}]')

# 3. 7437说明
print('\n三、7437说明:')
if '7437 = 2479' in all_text:
    print('  PASS')
else:
    print('  MISS')

# 4. 引用
print('\n四、引用:')
if '结果如表22所示' in all_text: print('  FAIL: 仍引用表22')
elif '结果如表24所示' in all_text: print('  PASS')
else: print('  MISS: 引用未找到')

# 5. 格式
print('\n五、格式:')
if '|字段类型' in all_text: print('  FAIL: 竖线残留')
else: print('  PASS: 竖线')
if 'VARCHAR|255' in all_text: print('  FAIL: VARCHAR笔误')
else: print('  PASS: VARCHAR')

# 6. 数据
print('\n六、关键数据:')
data = ['8.40%','9.72%','9.00%','111.53','113.27','111.03','0.9479','0.9463','0.9484',
        '123.30','128.31','64.64%','23.36%','7.26%','3.94%','0.73%','0.08%','255,172','201,796']
missing = [d for d in data if d not in all_text]
if missing: 
    for m in missing: print(f'  MISS: {m}')
else: print('  ALL PASS')

print('\n' + '='*60)
print('Done')
