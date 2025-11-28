#!/usr/bin/env python3
"""
数据生成器：生成不同分布特征的测试数据
- 均匀分布：每个单词出现频率相近
- 倾斜分布（Zipf分布）：少数单词出现频率很高
"""

import random
import sys
from collections import Counter

def generate_uniform_data(num_words, vocab_size, output_file):
    """
    生成均匀分布的数据
    每个单词出现频率大致相同
    """
    vocabulary = [f"word{i}" for i in range(vocab_size)]
    
    with open(output_file, 'w') as f:
        for _ in range(num_words // 10):  # 每行10个单词
            words = random.choices(vocabulary, k=10)
            f.write(' '.join(words) + '\n')
    
    print(f"Generated uniform data: {output_file}")
    print(f"Total words: {num_words}, Vocabulary size: {vocab_size}")


def generate_skewed_data(num_words, vocab_size, output_file, skew_factor=1.5):
    """
    生成倾斜分布的数据（Zipf-like分布）
    使用幂律分布：少数单词占据大部分出现次数
    
    skew_factor: 倾斜程度，越大越倾斜
    - 1.0: 轻度倾斜
    - 1.5: 中度倾斜
    - 2.0: 重度倾斜
    """
    vocabulary = [f"word{i}" for i in range(vocab_size)]
    
    # 生成Zipf分布的权重
    # rank^(-skew_factor)
    weights = [1.0 / ((i + 1) ** skew_factor) for i in range(vocab_size)]
    
    # 归一化权重
    total_weight = sum(weights)
    weights = [w / total_weight for w in weights]
    
    # 生成数据
    word_counts = Counter()
    with open(output_file, 'w') as f:
        for _ in range(num_words // 10):  # 每行10个单词
            words = random.choices(vocabulary, weights=weights, k=10)
            word_counts.update(words)
            f.write(' '.join(words) + '\n')
    
    # 统计信息
    top_10 = word_counts.most_common(10)
    top_10_freq = sum(count for _, count in top_10)
    top_10_percentage = 100.0 * top_10_freq / num_words
    
    print(f"Generated skewed data: {output_file}")
    print(f"Total words: {num_words}, Vocabulary size: {vocab_size}")
    print(f"Skew factor: {skew_factor}")
    print(f"Top 10 words account for: {top_10_percentage:.2f}% of all words")
    print(f"Top 10 words: {top_10[:5]}...")


def main():
    # 生成不同规模和倾斜度的数据集
    
    print("=" * 60)
    print("Generating Test Datasets for Combiner Experiment")
    print("=" * 60)
    
    # 小规模数据集
    print("\n[1] Small Dataset (1MB):")
    generate_uniform_data(100000, 1000, "data_small_uniform.txt")
    generate_skewed_data(100000, 1000, "data_small_skewed.txt", skew_factor=1.5)
    
    # 中规模数据集
    print("\n[2] Medium Dataset (10MB):")
    generate_uniform_data(1000000, 5000, "data_medium_uniform.txt")
    generate_skewed_data(1000000, 5000, "data_medium_skewed.txt", skew_factor=1.5)
    
    # 大规模数据集
    print("\n[3] Large Dataset (100MB):")
    generate_uniform_data(10000000, 10000, "data_large_uniform.txt")
    generate_skewed_data(10000000, 10000, "data_large_skewed.txt", skew_factor=1.5)
    
    # 高倾斜数据集（用于对比极端情况）
    print("\n[4] Highly Skewed Dataset (10MB):")
    generate_skewed_data(1000000, 5000, "data_highly_skewed.txt", skew_factor=2.0)
    
    # 对应的高均匀分布数据集（用于对比）
    print("\n[5] Highly Uniform Dataset (10MB):")
    generate_uniform_data(1000000, 5000, "data_highly_uniform.txt")
    
    print("\n" + "=" * 60)
    print("Data generation completed!")
    print("Total datasets: 8 (4 uniform + 4 skewed)")
    print("=" * 60)


if __name__ == "__main__":
    main()