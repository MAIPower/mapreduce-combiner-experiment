import org.apache.hadoop.conf.Configuration;
import org.apache.hadoop.fs.FileSystem;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.io.IntWritable;
import org.apache.hadoop.io.Text;
import org.apache.hadoop.mapreduce.Job;
import org.apache.hadoop.mapreduce.lib.input.FileInputFormat;
import org.apache.hadoop.mapreduce.lib.output.FileOutputFormat;

public class WordCountDriver {
    public static void main(String[] args) throws Exception {
        if (args.length < 3) {
            System.err.println("Usage: WordCountDriver <input> <output> <useCombiner:true|false>");
            System.exit(1);
        }

        String input = args[0];
        String output = args[1];
        boolean useCombiner = Boolean.parseBoolean(args[2]);

        Configuration conf = new Configuration();
        Path inputPath = new Path(input);
        Path outputPath = new Path(output);

        System.out.println("=== WordCount Job Configuration ===");
        System.out.println("Input Path: " + inputPath);
        System.out.println("Output Path: " + outputPath);
        System.out.println("Use Combiner: " + useCombiner);
        System.out.println("===================================");

        // 删除已存在的输出路径
        FileSystem fs = FileSystem.get(conf);
        if (fs.exists(outputPath)) {
            System.out.println("⚠️ 输出路径已存在，自动删除: " + outputPath);
            fs.delete(outputPath, true);
        }

        // 配置 Job
        Job job = Job.getInstance(conf, "Word Count");
        job.setJarByClass(WordCountDriver.class);
        job.setMapperClass(WordCountMapper.class);
        job.setReducerClass(WordCountReducer.class);

        // 使用 Combiner
        if (useCombiner) {
            job.setCombinerClass(WordCountCombiner.class);
            System.out.println(">>> Using Combiner <<<");
        } else {
            System.out.println(">>> NOT Using Combiner <<<");
        }

        job.setOutputKeyClass(Text.class);
        job.setOutputValueClass(IntWritable.class);

        FileInputFormat.addInputPath(job, inputPath);
        FileOutputFormat.setOutputPath(job, outputPath);

        // 提交任务
        System.exit(job.waitForCompletion(true) ? 0 : 1);
    }
}
