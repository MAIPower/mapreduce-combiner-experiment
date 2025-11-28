import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.LongWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Mapper;

import java.io.IOException;

/**
 * WordCount Mapper
 * 输入: 文本行
 * 输出: <word, 1>
 */
public class WordCountMapper extends Mapper<LongWritable, Text, Text, IntWritable> {
    
    private final static IntWritable one = new IntWritable(1);
    private Text word = new Text();
    
    @Override
    protected void map(LongWritable key, Text value, Context context) 
            throws IOException, InterruptedException {
        
        // 将每行文本分割成单词
        String line = value.toString();
        String[] words = line.split("\\s+");
        
        // 输出每个单词及计数1
        for (String w : words) {
            if (w.length() > 0) {
                word.set(w.toLowerCase());
                context.write(word, one);
            }
        }
    }
}