// Trade CN 策略代码
// 读取通达信导出的 L2 十档行情数据
using System;
using System.IO;
using System.Collections.Generic;

public class TdxL2Reader
{
    private static string DATA_PATH = @"D:\tdx_l2_data\";
    private static Dictionary<string, L2QuoteData> cache = new Dictionary<string, L2QuoteData>();
    
    // L2十档行情数据结构
    public class L2QuoteData
    {
        public string Code;
        public string Name;
        public DateTime UpdateTime;
        public double[] AskPrice = new double[10];   // 卖价 1-10
        public int[] AskVolume = new int[10];       // 卖量 1-10
        public double[] BidPrice = new double[10];   // 买价 1-10
        public int[] BidVolume = new int[10];        // 买量 1-10
    }
    
    // 读取L2十档行情 CSV 文件
    public static L2QuoteData ReadL2Quote(string code)
    {
        string filePath = Path.Combine(DATA_PATH, $"l2_quote_{code}.csv");
        
        if (!File.Exists(filePath))
            return null;
            
        try
        {
            var lines = File.ReadAllLines(filePath);
            if (lines.Length < 2)
                return null;
                
            var data = new L2QuoteData { Code = code };
            
            // 解析CSV（根据实际格式调整）
            var headers = lines[0].Split(',');
            var values = lines[lines.Length - 1].Split(',');
            
            // 假设格式：时间,卖1价,卖1量,卖2价,卖2量,...,买1价,买1量,...
            for (int i = 0; i < headers.Length && i < values.Length; i++)
            {
                string h = headers[i].Trim();
                string v = values[i].Trim();
                
                if (h.Contains("卖") && h.Contains("价"))
                {
                    int idx = int.Parse(h.Replace("卖","").Replace("价","")) - 1;
                    if (idx >= 0 && idx < 10)
                        double.TryParse(v, out data.AskPrice[idx]);
                }
                else if (h.Contains("卖") && h.Contains("量"))
                {
                    int idx = int.Parse(h.Replace("卖","").Replace("量","")) - 1;
                    if (idx >= 0 && idx < 10)
                        int.TryParse(v, out data.AskVolume[idx]);
                }
                else if (h.Contains("买") && h.Contains("价"))
                {
                    int idx = int.Parse(h.Replace("买","").Replace("价","")) - 1;
                    if (idx >= 0 && idx < 10)
                        double.TryParse(v, out data.BidPrice[idx]);
                }
                else if (h.Contains("买") && h.Contains("量"))
                {
                    int idx = int.Parse(h.Replace("买","").Replace("量","")) - 1;
                    if (idx >= 0 && idx < 10)
                        int.TryParse(v, out data.BidVolume[idx]);
                }
            }
            
            cache[code] = data;
            return data;
        }
        catch (Exception e)
        {
            Console.WriteLine($"读取L2数据失败: {e.Message}");
            return null;
        }
    }
    
    // 获取买一价和卖一价
    public static void GetBestBidAsk(string code, out double bidPrice, out double askPrice)
    {
        bidPrice = 0;
        askPrice = 0;
        
        var data = ReadL2Quote(code);
        if (data != null)
        {
            bidPrice = data.BidPrice[0];  // 买一价
            askPrice = data.AskPrice[0];  // 卖一价
        }
    }
    
    // 主策略入口
    public void OnBarClose()
    {
        string code = "000001";
        double bid, ask;
        GetBestBidAsk(code, out bid, out ask);
        
        if (bid > 0 && ask > 0)
        {
            double spread = ask - bid;
            double midPrice = (bid + ask) / 2;
            
            // 输出到日志
            Console.WriteLine($"[{code}] 买一:{bid:F2} 卖一:{ask:F2} 中间价:{midPrice:F2} 价差:{spread:F2}");
        }
    }
}
