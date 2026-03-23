# DXMS 短线择时预警系统 - 数据获取模块
import os
import struct
import time
import threading

class BlockReader:
    BLOCK_NAME_MAP = {
        '短线备选池': 'DXBXC',
        '前高异动': 'QGYD',
        '放量回调': 'FLHD',
        '历史天量': 'LSTL',
        '天量预警': 'TLYJ',
    }
    
    def __init__(self, tdx_dir):
        self.tdx_dir = tdx_dir
        self.block_dir = os.path.join(tdx_dir, "blocknew")
        self.lastsync_dir = os.path.join(self.block_dir, "LastSync")
        self._block_cache = {}
        self._scan_blocks()

    def _scan_blocks(self):
        if not os.path.exists(self.block_dir):
            return
        for f in os.listdir(self.block_dir):
            if f.endswith('.blk'):
                self._block_cache[f] = os.path.join(self.block_dir, f)
        if os.path.exists(self.lastsync_dir):
            for f in os.listdir(self.lastsync_dir):
                if f.endswith('.blk'):
                    ls_path = os.path.join(self.lastsync_dir, f)
                    if f in self._block_cache:
                        main_path = self._block_cache[f]
                        main_size = os.path.getsize(main_path) if os.path.exists(main_path) else 0
                        ls_size = os.path.getsize(ls_path)
                        if ls_size > main_size > 0:
                            self._block_cache[f] = ls_path
                    else:
                        self._block_cache[f] = ls_path

    def _find_block_file(self, block_name):
        original_name = block_name.strip()
        block_name = original_name.lower()
        if original_name in self.BLOCK_NAME_MAP:
            mapped_name = self.BLOCK_NAME_MAP[original_name]
            if mapped_name + '.blk' in self._block_cache:
                return self._block_cache[mapped_name + '.blk']
        if block_name + '.blk' in self._block_cache:
            return self._block_cache[block_name + '.blk']
        for fname in self._block_cache:
            fname_lower = fname.lower()
            if block_name in fname_lower and fname_lower.endswith('.blk'):
                return self._block_cache[fname]
        return None

    def read_block_stocks(self, block_name):
        stocks = []
        block_name = block_name.strip()
        if not block_name:
            return stocks
        blk_path = self._find_block_file(block_name)
        if not blk_path:
            return stocks
        try:
            with open(blk_path, 'r', encoding='gbk', errors='ignore') as f:
                content = f.read()
            codes = []
            if '\n' in content:
                codes = [line.strip().replace('\r', '').replace('\n', '') for line in content.split('\n') if line.strip().replace('\r', '').replace('\n', '')]
            elif ',' in content:
                codes = [c.strip() for c in content.split(',') if c.strip()]
            else:
                codes = [content.strip()]
            for code in codes:
                if not code or len(code) < 6:
                    continue
                if len(code) == 7:
                    stock_code = code[:6]
                    market_flag = code[6]
                    if market_flag == '0':
                        market = 'SZ'
                    elif market_flag == '1':
                        market = 'SH'
                    elif market_flag == '3':
                        market = 'SZ'
                    elif market_flag == '4':
                        market = 'BJ'
                    elif market_flag == '5':
                        market = 'BJ'
                    elif market_flag == '6':
                        market = 'SH'
                    elif market_flag == '7':
                        market = 'SZ'
                    elif market_flag == '8':
                        market = 'BJ'
                    elif market_flag == '9':
                        market = 'SH'
                    else:
                        market = 'SZ'
                else:
                    stock_code = code[:6]
                    if stock_code.startswith('6'):
                        market = 'SH'
                    elif stock_code.startswith('0') or stock_code.startswith('3'):
                        market = 'SZ'
                    elif stock_code.startswith('8') or stock_code.startswith('4'):
                        market = 'BJ'
                    else:
                        market = 'SZ'
                full_code = f"{stock_code}.{market}"
                if full_code not in stocks:
                    stocks.append(full_code)
        except Exception as e:
            print(f"读取板块文件失败 {block_name}: {e}")
        return stocks

    def read_zxg(self):
        return self.read_block_stocks('ZXG')

    def read_cc(self):
        return self.read_block_stocks('CC')

    def read_multiple_sectors(self, sector_list):
        all_stocks = set()
        for sector in sector_list:
            if 'and' in sector.lower():
                parts = [p.strip() for p in sector.split('and')]
                if len(parts) >= 2:
                    set_result = None
                    for part in parts:
                        part_stocks = set(self.read_block_stocks(part))
                        if set_result is None:
                            set_result = part_stocks
                        else:
                            set_result &= part_stocks
                    if set_result:
                        all_stocks.update(set_result)
            else:
                sector_stocks = self.read_block_stocks(sector)
                all_stocks.update(sector_stocks)
        return list(all_stocks)


