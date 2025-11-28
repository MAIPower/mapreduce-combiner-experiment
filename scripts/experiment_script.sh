#!/bin/bash

###############################################################################
# MapReduce Combiner实验脚本
# 功能：自动运行使用/不使用Combiner的实验并收集性能指标
###############################################################################

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 实验配置
HADOOP_HOME="/usr/local/hadoop"  # 修改为你的Hadoop路径
HDFS_INPUT="/user/experiment/input"
HDFS_OUTPUT="/user/experiment/output"
# JAR 文件
JAR_FILE=$(ls target/mapreduce-combiner-experiment-*.jar 2>/dev/null | grep -v 'original-' | head -n1)
if [ ! -f "${JAR_FILE}" ]; then
    echo -e "${RED}错误: JAR 文件不存在: ${JAR_FILE}${NC}"
    exit 1
fi
echo "使用 JAR 文件: ${JAR_FILE}"

RESULT_DIR="experiment_results"

# 创建结果目录
mkdir -p ${RESULT_DIR}

# 数据集列表
datasets=(
    "data_small_uniform.txt"
    "data_small_skewed.txt"
    "data_medium_uniform.txt"
    "data_medium_skewed.txt"
    "data_large_uniform.txt"
    "data_large_skewed.txt"
    "data_highly_uniform.txt"
    "data_highly_skewed.txt"
)

###############################################################################
# 函数：运行单次实验
###############################################################################
run_experiment() {
    local dataset=$1
    local use_combiner=$2
    local run_id=$3
    
    # 构建实验名称
    local combiner_flag=""
    if [ "$use_combiner" = "true" ]; then
        combiner_flag="with_combiner"
    else
        combiner_flag="without_combiner"
    fi
    
    local exp_name="${dataset%.txt}_${combiner_flag}_run${run_id}"
    local output_dir="${HDFS_OUTPUT}/${exp_name}"
    local log_file="${RESULT_DIR}/${exp_name}.log"
    
    echo -e "${YELLOW}Running: ${exp_name}${NC}"
    
    # 清理旧的输出目录
    ${HADOOP_HOME}/bin/hdfs dfs -rm -r ${output_dir} 2>/dev/null
    
    # 运行MapReduce作业
    ${HADOOP_HOME}/bin/hadoop jar ${JAR_FILE}  \
        ${HDFS_INPUT}/${dataset} \
        ${output_dir} \
        ${use_combiner} \
        2>&1 | tee ${log_file}
    
    # 检查执行状态
    if [ ${PIPESTATUS[0]} -eq 0 ]; then
        echo -e "${GREEN}✓ Completed: ${exp_name}${NC}"
        return 0
    else
        echo -e "${RED}✗ Failed: ${exp_name}${NC}"
        return 1
    fi
}

###############################################################################
# 函数：解析日志并提取关键指标
###############################################################################
extract_metrics() {
    local log_file=$1
    local output_file=$2
    
    echo "Experiment,Dataset,UseCombiner,TotalTime,MapOutputRecords,MapOutputBytes,CombinerInputRecords,CombinerOutputRecords,ReductionRate,ReduceInputRecords,ShuffleBytes" > ${output_file}
    
    for log in ${RESULT_DIR}/*.log; do
        local exp_name=$(basename ${log} .log)
        
        # 提取数据集名称
        local dataset=$(echo ${exp_name} | sed 's/_with_combiner.*//; s/_without_combiner.*//')
        
        # 是否使用Combiner
        local use_combiner="false"
        if [[ ${exp_name} == *"with_combiner"* ]]; then
            use_combiner="true"
        fi
        
        # 提取指标
        local total_time=$(grep "Total Time:" ${log} | awk '{print $3}')
        local map_output_records=$(grep "Map Output Records:" ${log} | awk '{print $4}')
        local map_output_bytes=$(grep "Map Output Bytes:" ${log} | awk '{print $4}')
        local combiner_input=$(grep "Combiner Input Records:" ${log} | awk '{print $4}')
        local combiner_output=$(grep "Combiner Output Records:" ${log} | awk '{print $4}')
        local reduction_rate=$(grep "Combiner Reduction Rate:" ${log} | awk '{print $4}' | sed 's/%//')
        local reduce_input=$(grep "Reduce Input Records:" ${log} | awk '{print $4}')
        local shuffle_bytes=$(grep "Shuffle Bytes:" ${log} | awk '{print $3}')
        
        # 处理未使用Combiner的情况
        [ -z "$combiner_input" ] && combiner_input="N/A"
        [ -z "$combiner_output" ] && combiner_output="N/A"
        [ -z "$reduction_rate" ] && reduction_rate="N/A"
        
        # 写入CSV
        echo "${exp_name},${dataset},${use_combiner},${total_time},${map_output_records},${map_output_bytes},${combiner_input},${combiner_output},${reduction_rate},${reduce_input},${shuffle_bytes}" >> ${output_file}
    done
    
    echo -e "${GREEN}Metrics extracted to: ${output_file}${NC}"
}

