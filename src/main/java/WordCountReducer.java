import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

import java.io.IOException;

/**
 * WordCount Reducer
 * 对所有Map/Combiner的输出进行最终聚合
 * 输入: <word, [count1, count2, ...]>
 * 输出: <word, total_count>
 */
public class WordCountReducer extends Reducer<Text, IntWritable, Text, IntWritable> {
    
    private IntWritable result = new IntWritable();
    
    @Override
    protected void reduce(Text key, Iterable<IntWritable> values, Context context) 
            throws IOException, InterruptedException {
        
        int sum = 0;
        
        // 对所有value求和得到最终结果
        for (IntWritable val : values) {
            sum += val.get();
        }
        
        result.set(sum);
        
        // 输出最终统计结果
        context.write(key, result);
    }
}