class TDXDayFileReader:
    DAY_FILE_HEADER_SIZE = 28

    def __init__(self, tdx_dir):
        self.tdx_dir = tdx_dir

    def _get_day_file_path(self, market, code):
        market_map = {'SH': 'sh', 'SZ': 'sz', 'BJ': 'bj'}
        m = market_map.get(market.upper(), 'sz')
        return os.path.join(self.tdx_dir, 'vipdoc', m, 'lday', f'{code}.day')

    def read_day_data(self, market, code, count=None):
        day_file = self._get_day_file_path(market, code)
        if not os.path.exists(day_file):
            return []
        records = []
        try:
            with open(day_file, 'rb') as f:
                while True:
                    header = f.read(self.DAY_FILE_HEADER_SIZE)
                    if not header or len(header) < self.DAY_FILE_HEADER_SIZE:
                        break
                    try:
                        date, open_price, high, low, close, amount, volume = struct.unpack('<Ifffffi', header)
                    except:
                        break
                    if count and len(records) >= count:
                        break
                    records.append({'date': date, 'open': open_price, 'high': high, 'low': low, 'close': close, 'amount': amount, 'volume': volume})
        except Exception as e:
            print(f"读取日线数据失败 {market} {code}: {e}")
        return records

    def read_latest_days(self, market, code, days=60):
        return self.read_day_data(market, code, count=days)


class StockStaticDataCache:
    def __init__(self, tdx_dir):
        self.tdx_dir = tdx_dir
        self.day_reader = TDXDayFileReader(tdx_dir)
        self.cache = {}
        self.cache_time = 0
        self.cache_lock = threading.Lock()
        self.cache_duration = 300

    def get_stock_history(self, code, days=60):
        if '.' not in code:
            return []
        market, stock_code = code.split('.')
        return self.day_reader.read_latest_days(market, stock_code, days)

    def get_static_data(self, code):
        with self.cache_lock:
            now = time.time()
            if code in self.cache:
                data, timestamp = self.cache[code]
                if now - timestamp < self.cache_duration:
                    return data
            history = self.get_stock_history(code, 60)
            if not history:
                return None
            static_data = self._calculate_static_data(code, history)
            self.cache[code] = (static_data, now)
            return static_data

    def _calculate_static_data(self, code, history):
        if not history:
            return None
        latest = history[-1]
        yesterday = history[-2] if len(history) >= 2 else None
        close_prices = [h['close'] for h in history]
        volumes = [h['volume'] for h in history]
        amounts = [h['amount'] for h in history]
        result = {
            'code': code, 'latest_close': latest['close'], 'latest_high': latest['high'],
            'latest_low': latest['low'], 'latest_volume': latest['volume'],
            'latest_amount': latest['amount'], 'history': history,
            'close_prices': close_prices, 'volumes': volumes, 'amounts': amounts,
        }
        if yesterday:
            result['yesterday_close'] = yesterday['close']
            result['yesterday_volume'] = yesterday['volume']
            result['yesterday_amount'] = yesterday['amount']
        else:
            result['yesterday_close'] = latest['close']
            result['yesterday_volume'] = latest['volume']
            result['yesterday_amount'] = latest['amount']
        if len(history) >= 3:
            result['前3日横盘平台最低价'] = min([h['low'] for h in history[-3:]])
        else:
            result['前3日横盘平台最低价'] = min(close_prices)
        if len(history) >= 5:
            result['5日平均换手率'] = sum([(h['amount'] / h['close']) if h['close'] > 0 else 0 for h in history[-5:]]) / 5
            result['5日平均量'] = sum(volumes[-5:]) / 5
        else:
            result['5日平均换手率'] = (latest['amount'] / latest['close']) if latest['close'] > 0 else 0
            result['5日平均量'] = sum(volumes) / len(volumes) if volumes else 0
        if len(history) >= 20:
            result['20日最高价'] = max([h['high'] for h in history[-20:]])
            result['MA5'] = sum(close_prices[-5:]) / 5
            result['MA10'] = sum(close_prices[-10:]) / 10
            result['MA20'] = sum(close_prices[-20:]) / 20
            result['均线多头'] = result['MA5'] > result['MA10'] > result['MA20']
        else:
            result['20日最高价'] = max(close_prices)
            result['MA5'] = close_prices[-1] if close_prices else 0
            result['MA10'] = sum(close_prices) / len(close_prices) if close_prices else 0
            result['MA20'] = sum(close_prices) / len(close_prices) if close_prices else 0
            result['均线多头'] = False
        result['近60日累计涨幅'] = ((close_prices[-1] / close_prices[0]) - 1) * 100 if len(close_prices) >= 2 and close_prices[0] > 0 else 0
        result['连板天数'] = self._calculate_lianban_days(history)
        result['近3日涨停次数'] = self._calculate_zt_count(history, 3)
        return result

    def _calculate_lianban_days(self, history):
        if not history:
            return 0
        lianban = 0
        for h in reversed(history):
            pre_close = h['close'] / 1.1 if h['close'] > 0 else 0
            if h['close'] >= pre_close * 1.096:
                lianban += 1
            else:
                break
        return lianban

    def _calculate_zt_count(self, history, days):
        if not history or len(history) < days:
            return 0
        count = 0
        for h in history[-days:]:
            pre_close = h['close'] / 1.1 if h['close'] > 0 else 0
            if h['close'] >= pre_close * 1.096:
                count += 1
        return count

    def refresh_cache(self):
        with self.cache_lock:
            self.cache = {}


