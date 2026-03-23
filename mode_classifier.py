# DXMS 短线择时预警系统 - 模式归属判断模块
import time
import threading

class ModeClassifier:
    MODE_ERBAN = "二板打板模式"
    MODE_YIBAN = "首板打板模式"
    MODE_QUSHI = "趋势票低吸模式"
    MODE_FANBAO = "缩量反包低吸模式"
    MODE_TBAN = "低位T板回封模式"
    MODE_BANKUAI = "板块超预期低吸模式"

    def __init__(self, data_provider):
        self.data_provider = data_provider
        self.classification_cache = {}
        self.cache_lock = threading.Lock()
        self.cache_duration = 300

    def classify_stock(self, code):
        with self.cache_lock:
            now = time.time()
            if code in self.classification_cache:
                data, timestamp = self.classification_cache[code]
                if now - timestamp < self.cache_duration:
                    return data
        static_data = self.data_provider.get_static_data(code)
        if not static_data:
            return []
        modes = self._classify_by_rules(static_data)
        with self.cache_lock:
            self.classification_cache[code] = (modes, now)
        return modes

    def _classify_by_rules(self, static_data):
        modes = []
        if self._check_erban_mode(static_data):
            modes.append(self.MODE_ERBAN)
        if self._check_yiban_mode(static_data):
            modes.append(self.MODE_YIBAN)
        if self._check_qushi_mode(static_data):
            modes.append(self.MODE_QUSHI)
        if self._check_fanbao_mode(static_data):
            modes.append(self.MODE_FANBAO)
        if self._check_tban_mode(static_data):
            modes.append(self.MODE_TBAN)
        if self._check_bankuai_mode(static_data):
            modes.append(self.MODE_BANKUAI)
        return modes

    def _check_erban_mode(self, data):
        lianban = data.get('连板天数', 0)
        zt_count_3 = data.get('近3日涨停次数', 0)
        if lianban != 1 or zt_count_3 != 1:
            return False
        yesterday_volume = data.get('yesterday_volume', 0)
        if yesterday_volume < 300000000:
            return False
        amount = data.get('latest_amount', 0)
        if amount < 300000000:
            return False
        latest_close = data.get('latest_close', 0)
        high_20 = data.get('20日最高价', 0)
        avg_turnover = data.get('5日平均换手率', 0)
        current_turnover = (amount / latest_close) if latest_close > 0 else 0
        if lianban == 1:
            if 1.2 <= (current_turnover / avg_turnover if avg_turnover > 0 else 0) <= 2.5:
                return True
        duoxian = data.get('均线多头', False)
        if duoxian and latest_close >= high_20 * 0.98:
            return True
        return False

    def _check_yiban_mode(self, data):
        zt_count_3 = data.get('近3日涨停次数', 0)
        if zt_count_3 != 0:
            return False
        latest_close = data.get('latest_close', 0)
        high_20 = data.get('20日最高价', 0)
        duoxian = data.get('均线多头', False)
        if duoxian and latest_close >= high_20 * 0.98:
            return True
        close_prices = data.get('close_prices', [])
        if len(close_prices) >= 2:
            yesterday_pct = ((data.get('yesterday_close', 0) / close_prices[-2] - 1) * 100) if close_prices[-2] > 0 else 0
            if yesterday_pct >= 3:
                return True
        volumes = data.get('volumes', [])
        avg_volume = data.get('5日平均量', 0)
        if len(volumes) >= 3:
            shrink_count = 0
            for v in volumes[-3:]:
                if v <= avg_volume * 0.8:
                    shrink_count += 1
            if shrink_count >= 3:
                latest_volume = data.get('latest_volume', 0)
                if latest_volume > avg_volume:
                    return True
        return False

    def _check_qushi_mode(self, data):
        history = data.get('history', [])
        if len(history) < 7:
            return False
        lianban = data.get('连板天数', 0)
        zt_count_3 = data.get('近3日涨停次数', 0)
        if lianban != 0 or zt_count_3 != 0:
            return False
        close_prices = data.get('close_prices', [])
        if len(close_prices) < 7:
            return False
        for i in range(-3, 0):
            if close_prices[i] < close_prices[i-1]:
                return False
        volumes = data.get('volumes', [])
        avg_volume = data.get('5日平均量', 0)
        if len(volumes) >= 3:
            for v in volumes[-3:]:
                if v > avg_volume:
                    return False
        return True

    def _check_fanbao_mode(self, data):
        lianban = data.get('连板天数', 0)
        zt_count_3 = data.get('近3日涨停次数', 0)
        close_prices = data.get('close_prices', [])
        yesterday_close = data.get('yesterday_close', 0)
        if lianban == 0 and zt_count_3 == 1:
            if len(close_prices) >= 2:
                yesterday_pct = ((yesterday_close / close_prices[-2] - 1) * 100) if close_prices[-2] > 0 else 0
                if yesterday_pct >= -3:
                    return True
        if lianban == 1 and zt_count_3 == 1:
            avg_turnover = data.get('5日平均换手率', 0)
            yesterday_amount = data.get('yesterday_amount', 0)
            yesterday_turnover = (yesterday_amount / yesterday_close) if yesterday_close > 0 else 0
            if yesterday_turnover <= avg_turnover * 0.5:
                if len(close_prices) >= 3:
                    prev_2_vol = volumes[-3] if len(volumes) >= 3 else 0
                    if yesterday_turnover < prev_2_vol:
                        return True
        return False

    def _check_tban_mode(self, data):
        lianban = data.get('连板天数', 0)
        if lianban != 1:
            return False
        zengfu_60 = data.get('近60日累计涨幅', 0)
        if zengfu_60 > 50:
            return False
        yesterday_amount = data.get('yesterday_amount', 0)
        if yesterday_amount > 10000000000:
            return False
        yesterday_close = data.get('yesterday_close', 0)
        yesterday_turnover = (yesterday_amount / yesterday_close) if yesterday_close > 0 else 0
        if yesterday_turnover < 0.03 or yesterday_turnover > 0.20:
            return False
        return True

    def _check_bankuai_mode(self, data):
        zt_count_3 = data.get('近3日涨停次数', 0)
        if zt_count_3 != 0:
            return False
        yesterday_amount = data.get('yesterday_amount', 0)
        if yesterday_amount < 200000000:
            return False
        return True

    def classify_stocks(self, codes):
        result = {}
        for code in codes:
            modes = self.classify_stock(code)
            if modes:
                result[code] = modes
        return result

    def get_classification_summary(self, codes):
        summary = {}
        for code in codes:
            modes = self.classify_stock(code)
            for mode in modes:
                if mode not in summary:
                    summary[mode] = []
                summary[mode].append(code)
        return summary

    def refresh_cache(self):
        with self.cache_lock:
            self.classification_cache = {}


if __name__ == '__main__':
    import sys
    sys.path.insert(0, r'c:\Users\Administrator\Documents\trae_projects\L2 DLL')
    from data_provider import DataProvider
    tdx_dir = r'D:\new_tdx64\T0002'
    provider = DataProvider(tdx_dir)
    classifier = ModeClassifier(provider)
    stocks = provider.get_monitor_stocks(['短线备选池'])
    print(f"股票数量: {len(stocks)}")
    if stocks:
        result = classifier.classify_stocks(stocks[:20])
        summary = classifier.get_classification_summary(stocks[:20])
        print("\n模式归属统计:")
        for mode, codes in summary.items():
            print(f"  {mode}: {len(codes)}只")
