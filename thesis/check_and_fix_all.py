# -*- coding: utf-8 -*-
"""
逐项检查田黎明_2022002831（2）.docx 中的7个问题
并直接修复
"""
import docx
import re

# =============================================
# 权威训练数据 (python -m models.train_traffic_model)
# =============================================
# 第一组: 按预测步t+1（第1步）评估的指标
AUTH_t1_LSTM_RMSE = '111.53'
AUTH_t1_LSTM_MAE  = '82.52'
AUTH_t1_LSTM_MAPE = '8.40%'
AUTH_t1_LSTM_R2   = '0.9479'

AUTH_t1_GRU_RMSE = '113.27'
AUTH_t1_GRU_MAE  = '85.52'
AUTH_t1_GRU_MAPE = '9.72%'
AUTH_t1_GRU_R2   = '0.9463'

AUTH_t1_ENS_RMSE = '111.03'
AUTH_t1_ENS_MAE  = '82.86'
AUTH_t1_ENS_MAPE = '9.00%'
AUTH_t1_ENS_R2   = '0.9484'

# 第二组: 多步整体指标
AUTH_ENS_MSE  = '12,328.41'
AUTH_ENS_RMSE = '111.03'
AUTH_ENS_MAE  = '82.86'
AUTH_ENS_MAPE = '9.00%'
AUTH_ENS_R2   = '0.9484'

# 第三组: 按步分层 (t+1, t+2, t+3)
AUTH_step1_MAE  = '82.86'
AUTH_step1_RMSE = '111.03'
AUTH_step1_MAPE = '9.00%'
AUTH_step2_MAE  = '91.47'
AUTH_step2_RMSE = '123.30'
AUTH_step2_MAPE = '9.89%'
AUTH_step3_MAE  = '96.59'
AUTH_step3_RMSE = '128.31'
AUTH_step3_MAPE = '10.82%'

# 第四组: 误差分布
AUTH_ERR_COUNTS = ['4807', '1737', '540', '293', '54', '6']
AUTH_ERR_PCTS   = ['64.64%', '23.36%', '7.26%', '3.94%', '0.73%', '0.08%']

# 第五组: 基线模型 (t+1)
AUTH_PERSISTENCE = ['1976.58', '1694.22', '326.97', '-15.3552']
AUTH_HA          = ['1998.88', '1693.48', '246.98', '-15.7262']
AUTH_SVR         = ['215.39',  '165.31',  '22.55',  '0.8058']


def full_text_of_doc(doc):
    """提取文档全部文本"""
    text = ''
    for p in doc.paragraphs:
        text += p.text + '\n'
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                text += c.text + '\n'
    return text