class DataProvider:
    def __init__(self, tdx_dir):
        self.tdx_dir = tdx_dir
        self.block_reader = BlockReader(tdx_dir)
        self.static_cache = StockStaticDataCache(tdx_dir)

    def get_monitor_stocks(self, sectors):
        stocks = self.block_reader.read_multiple_sectors(sectors)
        return stocks

    def validate_realtime_data(self, data, logger=None):
        if not data:
            return False, "数据为空"
        
        required_fields = ['code', 'last_price', 'pre_close', 'volume']
        for field in required_fields:
            if field not in data or data[field] is None:
                return False, f"缺少必填字段: {field}"
        
        if data.get('last_price', 0) <= 0:
            return False, "价格不能为负或零"
        
        if data.get('pre_close', 0) <= 0:
            return False, "昨收价不能为负或零"
        
        if data.get('volume', 0) < 0:
            return False, "成交量不能为负"
        
        if data.get('up_limit', 0) > 0 and data.get('down_limit', 0) > 0:
            pct = ((data['last_price'] - data['pre_close']) / data['pre_close']) * 100
            if pct > data['up_limit'] * 100 / data['pre_close']:
                return False, f"涨幅超过涨停限制"
            if pct < -10:
                return False, f"跌幅超过跌停限制"
        
        return True, "校验通过"

    def get_static_data(self, code):
        return self.static_cache.get_static_data(code)

    def get_realtime_snapshot(self, tq, code):
        try:
            snapshot = tq.get_market_snapshot(code)
            if not snapshot:
                return None
            stock_name = snapshot.get('stock_name', snapshot.get('name', ''))
            return {
                'code': code, 'stock_name': stock_name, 'last_price': snapshot.get('last_price', 0), 'pre_close': snapshot.get('pre_close', 0),
                'open': snapshot.get('open', 0), 'high': snapshot.get('high', 0), 'low': snapshot.get('low', 0),
                'volume': snapshot.get('volume', 0), 'amount': snapshot.get('amount', 0),
                'avg_price': snapshot.get('avg_price', 0), 'up_limit': snapshot.get('up_limit', 0),
                'down_limit': snapshot.get('down_limit', 0), 'up_volume': snapshot.get('up_volume', 0),
                'outer_volume': snapshot.get('outer_volume', 0), 'inner_volume': snapshot.get('inner_volume', 0),
            }
        except Exception as e:
            return None


if __name__ == '__main__':
    tdx_dir = r'D:\new_tdx64\T0002'
    provider = DataProvider(tdx_dir)
    stocks = provider.get_monitor_stocks(['短线备选池'])
    print(f"短线备选池股票数量: {len(stocks)}")
    if stocks:
        static = provider.get_static_data(stocks[0])
        print(f"\n{stocks[0]} 静态数据:")
        if static:
            print(f"  昨收: {static.get('yesterday_close', 0)}")
            print(f"  连板天数: {static.get('连板天数', 0)}")
            print(f"  近3日涨停: {static.get('近3日涨停次数', 0)}")
