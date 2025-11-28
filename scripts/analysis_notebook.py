#!/usr/bin/env python3
"""
MapReduce Combiner实验结果分析与可视化
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# 设置中文字体和样式
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
sns.set_style("whitegrid")

# 读取实验数据
try:
    df = pd.read_csv('experiment_results/metrics_summary.csv')
except FileNotFoundError:
    print("错误: 未找到 metrics_summary.csv")
    print("请先运行: python3 scripts/extract_results.py")
    exit(1)

# 数据清洗
df['TotalTime'] = pd.to_numeric(df['TotalTime'], errors='coerce')
df['ShuffleBytes'] = pd.to_numeric(df['ShuffleBytes'], errors='coerce')
df['ReduceInputRecords'] = pd.to_numeric(df['ReduceInputRecords'], errors='coerce')

# 删除包含NaN的行
df = df.dropna(subset=['TotalTime', 'ShuffleBytes', 'ReduceInputRecords'])

if df.empty:
    print("错误: 没有有效的实验数据")
    print("请检查日志文件是否包含完整的统计信息")
    exit(1)

# 添加数据集大小和分布类型列
df['DataSize'] = df['Dataset'].apply(lambda x: 'Small' if 'small' in x 
                                      else ('Medium' if 'medium' in x else ('Large' if 'large' in x else 'Medium(highly skew)')))
df['Distribution'] = df['Dataset'].apply(lambda x: 'Skewed' if 'skewed' in x else 'Uniform')

print(f"成功加载 {len(df)} 条实验记录")

###############################################################################
# 图1: 执行时间对比
###############################################################################
def plot_execution_time():
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # 按数据大小分组
    for idx, dist_type in enumerate(['Uniform', 'Skewed']):
        ax = axes[idx]
        data = df[df['Distribution'] == dist_type]
        
        if data.empty:
            print(f"警告: 没有 {dist_type} 分布的数据")
            continue
        
        # 按UseCombiner分组
        pivot = data.pivot_table(values='TotalTime', 
                                 index='DataSize', 
                                 columns='UseCombiner', 
                                 aggfunc='mean')
        
        if pivot.empty:
            print(f"警告: {dist_type} 分布数据透视表为空")
            continue
        
        # 确保有两列数据
        if False not in pivot.columns or True not in pivot.columns:
            print(f"警告: {dist_type} 分布缺少对比数据")
            continue
        
        x = np.arange(len(pivot.index))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, pivot[False], width, label='Without Combiner', color='#e74c3c')
        bars2 = ax.bar(x + width/2, pivot[True], width, label='With Combiner', color='#2ecc71')
        
        ax.set_xlabel('Dataset Size', fontsize=12)
        ax.set_ylabel('Execution Time (ms)', fontsize=12)
        ax.set_title(f'Execution Time - {dist_type} Distribution', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(pivot.index)
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        # 添加数值标签
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                if not np.isnan(height):
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{int(height)}',
                           ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig('experiment_results/execution_time_comparison.png', dpi=300, bbox_inches='tight')
    print("✓ Saved: execution_time_comparison.png")
    plt.close()

###############################################################################
# 图2: Shuffle数据量对比
###############################################################################
def plot_shuffle_bytes():
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    for idx, dist_type in enumerate(['Uniform', 'Skewed']):
        ax = axes[idx]
        data = df[df['Distribution'] == dist_type]
        
        if data.empty:
            continue
        
        pivot = data.pivot_table(values='ShuffleBytes', 
                                 index='DataSize', 
                                 columns='UseCombiner', 
                                 aggfunc='mean')
        
        if pivot.empty or False not in pivot.columns or True not in pivot.columns:
            continue
        
        # 转换为MB
        pivot = pivot / (1024 * 1024)
        
        x = np.arange(len(pivot.index))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, pivot[False], width, label='Without Combiner', color='#e67e22')
        bars2 = ax.bar(x + width/2, pivot[True], width, label='With Combiner', color='#3498db')
        
        ax.set_xlabel('Dataset Size', fontsize=12)
        ax.set_ylabel('Shuffle Data (MB)', fontsize=12)
        ax.set_title(f'Shuffle Bytes - {dist_type} Distribution', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(pivot.index)
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        
        # 添加数值标签
        for bars in [bars1, bars2]:
            for bar in bars:
                height = bar.get_height()
                if not np.isnan(height):
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{height:.1f}',
                           ha='center', va='bottom', fontsize=9)
    
    plt.tight_layout()
    plt.savefig('experiment_results/shuffle_bytes_comparison.png', dpi=300, bbox_inches='tight')
    print("✓ Saved: shuffle_bytes_comparison.png")
    plt.close()

###############################################################################
# 图3: Reduce输入记录数对比
###############################################################################
def plot_reduce_input():
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    for idx, dist_type in enumerate(['Uniform', 'Skewed']):
        ax = axes[idx]
        data = df[df['Distribution'] == dist_type]
        
        if data.empty:
            continue
        
        pivot = data.pivot_table(values='ReduceInputRecords', 
                                 index='DataSize', 
                                 columns='UseCombiner', 
                                 aggfunc='mean')
        
        if pivot.empty or False not in pivot.columns or True not in pivot.columns:
            continue
        
        x = np.arange(len(pivot.index))
        width = 0.35
        
        bars1 = ax.bar(x - width/2, pivot[False], width, label='Without Combiner', color='#9b59b6')
        bars2 = ax.bar(x + width/2, pivot[True], width, label='With Combiner', color='#1abc9c')
        
        ax.set_xlabel('Dataset Size', fontsize=12)
        ax.set_ylabel('Reduce Input Records', fontsize=12)
        ax.set_title(f'Reduce Input Records - {dist_type} Distribution', fontsize=14, fontweight='bold')
        ax.set_xticks(x)
        ax.set_xticklabels(pivot.index)
        ax.legend()
        ax.grid(axis='y', alpha=0.3)
        ax.ticklabel_format(style='plain', axis='y')
        
    plt.tight_layout()
    plt.savefig('experiment_results/reduce_input_comparison.png', dpi=300, bbox_inches='tight')
    print("✓ Saved: reduce_input_comparison.png")
    plt.close()

###############################################################################
# 图4: 性能提升百分比
###############################################################################
def plot_performance_improvement():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
    
    # 计算性能提升
    improvements = []
    
    for dataset in sorted(df['Dataset'].unique()):
        subset = df[df['Dataset'] == dataset]
        
        without = subset[subset['UseCombiner'] == False]
        with_c = subset[subset['UseCombiner'] == True]
        
        if len(without) > 0 and len(with_c) > 0:
            time_without = without['TotalTime'].mean()
            time_with = with_c['TotalTime'].mean()
            shuffle_without = without['ShuffleBytes'].mean()
            shuffle_with = with_c['ShuffleBytes'].mean()
            
            if time_without > 0:
                time_improvement = 100 * (time_without - time_with) / time_without
            else:
                time_improvement = 0
                
            if shuffle_without > 0:
                shuffle_improvement = 100 * (shuffle_without - shuffle_with) / shuffle_without
            else:
                shuffle_improvement = 0
            
            dist_type = 'Skewed' if 'skewed' in dataset else 'Uniform'
            
            improvements.append({
                'Dataset': dataset,
                'Distribution': dist_type,
                'TimeImprovement': time_improvement,
                'ShuffleImprovement': shuffle_improvement
            })
    
    imp_df = pd.DataFrame(improvements)
    
    # 按数据集名称排序并分别绘制
    datasets = sorted(imp_df['Dataset'].unique())
    x = np.arange(len(datasets))
    width = 0.35
    
    # 为每个数据集准备数据
    time_improvements = []
    shuffle_improvements = []
    colors = []
    
    for dataset in datasets:
        row = imp_df[imp_df['Dataset'] == dataset].iloc[0]
        time_improvements.append(row['TimeImprovement'])
        shuffle_improvements.append(row['ShuffleImprovement'])
        colors.append('#e74c3c' if 'skewed' in dataset else '#3498db')
    
    # 执行时间提升
    bars1 = ax1.bar(x, time_improvements, width, color=colors, alpha=0.8)
    
    ax1.set_xlabel('Dataset', fontsize=12)
    ax1.set_ylabel('Time Improvement (%)', fontsize=12)
    ax1.set_title('Execution Time Improvement with Combiner', fontsize=14, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels([d.replace('data_', '') for d in datasets], 
                        rotation=45, ha='right', fontsize=9)
    
    # 添加图例
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#3498db', alpha=0.8, label='Uniform'),
        Patch(facecolor='#e74c3c', alpha=0.8, label='Skewed')
    ]
    ax1.legend(handles=legend_elements)
    ax1.grid(axis='y', alpha=0.3)
    ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    
    # 添加数值标签
    for i, (bar, val) in enumerate(zip(bars1, time_improvements)):
        ax1.text(bar.get_x() + bar.get_width()/2., val,
                f'{val:.1f}%', ha='center', va='bottom', fontsize=8)
    
    # Shuffle数据量减少
    bars2 = ax2.bar(x, shuffle_improvements, width, color=colors, alpha=0.8)
    
    ax2.set_xlabel('Dataset', fontsize=12)
    ax2.set_ylabel('Shuffle Reduction (%)', fontsize=12)
    ax2.set_title('Shuffle Bytes Reduction with Combiner', fontsize=14, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels([d.replace('data_', '') for d in datasets], 
                        rotation=45, ha='right', fontsize=9)
    ax2.legend(handles=legend_elements)
    ax2.grid(axis='y', alpha=0.3)
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
    
    # 添加数值标签
    for i, (bar, val) in enumerate(zip(bars2, shuffle_improvements)):
        ax2.text(bar.get_x() + bar.get_width()/2., val,
                f'{val:.1f}%', ha='center', va='bottom', fontsize=8)
    
    plt.tight_layout()
    plt.savefig('experiment_results/performance_improvement.png', dpi=300, bbox_inches='tight')
    print("✓ Saved: performance_improvement.png")
    plt.close()

###############################################################################
# 统计汇总表
###############################################################################
def generate_summary_table():
    print("\n" + "="*80)
    print("DETAILED STATISTICAL SUMMARY")
    print("="*80)
    
    summary = df.groupby(['Distribution', 'DataSize', 'UseCombiner']).agg({
        'TotalTime': ['mean', 'std'],
        'ShuffleBytes': ['mean', 'std'],
        'ReduceInputRecords': ['mean', 'std']
    }).round(2)
    
    print(summary)
    
    # 保存到文件
    summary.to_csv('experiment_results/detailed_summary.csv')
    print("\n✓ Saved: detailed_summary.csv")
    print("="*80)

###############################################################################
# 主函数
###############################################################################
def main():
    print("\n" + "="*80)
    print("Analyzing MapReduce Combiner Experiment Results")
    print("="*80 + "\n")
    
    plot_execution_time()
    plot_shuffle_bytes()
    plot_reduce_input()
    plot_performance_improvement()
    generate_summary_table()
    
    print("\n" + "="*80)
    print("Analysis completed! Check 'experiment_results/' folder for outputs.")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()