###############################################################################
# 主实验流程
###############################################################################
main() {
    echo "=========================================="
    echo "MapReduce Combiner Performance Experiment"
    echo "=========================================="
    
     # 1. 上传数据到HDFS
    echo -e "\n${YELLOW}[Step 1] Uploading datasets to HDFS...${NC}"
    ${HADOOP_HOME}/bin/hdfs dfs -mkdir -p ${HDFS_INPUT}
    
    echo "准备上传 ${#datasets[@]} 个数据集..."
    
    for dataset in "${datasets[@]}"; do
        if [ -f "${dataset}" ]; then
            echo -e "${GREEN}正在上传: ${dataset}${NC}"
            ${HADOOP_HOME}/bin/hdfs dfs -put -f ${dataset} ${HDFS_INPUT}/
            if [ $? -eq 0 ]; then
                echo -e "${GREEN}✓ Uploaded: ${dataset}${NC}"
            else
                echo -e "${RED}✗ Failed to upload: ${dataset}${NC}"
            fi
        else
            echo -e "${RED}Warning: ${dataset} not found, skipping...${NC}"
        fi
    done
    
    # 验证上传
    echo -e "\n${YELLOW}验证HDFS中的文件:${NC}"
    ${HADOOP_HOME}/bin/hdfs dfs -ls ${HDFS_INPUT}/
    
    # 2. 运行实验（每个配置运行3次取平均）
    echo -e "\n${YELLOW}[Step 2] Running experiments...${NC}"
    echo "总共需要运行: $((${#datasets[@]} * 6)) 次实验"
    
    local completed=0
    local total=$((${#datasets[@]} * 6))
    
    for dataset in "${datasets[@]}"; do
        # 检查数据集是否存在
        if [ ! -f "${dataset}" ]; then
            echo -e "${RED}Skipping ${dataset} (file not found)${NC}"
            continue
        fi
        
        echo -e "\n${GREEN}========================================${NC}"
        echo -e "${GREEN}Dataset: ${dataset}${NC}"
        echo -e "${GREEN}========================================${NC}"
        
        # 运行3次：不使用Combiner
        echo -e "${YELLOW}不使用Combiner (3次运行)${NC}"
        for run in {1..3}; do
            completed=$((completed + 1))
            echo -e "${YELLOW}Progress: ${completed}/${total}${NC}"
            run_experiment ${dataset} "false" ${run}
            sleep 5  # 间隔5秒
        done
        
        # 运行3次：使用Combiner
        echo -e "${YELLOW}使用Combiner (3次运行)${NC}"
        for run in {1..3}; do
            completed=$((completed + 1))
            echo -e "${YELLOW}Progress: ${completed}/${total}${NC}"
            run_experiment ${dataset} "true" ${run}
            sleep 5
        done
    done
    
    # 3. 使用Python脚本提取指标
    echo -e "\n${YELLOW}[Step 3] Extracting metrics...${NC}"
    if [ -f "scripts/extract_results.py" ]; then
        python3 scripts/extract_results.py
    else
        echo -e "${RED}Warning: scripts/extract_results.py not found${NC}"
        echo "请手动运行: python3 scripts/extract_results.py"
    fi
    
    # 4. 生成可视化报告
    echo -e "\n${YELLOW}[Step 4] Generating visualizations...${NC}"
    if [ -f "scripts/analysis_notebook.py" ]; then
        python3 scripts/analysis_notebook.py
    else
        echo -e "${RED}Warning: scripts/analysis_notebook.py not found${NC}"
        echo "请手动运行: python3 scripts/analysis_notebook.py"
    fi
    
    echo -e "\n${GREEN}=========================================="
    echo "✓ Experiment Completed!"
    echo "=========================================="
    echo "Results saved in: ${RESULT_DIR}/"
    echo "  - Log files: ${RESULT_DIR}/*.log"
    echo "  - Metrics: ${RESULT_DIR}/metrics_summary.csv"
    echo "  - Improvements: ${RESULT_DIR}/performance_improvements.csv"
    echo "  - Charts: ${RESULT_DIR}/*.png"
    echo "==========================================${NC}"
}

# 执行主流程
main