#!/usr/bin/env python3
"""
从实验日志中提取性能指标
"""

import os
import re
import pandas as pd
from pathlib import Path

def extract_metrics_from_log(log_file):
    """从单个日志文件中提取指标"""
    
    metrics = {
        'total_time': None,
        'map_output_records': None,
        'map_output_bytes': None,
        'combiner_input_records': None,
        'combiner_output_records': None,
        'reduction_rate': None,
        'reduce_input_records': None,
        'shuffle_bytes': None
    }
    
    try:
        with open(log_file, 'r') as f:
            content = f.read()
            
            # 提取作业执行时间（从日志的时间戳计算）
            time_pattern = r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})'
            times = re.findall(time_pattern, content)
            if len(times) >= 2:
                from datetime import datetime
                start_time = datetime.strptime(times[0], '%Y-%m-%d %H:%M:%S')
                end_time = datetime.strptime(times[-1], '%Y-%m-%d %H:%M:%S')
                metrics['total_time'] = int((end_time - start_time).total_seconds() * 1000)
            
            # 从MapReduce计数器中提取指标
            # Map output records
            match = re.search(r'Map output records=(\d+)', content)
            if match:
                metrics['map_output_records'] = int(match.group(1))
            
            # Map output bytes
            match = re.search(r'Map output bytes=(\d+)', content)
            if match:
                metrics['map_output_bytes'] = int(match.group(1))
            
            # Combiner input records
            match = re.search(r'Combine input records=(\d+)', content)
            if match:
                metrics['combiner_input_records'] = int(match.group(1))
            
            # Combiner output records
            match = re.search(r'Combine output records=(\d+)', content)
            if match:
                metrics['combiner_output_records'] = int(match.group(1))
                # 计算聚合率
                if metrics['combiner_input_records'] and metrics['combiner_input_records'] > 0:
                    reduction = 100.0 * (1 - metrics['combiner_output_records'] / metrics['combiner_input_records'])
                    metrics['reduction_rate'] = round(reduction, 2)
            
            # Reduce input records
            match = re.search(r'Reduce input records=(\d+)', content)
            if match:
                metrics['reduce_input_records'] = int(match.group(1))
            
            # Shuffle bytes
            match = re.search(r'Reduce shuffle bytes=(\d+)', content)
            if match:
                metrics['shuffle_bytes'] = int(match.group(1))
    
    except Exception as e:
        print(f"Error processing {log_file}: {e}")
    
    return metrics

def process_all_logs(result_dir='experiment_results'):
    """处理所有日志文件"""
    
    records = []
    
    # 遍历所有日志文件
    log_files = sorted(Path(result_dir).glob('*.log'))
    
    print(f"Found {len(log_files)} log files")
    
    for log_file in log_files:
        filename = log_file.stem  # 不包含扩展名的文件名
        
        # 解析文件名
        # 格式: data_small_uniform_with_combiner_run1
        parts = filename.split('_')
        
        # 提取数据集名称
        if 'with_combiner' in filename:
            dataset = filename.split('_with_combiner')[0]
            use_combiner = True
        elif 'without_combiner' in filename:
            dataset = filename.split('_without_combiner')[0]
            use_combiner = False
        else:
            print(f"Skipping {filename}: cannot parse")
            continue
        
        # 提取运行次数
        run_match = re.search(r'run(\d+)', filename)
        run_id = int(run_match.group(1)) if run_match else 1
        
        # 提取指标
        metrics = extract_metrics_from_log(log_file)
        
        # 构建记录
        record = {
            'Experiment': filename,
            'Dataset': dataset,
            'UseCombiner': use_combiner,
            'RunID': run_id,
            'TotalTime': metrics['total_time'],
            'MapOutputRecords': metrics['map_output_records'],
            'MapOutputBytes': metrics['map_output_bytes'],
            'CombinerInputRecords': metrics['combiner_input_records'] if use_combiner else 'N/A',
            'CombinerOutputRecords': metrics['combiner_output_records'] if use_combiner else 'N/A',
            'ReductionRate': metrics['reduction_rate'] if use_combiner else 'N/A',
            'ReduceInputRecords': metrics['reduce_input_records'],
            'ShuffleBytes': metrics['shuffle_bytes']
        }
        
        records.append(record)
        
        # 打印处理进度
        if metrics['total_time']:
            status = "✓"
        else:
            status = "✗"
        print(f"{status} {filename}: {metrics['total_time']}ms")
    
    return pd.DataFrame(records)

