// Trade CN 策略：从 HTTP API 获取通达信行情数据
// 复制到 Trade CN 策略编辑器中使用

using System;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;

public class TdxDataReceiver
{
    private readonly string _serverUrl = "http://127.0.0.1:5000";
    private HttpClient _httpClient;
    private TdxQuoteData _latestData;
    private Timer _timer;
    private bool _isRunning = false;

    // 行情数据结构
    public class TdxQuoteData
    {
        public string code { get; set; }
        public QuoteData quote { get; set; }
    }

    public class QuoteData
    {
        public string name { get; set; }
        public double price { get; set; }
        public double open { get; set; }
        public double high { get; set; }
        public double low { get; set; }
        public long vol { get; set; }
        public double amount { get; set; }
        public double change { get; set; }
        public double change_pct { get; set; }
        public string update_time { get; set; }
    }

    // 初始化
    public void Init()
    {
        Print("初始化通达信数据接收服务...");
        
        _httpClient = new HttpClient();
        _httpClient.Timeout = TimeSpan.FromSeconds(5);
        
        // 启动定时器，每秒获取一次数据
        _timer = new Timer(FetchData, null, 0, 1000);
        _isRunning = true;
        
        Print($"服务已启动: {_serverUrl}");
    }

    // 获取数据
    private async void FetchData(object state)
    {
        if (!_isRunning) return;

        try
        {
            string code = "000001";  // 默认查询平安银行
            string url = $"{_serverUrl}/api/quote_simple/{code}";
            
            var response = await _httpClient.GetAsync(url);
            if (response.IsSuccessStatusCode)
            {
                var json = await response.Content.ReadAsStringAsync();
                _latestData = Newtonsoft.Json.JsonConvert.DeserializeObject<TdxQuoteData>(json);
            }
        }
        catch (Exception ex)
        {
            // 忽略错误
        }
    }

    // 打印数据（在 OnBar 中调用）
    public void PrintData()
    {
        if (_latestData?.quote == null)
        {
            Print("等待数据...");
            return;
        }

        var q = _latestData.quote;
        Print($"=====【{_latestData.code}】=====");
        Print($"时间: {q.update_time}");
        Print($"行情: 开={q.open:F2} 高={q.high:F2} 低={q.low:F2} 最新={q.price:F2}");
        Print($"涨跌: {q.change:F2} ({q.change_pct:F2}%)");
        Print($"成交量: {q.vol:N0} 成交额: {q.amount:N0}");
    }

    // 获取最新价格
    public double GetPrice()
    {
        return _latestData?.quote?.price ?? 0;
    }

    // 获取买一价
    public double GetBidPrice()
    {
        return _latestData?.quote?.price ?? 0;  // 普通行情只有最新价
    }

    // 获取卖一价
    public double GetAskPrice()
    {
        return _latestData?.quote?.price ?? 0;
    }

    // 停止服务
    public void Deinit()
    {
        _isRunning = false;
        _timer?.Dispose();
        _httpClient?.Dispose();
        Print("通达信数据接收服务已停止");
    }
}