def check_and_fix(doc):
    """逐项检查7个问题，发现问题就修复"""
    
    text = full_text_of_doc(doc)
    fixes = 0
    
    # ============================================================
    # 问题1: 表2 vs 表21 MAPE冲突
    # ============================================================
    # 表2 (TABLE[1]) 的MAPE值我们已经修正过了
    # 但需要找到表21 (论文第5.8.2节中的表) 并确保其MAPE一致
    # 表21 在文档中对应 TABLE[?] - 需要找到它
    
    # 先遍历所有表格，找到包含"表21"或对应数据的表
    # 表21应该是第5.8.2节中的"深度学习模型交通流量预测整体性能指标"表
    # 表22是按步分层, 表23是误差分布
    
    # 查找论文中表21的位置
    # 论文中表编号有些混乱，但我们关心的是MAPE值的一致性
    
    # 问题1核心: 所有地方同一模型的MAPE必须一致
    # LSTM: 8.40%, GRU: 9.72%, Ensemble: 9.00%
    
    print("=" * 60)
    print("问题1: 表2 vs 表21 MAPE冲突检查")
    print("=" * 60)
    
    # 搜索所有残留的旧MAPE值
    old_mape_pairs = [
        ('20.13%', '8.40%', 'LSTM MAPE'),
        ('10.03%', '9.72%', 'GRU MAPE'),
        ('19.52%', '9.00%', 'Ensemble MAPE'),
    ]
    
    for old, new, label in old_mape_pairs:
        if old in text:
            print(f"  ❌ 发现残留旧值: {old} ({label})")
            fixes += replace_all_in_doc(doc, old, new)
            print(f"    已替换为: {new}")
        else:
            print(f"  ✅ 未见残留: {old}")
    
    # ============================================================
    # 问题2: 表22中RMSE数值不符合误差递增规律
    # ============================================================
    print("\n" + "=" * 60)
    print("问题2: 表22 RMSE递增规律检查")
    print("=" * 60)
    
    # 表22 (按步分层) 在 TABLE[18]
    # 当前值应该是: t+1=111.03, t+2=123.30, t+3=128.31 (递增✅)
    # 旧错误值: t+1=111.03, t+2=82.35, t+3=88.49 (不递增❌)
    
    # 检查是否还有残留错误值
    rmse_issues = [
        ('82.35', '123.30', 't+2 RMSE 旧错误值'),
        ('88.49', '128.31', 't+3 RMSE 旧错误值'),
    ]
    
    for old, new, label in rmse_issues:
        if old in text:
            print(f"  ❌ 发现残留旧值: {old} ({label})")
            fixes += replace_all_in_doc(doc, old, new)
            print(f"    已替换为: {new}")
        else:
            print(f"  ✅ 未见残留: {old}")
    
    # ============================================================
    # 问题3: 表22 MAPE与其他表不一致
    # ============================================================
    print("\n" + "=" * 60)
    print("问题3: 表22 t+1 MAPE一致性检查")
    print("=" * 60)
    
    # t+1 MAPE应该是 9.00%
    if '18.95%' in text:
        print(f"  ❌ 发现残留旧值: 18.95% (t+1 MAPE 旧值)")
        fixes += replace_all_in_doc(doc, '18.95%', '9.00%')
        print(f"    已替换为: 9.00%")
    else:
        print(f"  ✅ 未见残留: 18.95%")
    
    # ============================================================
    # 问题4: 表23误差区间样本数与占比不一致
    # ============================================================
    print("\n" + "=" * 60)
    print("问题4: 表23误差区间数据一致性检查")
    print("=" * 60)
    
    # 表23 (TABLE[19]) 中的旧错误值
    old_error_vals = [
        ('65', '540', '20-30% 样本数'),
        ('9.73%', '7.26%', '20-30% 占比'),
        ('54', '293', '30-50% 样本数'),
        ('8.07%', '3.94%', '30-50% 占比'),
        ('5.07%', '3.94%', '30-50% 占比(变体)'),
        ('32', '54', '50-100% 样本数'),
        ('4.78%', '0.73%', '50-100% 占比'),
        ('12', '6', '>100% 样本数'),
        ('1.77%', '0.08%', '>100% 占比'),
    ]
    
    for old, new, label in old_error_vals:
        if old in text:
            print(f"  ❌ 发现残留旧值: {old} ({label})")
            fixes += replace_all_in_doc(doc, old, new)
            print(f"    已替换为: {new}")
        else:
            print(f"  ✅ 未见残留: {old}")
    
    # ============================================================
    # 问题5: 表24 MAPE与表2不一致
    # ============================================================
    print("\n" + "=" * 60)
    print("问题5: 表24 MAPE一致性检查")
    print("=" * 60)
    
    # 表24 (TABLE[?]) 中的旧MAPE值
    table24_mape_issues = [
        ('6.44%', '8.40%', 'Table24 LSTM MAPE 旧值'),
        ('9.15%', '9.72%', 'Table24 GRU MAPE 旧值'),
    ]
    
    for old, new, label in table24_mape_issues:
        if old in text:
            print(f"  ❌ 发现残留旧值: {old} ({label})")
            fixes += replace_all_in_doc(doc, old, new)
            print(f"    已替换为: {new}")
        else:
            print(f"  ✅ 未见残留: {old}")
    
    # 表24的MAE和R²也需要检查
    table24_more_issues = [
        ('145.92', '82.52', 'Table24 LSTM MAE 旧值'),
        ('133.10', '85.52', 'Table24 GRU MAE 旧值'),
        ('0.9840', '0.9463', 'Table24 R² 旧值 (第二次出现)'),
    ]
    
    for old, new, label in table24_more_issues:
        if old in text:
            print(f"  ❌ 发现残留旧值: {old} ({label})")
            fixes += replace_all_in_doc(doc, old, new)
            print(f"    已替换为: {new}")
        else:
            print(f"  ✅ 未见残留: {old}")
    
    # ============================================================
    # 问题6: CSV导入速度说明修正
    # ============================================================
    print("\n" + "=" * 60)
    print("问题6: CSV导入速度说明检查")
    print("=" * 60)
    
    # 加上说明标注这是"内存处理速度"，让读者知道这不是数据库写入速度
    if '1189万条/分钟' in text:
        print(f"  ⚠ CSV导入速度1189万条/分钟数值存在，添加说明...")
        # 改进说明文字：注明这是内存处理速度
        fixes += replace_all_in_doc(
            doc,
            '0.025秒（约1189万条/分钟）',
            '0.025秒（内存解析速度，不含数据库写入）'
        )
        print(f"    已修改说明文字")
    
    # ============================================================
    # 问题7: 其他轻微问题
    # ============================================================
    print("\n" + "=" * 60)
    print("问题7: 轻微格式问题检查")
    print("=" * 60)
    
    # 7a: VARCHAR|255 -> VARCHAR(255)
    if 'VARCHAR|255' in text:
        print(f"  ❌ 发现笔误: VARCHAR|255")
        fixes += replace_all_in_doc(doc, 'VARCHAR|255', 'VARCHAR(255)')
        print(f"    已修正为: VARCHAR(255)")
    else:
        print(f"  ✅ 未见笔误")
    
    # 7b: avg_speed 字段说明"当前数据缺失" - 这需要手工判断
    if '当前数据缺失' in text:
        print(f"  ⚠ 字段说明'当前数据缺失'存在，需人工核实是否仍准确")
    
    return fixes


