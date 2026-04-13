# Bug List

## 2026-04-10

【2026-04-10】共享内存hash碰撞导致客户端读取失败 | 实现线性探测开放寻址法，索引存储股票代码(10字节)+active_buffer(4字节)，线性探测找空槽 | 已测试通过 | 错误归因：crc32碰撞（如300374.SZ/000593.SZ/301031.SZ都hash到槽618）

【2026-04-10】飞书预警重复发送（服务器崩溃重启循环） | 增加5分钟间隔限制，_alert_interval=300，_last_alert_time记录上次发送时间 | 已提交 | 错误归因：_alert_sent标志在服务器重启后会重置，导致重复发送

【2026-04-13】健康检查使用read_quote有缓存，服务器卡住时误判正常 | 新增read_quote_raw方法不使用缓存，健康检查使用该方法 | 已提交 | 错误归因：read_quote返回本地缓存数据掩盖了服务器实际停止工作的事实

---

## 2026-04-07

【2026-04-07】tdx_server_launcher进程自检逻辑误判客户端 | 修改进程检测条件：`'tdx_server_launcher' in cmdline and 'ddyj_single_file' not in cmdline` | 已修复并部署 | 错误归因：进程检测使用了OR逻辑，把客户端进程误认为TQ策略进程

---

## 2026-04-03

【2026-04-03】共享内存hash碰撞 | 使用zlib.crc32替代Python hash()，统一使用%MAX_STOCKS，MAX_STOCKS从400扩大到1000 | 已修复 | 错误归因：Python hash()跨进程随机种子不同，索引和数据槽位计算不一致

【2026-04-03】股票名称显示异常 | 使用TQ的get_stock_info获取中文名称 | 已修复 | 错误归因：code2name.ini缺少部分股票名称

【2026-04-03】TQ返回last_price=None | 优先使用Now字段作为当前价 | 已修复 | 错误归因：get_market_snapshot返回last_price=None

【2026-04-03】服务器无法感知自身异常 | 写入后立即读取验证，连续3次异常发送飞书报警 | 已修复 | 错误归因：服务器无自检机制

【2026-04-03】客户端从错误路径加载模块 | 客户端sys.path改为指向生产环境路径 | 已修复 | 错误归因：sys.path指向开发环境而非生产环境

【2026-04-03】Windows Python mmap跨进程失效 | 使用Windows API CreateFileMappingW/MapViewOfFile，Global前缀 | 已修复 | 错误归因：Python mmap在Windows上无法跨进程共享数据

---

## 2026-03-24

【2026-03-24】fetch_quote使用不存在的方法 | 使用正确的get_security_quotes方法替代不存在的get_market_snapshot | 已修复 | 错误归因：未验证API方法是否存在

【2026-03-24】获取全市场股票数量失控 | 限制股票数量，从板块数据过滤 | 已修复 | 错误归因：get_security_list返回废弃数据，未做限制

【2026-03-24】数据采集线程阻塞 | 监控股票应有合理上限（如5000只） | 已修复 | 错误归因：100000只股票导致创建100000个线程

---

## 2026-03-23

【2026-03-23】TQ连接失败 | 移除tqcenter，直接使用pytdx连接124.71.187.122:7709 | 已修复 | 错误归因：tqcenter初始化失败后可能占用了资源

【2026-03-23】get_security_list只获取5页（5000只） | 改为动态判断if len(data) < 100: break | 已修复 | 错误归因：硬编码for page in range(5)限制
