import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Reducer;

import java.io.IOException;

/**
 * WordCount Combiner
 * 在Map端进行局部聚合，减少Shuffle数据量
 * 输入: <word, [1,1,1,...]>
 * 输出: <word, count>
 */
public class WordCountCombiner extends Reducer<Text, IntWritable, Text, IntWritable> {
    
    private IntWritable result = new IntWritable();
    
    @Override
    protected void reduce(Text key, Iterable<IntWritable> values, Context context) 
            throws IOException, InterruptedException {
        
        int sum = 0;
        
        // 对同一个key的所有value求和
        for (IntWritable val : values) {
            sum += val.get();
        }
        
        result.set(sum);
        
        // 输出局部聚合结果
        context.write(key, result);
    }
}