def generate_summary(df):
    """生成汇总统计"""
    
    # 转换数据类型
    numeric_cols = ['TotalTime', 'MapOutputRecords', 'MapOutputBytes', 
                    'ReduceInputRecords', 'ShuffleBytes']
    
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # 按数据集和是否使用Combiner分组
    summary = df.groupby(['Dataset', 'UseCombiner']).agg({
        'TotalTime': ['mean', 'std', 'min', 'max'],
        'ShuffleBytes': ['mean', 'std'],
        'ReduceInputRecords': ['mean', 'std'],
        'MapOutputRecords': 'mean'
    }).round(2)
    
    return summary

def calculate_improvements(df):
    """计算性能提升"""
    
    improvements = []
    
    for dataset in df['Dataset'].unique():
        subset = df[df['Dataset'] == dataset]
        
        with_combiner = subset[subset['UseCombiner'] == True]
        without_combiner = subset[subset['UseCombiner'] == False]
        
        if len(with_combiner) > 0 and len(without_combiner) > 0:
            # 计算平均值
            time_without = without_combiner['TotalTime'].mean()
            time_with = with_combiner['TotalTime'].mean()
            
            shuffle_without = without_combiner['ShuffleBytes'].mean()
            shuffle_with = with_combiner['ShuffleBytes'].mean()
            
            reduce_without = without_combiner['ReduceInputRecords'].mean()
            reduce_with = with_combiner['ReduceInputRecords'].mean()
            
            # 计算改进百分比
            if time_without > 0:
                time_improvement = 100 * (time_without - time_with) / time_without
            else:
                time_improvement = 0
                
            if shuffle_without > 0:
                shuffle_reduction = 100 * (shuffle_without - shuffle_with) / shuffle_without
            else:
                shuffle_reduction = 0
                
            if reduce_without > 0:
                reduce_reduction = 100 * (reduce_without - reduce_with) / reduce_without
            else:
                reduce_reduction = 0
            
            # 获取平均聚合率
            avg_reduction_rate = with_combiner['ReductionRate'].apply(
                lambda x: float(x) if x != 'N/A' else 0
            ).mean()
            
            improvements.append({
                'Dataset': dataset,
                'TimeWithout(ms)': round(time_without, 2),
                'TimeWith(ms)': round(time_with, 2),
                'TimeImprovement(%)': round(time_improvement, 2),
                'ShuffleReduction(%)': round(shuffle_reduction, 2),
                'ReduceInputReduction(%)': round(reduce_reduction, 2),
                'AvgCombinerReductionRate(%)': round(avg_reduction_rate, 2)
            })
    
    return pd.DataFrame(improvements)

def main():
    print("="*80)
    print("从实验日志提取性能指标")
    print("="*80)
    
    # 处理所有日志
    print("\n[1/4] 处理日志文件...")
    df = process_all_logs()
    
    if df.empty:
        print("错误: 没有找到有效的日志文件")
        return
    
    # 保存原始数据
    output_file = 'experiment_results/metrics_summary.csv'
    df.to_csv(output_file, index=False)
    print(f"\n✓ 原始数据保存到: {output_file}")
    
    # 生成汇总统计
    print("\n[2/4] 生成汇总统计...")
    summary = generate_summary(df)
    summary_file = 'experiment_results/detailed_summary.csv'
    summary.to_csv(summary_file)
    print(f"✓ 详细统计保存到: {summary_file}")
    
    # 计算性能提升
    print("\n[3/4] 计算性能提升...")
    improvements = calculate_improvements(df)
    improvement_file = 'experiment_results/performance_improvements.csv'
    improvements.to_csv(improvement_file, index=False)
    print(f"✓ 性能提升数据保存到: {improvement_file}")
    
    # 打印汇总报告
    print("\n[4/4] 生成汇总报告...")
    print("\n" + "="*80)
    print("性能提升汇总")
    print("="*80)
    print(improvements.to_string(index=False))
    print("="*80)
    
    # 保存简要报告
    report_file = 'experiment_results/summary_report.txt'
    with open(report_file, 'w') as f:
        f.write("="*80 + "\n")
        f.write("MapReduce Combiner实验结果汇总\n")
        f.write("="*80 + "\n\n")
        f.write("性能提升汇总:\n")
        f.write(improvements.to_string(index=False))
        f.write("\n\n" + "="*80 + "\n")
        f.write("详细统计:\n")
        f.write(summary.to_string())
        f.write("\n" + "="*80 + "\n")
    
    print(f"\n✓ 汇总报告保存到: {report_file}")
    
    print("\n" + "="*80)
    print("✓ 数据提取完成！")
    print("="*80)
    print("\n下一步: 运行可视化分析")
    print("  python3 scripts/analysis_notebook.py")

if __name__ == "__main__":
    main()