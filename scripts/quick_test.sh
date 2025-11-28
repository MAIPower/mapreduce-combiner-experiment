#!/bin/bash
###############################################################################
# MapReduce WordCount 快速测试脚本
###############################################################################

set -e  # 遇到错误立即退出

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${GREEN}======================================"
echo "MapReduce Combiner 快速测试"
echo "======================================${NC}"

# 1. 检查环境
echo -e "\n${YELLOW}[1/8] 检查环境...${NC}"
for cmd in java mvn hadoop; do
    if ! command -v $cmd &> /dev/null; then
        echo -e "${RED}错误: 未找到 $cmd，请先安装并配置环境${NC}"
        exit 1
    fi
done
echo -e "${GREEN}✓ 环境检查通过${NC}"

# 2. 生成测试数据
echo -e "\n${YELLOW}[2/8] 生成测试数据...${NC}"
python3 - <<'EOF'
import random

def generate_test_data(filename, num_words, vocab_size, skewed=False):
    vocabulary = [f"word{i}" for i in range(vocab_size)]
    if skewed:
        weights = [1.0 / ((i + 1) ** 1.5) for i in range(vocab_size)]
        total = sum(weights)
        weights = [w/total for w in weights]
    else:
        weights = None
    with open(filename, 'w') as f:
        for _ in range(num_words // 10):
            if skewed:
                words = random.choices(vocabulary, weights=weights, k=10)
            else:
                words = random.choices(vocabulary, k=10)
            f.write(' '.join(words) + '\n')
    print(f"✓ 生成: {filename}")

generate_test_data('test_uniform.txt', 10000, 500, skewed=False)
generate_test_data('test_skewed.txt', 10000, 500, skewed=True)
EOF
echo -e "${GREEN}✓ 测试数据生成完成${NC}"

# 3. 编译项目
echo -e "\n${YELLOW}[3/8] 编译项目...${NC}"
if [ ! -f "pom.xml" ]; then
    echo -e "${RED}错误: 未找到 pom.xml，请在项目根目录运行脚本${NC}"
    exit 1
fi
mvn clean package -q
echo -e "${GREEN}✓ 编译成功${NC}"

# 4. 检查 HDFS
echo -e "\n${YELLOW}[4/8] 检查 HDFS 连接...${NC}"
hdfs dfs -test -d / 2>/dev/null || { 
    echo -e "${RED}错误: 无法连接到 HDFS，请启动 Hadoop${NC}"; exit 1
}
echo -e "${GREEN}✓ HDFS 连接正常${NC}"

# 5. 上传数据到 HDFS
echo -e "\n${YELLOW}[5/8] 上传数据到 HDFS...${NC}"
hdfs dfs -mkdir -p /tmp/combiner_test/input
hdfs dfs -put -f test_uniform.txt /tmp/combiner_test/input/
hdfs dfs -put -f test_skewed.txt /tmp/combiner_test/input/
echo -e "${GREEN}✓ 数据上传完成${NC}"

# 6. 清理旧输出
echo -e "\n${YELLOW}[6/8] 清理旧输出...${NC}"
hdfs dfs -rm -r /tmp/combiner_test/output_no_combiner 2>/dev/null || true
hdfs dfs -rm -r /tmp/combiner_test/output_with_combiner 2>/dev/null || true
echo -e "${GREEN}✓ 清理完成${NC}"

# 7. 运行 MapReduce 测试
run_job() {
    local input=$1
    local output=$2
    local combiner=$3
    local log_file=$4

    echo -e "\n${YELLOW}运行 Job: input=${input}, output=${output}, combiner=${combiner}${NC}"
    # 【重要】明确指定正确的 JAR 文件，避免通配符 * 导致的问题
    local runnable_jar="target/mapreduce-combiner-experiment-1.0-SNAPSHOT.jar"

    if [ ! -f "$runnable_jar" ]; then
        echo -e "${RED}错误：找不到指定的 JAR: $runnable_jar${NC}"
        echo "请检查文件名是否与 target/ 目录中的一致"
        exit 1
    fi
    
    echo -e "使用 JAR: $runnable_jar"
    
    # 【重要】这里是修改后的命令
    # 既然 JAR 已经是可执行的 (有 Main-Class)，我们不需要在命令行指定主类
    hadoop jar "$runnable_jar" \
        "$input" "$output" "$combiner" > "$log_file" 2>&1

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Job 完成: $output${NC}"
    else
        echo -e "${RED}✗ Job 失败: $output${NC}"
        echo "查看日志: cat $log_file"
        exit 1
    fi
}

# 无 Combiner
run_job /tmp/combiner_test/input/test_skewed.txt /tmp/combiner_test/output_no_combiner false test_no_combiner.log

# 有 Combiner
run_job /tmp/combiner_test/input/test_skewed.txt /tmp/combiner_test/output_with_combiner true test_with_combiner.log

# 8. 对比结果
echo -e "\n${YELLOW}[8/8] 对比结果...${NC}"
hdfs dfs -cat /tmp/combiner_test/output_no_combiner/part-r-* | sort > no_combiner.txt
hdfs dfs -cat /tmp/combiner_test/output_with_combiner/part-r-* | sort > with_combiner.txt

diff no_combiner.txt with_combiner.txt && echo -e "${GREEN}✓ 两次运行结果一致${NC}" || echo -e "${RED}✗ 两次结果不一致${NC}"