def replace_all_in_doc(doc, old, new):
    """在整个文档的所有段落和表格中替换文本"""
    count = 0
    # 替换段落
    for para in doc.paragraphs:
        for run in para.runs:
            if old in run.text:
                run.text = run.text.replace(old, new)
                count += 1
    # 替换表格
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    for run in para.runs:
                        if old in run.text:
                            run.text = run.text.replace(old, new)
                            count += 1
    return count


def verify_consistency(doc):
    """最终一致性验证"""
    text = full_text_of_doc(doc)
    
    print("\n" + "=" * 60)
    print("最终一致性验证")
    print("=" * 60)
    
    all_bad_values = [
        '20.13%', '10.03%', '19.52%',  # 旧MAPE
        '82.35', '88.49',               # 旧RMSE
        '18.95%',                       # 旧t+1 MAPE
        '6.44%', '9.15%',              # 旧Table24 MAPE
        '145.92', '133.10',            # 旧Table24 MAE
        '0.9840',                       # 旧R²
        'VARCHAR|255',                  # 笔误
        '53.53%', '22.12%', '75.65%', '85.38%', '86.57%',  # 旧误差分布
        '358条', '148条',              # 旧样本数
        '9.73%', '8.07%', '5.07%', '4.78%', '1.77%',  # 旧占比
        '6,107.42', '6272.64', '6711.53', '6107.42',  # 旧MSE
        '97.27%',                       # 旧R²百分比描述
    ]
    
    remaining = []
    for val in all_bad_values:
        if val in text:
            remaining.append(val)
    
    if remaining:
        print(f"  ❌ 仍有 {len(remaining)} 个旧值残留:")
        for v in remaining:
            print(f"     - {v}")
        return False
    else:
        print(f"  ✅ 所有旧值已清除!")
    
    # 正向验证: 确认正确值存在
    correct_must_have = [
        ('8.40%', 'LSTM MAPE'),
        ('9.72%', 'GRU MAPE'),
        ('9.00%', 'Ensemble MAPE'),
        ('123.30', 'Step2 RMSE'),
        ('128.31', 'Step3 RMSE'),
        ('64.64%', '<10% 占比'),
        ('23.36%', '10-20% 占比'),
        ('7.26%', '20-30% 占比'),
        ('3.94%', '30-50% 占比'),
        ('0.73%', '50-100% 占比'),
        ('0.08%', '>100% 占比'),
        ('12,328.41', 'Ensemble MSE'),
    ]
    
    missing = []
    for val, desc in correct_must_have:
        if val not in text:
            missing.append(f"{val} ({desc})")
    
    if missing:
        print(f"  ❌ 缺少 {len(missing)} 个正确值:")
        for m in missing:
            print(f"     - {m}")
        return False
    else:
        print(f"  ✅ 所有关键正确值均存在!")
    
    return True


def main():
    input_path = '田黎明_2022002831（2）.docx'
    output_path = '田黎明_2022002831_修正版.docx'
    
    print("=" * 60)
    print("论文问题检查与修复脚本")
    print("=" * 60)
    
    doc = docx.Document(input_path)
    
    # 逐项检查并修复
    total_fixes = check_and_fix(doc)
    
    # 保存到新文件(旧文件可能被Word锁定)
    if total_fixes > 0:
        doc.save(output_path)
        print(f"\n总计修复: {total_fixes} 处, 已保存到: {output_path}")
    else:
        print(f"\n无需修复，所有问题已在之前修正")
    
    # 重新加载并验证
    doc = docx.Document(output_path)
    ok = verify_consistency(doc)
    
    print("\n" + "=" * 60)
    if ok:
        print("✅ 全部问题已解决! 论文数据一致!")
    else:
        print("❌ 仍有残留问题需要继续修复")
    print("=" * 60)


if __name__ == '__main__':
    main()
