// Trade CN 策略：接收天勤TQ推送的L2实时数据
// 复制到Trade CN策略编辑器中使用

using System;
using System.Net;
using System.Text;
using System.IO;
using System.Threading;
using Newtonsoft.Json;

public class TqL2DataReceiver
{
    private HttpListener _httpListener;
    private readonly string _listenUrl = "http://127.0.0.1:5000/";
    private L2FullData _latestL2Data;
    private bool _isRunning = false;
    private Thread _listenThread;

    // 策略初始化：启动HTTP监听
    public void Init()
    {
        Print("启动天勤L2数据接收服务...");
        
        try
        {
            _httpListener = new HttpListener();
            _httpListener.Prefixes.Add(_listenUrl);
            _httpListener.Start();
            _isRunning = true;
            
            _listenThread = new Thread(ListenLoop);
            _listenThread.IsBackground = true;
            _listenThread.Start();
            
            Print($"监听已启动: {_listenUrl}");
        }
        catch (Exception ex)
        {
            Print($"启动失败: {ex.Message}");
        }
    }

    private void ListenLoop()
    {
        while (_isRunning)
        {
            try
            {
                var context = _httpListener.GetContext();
                ProcessRequest(context);
            }
            catch
            {
                // 忽略
            }
        }
    }

    private void ProcessRequest(HttpListenerContext context)
    {
        try
        {
            string path = context.Request.Url.AbsolutePath;
            
            if (path == "/receive_l2_data" && context.Request.HttpMethod == "POST")
            {
                using (StreamReader reader = new StreamReader(context.Request.InputStream, Encoding.UTF8))
                {
                    string json = reader.ReadToEnd();
                    _latestL2Data = JsonConvert.DeserializeObject<L2FullData>(json);
                }
                
                context.Response.StatusCode = 200;
                byte[] buffer = Encoding.UTF8.GetBytes("{\"status\":\"ok\"}");
                context.Response.ContentLength64 = buffer.Length;
                context.Response.OutputStream.Write(buffer, 0, buffer.Length);
            }
            else
            {
                context.Response.StatusCode = 404;
            }
            
            context.Response.Close();
        }
        catch (Exception ex)
        {
            Print($"处理请求异常: {ex.Message}");
        }
    }

    // 获取最新L2数据
    public L2FullData GetLatestData()
    {
        return _latestL2Data;
    }

    // 打印数据（可在OnBar中调用）
    public void PrintData()
    {
        if (_latestL2Data == null)
        {
            Print("暂无L2数据");
            return;
        }

        var d = _latestL2Data;
        Print($"=====【{d.code} {d.time}】=====");
        Print($"基础行情: 开={d.open:F2} 高={d.high:F2} 低={d.low:F2} 最新={d.latest_price:F2}");
        Print($"L2十档-买: 买1={d.bid1}({d.bid1_vol}) 买6={d.bid6}({d.bid6_vol})");
        Print($"L2十档-卖: 卖1={d.ask1}({d.ask1_vol}) 卖6={d.ask6}({d.ask6_vol})");
        
        if (d.latest_tick != null)
        {
            Print($"逐笔: 价格={d.latest_tick.price} 数量={d.latest_tick.volume} 方向={d.latest_tick.side}");
        }
    }

    // 策略退出
    public void Deinit()
    {
        _isRunning = false;
        _httpListener?.Stop();
        Print("L2数据接收服务已停止");
    }

    // ========== 数据模型 ==========
    public class L2FullData
    {
        public string code { get; set; }
        public string time { get; set; }
        public float latest_price { get; set; }
        public float open { get; set; }
        public float high { get; set; }
        public float low { get; set; }
        public long volume { get; set; }
        public float amount { get; set; }
        
        // 买盘十档
        public float bid1 { get; set; }
        public long bid1_vol { get; set; }
        public float bid2 { get; set; }
        public long bid2_vol { get; set; }
        public float bid3 { get; set; }
        public long bid3_vol { get; set; }
        public float bid4 { get; set; }
        public long bid4_vol { get; set; }
        public float bid5 { get; set; }
        public long bid5_vol { get; set; }
        public float bid6 { get; set; }
        public long bid6_vol { get; set; }
        public float bid7 { get; set; }
        public long bid7_vol { get; set; }
        public float bid8 { get; set; }
        public long bid8_vol { get; set; }
        public float bid9 { get; set; }
        public long bid9_vol { get; set; }
        public float bid10 { get; set; }
        public long bid10_vol { get; set; }
        
        // 卖盘十档
        public float ask1 { get; set; }
        public long ask1_vol { get; set; }
        public float ask2 { get; set; }
        public long ask2_vol { get; set; }
        public float ask3 { get; set; }
        public long ask3_vol { get; set; }
        public float ask4 { get; set; }
        public long ask4_vol { get; set; }
        public float ask5 { get; set; }
        public long ask5_vol { get; set; }
        public float ask6 { get; set; }
        public long ask6_vol { get; set; }
        public float ask7 { get; set; }
        public long ask7_vol { get; set; }
        public float ask8 { get; set; }
        public long ask8_vol { get; set; }
        public float ask9 { get; set; }
        public long ask9_vol { get; set; }
        public float ask10 { get; set; }
        public long ask10_vol { get; set; }
        
        // 逐笔数据
        public TickData latest_tick { get; set; }
    }

    public class TickData
    {
        public float price { get; set; }
        public long volume { get; set; }
        public string side { get; set; }
    }
}
