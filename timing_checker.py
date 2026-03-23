# DXMS 短线择时预警系统 - 择时触发模块
import time

class TimingChecker:
    MODE_ERBAN = "二板打板模式"
    MODE_YIBAN = "首板打板模式"
    MODE_QUSHI = "趋势票低吸模式"
    MODE_FANBAO = "缩量反包低吸模式"
    MODE_TBAN = "低位T板回封模式"
    MODE_BANKUAI = "板块超预期低吸模式"

    def __init__(self, config_manager, data_provider):
        self.config_manager = config_manager
        self.data_provider = data_provider
        self.last_trigger_time = {}
        self.cooldown_duration = 300
        self.trigger_count = {}
        self.debounce_counter = {}

    def check_stock(self, code, realtime_data, static_data, modes):
        triggered_signals = []
        for mode in modes:
            if not self._is_mode_enabled(mode):
                continue
            if not self._check_red_line(code, realtime_data, static_data):
                continue
            result = self._check_mode_trigger(code, mode, realtime_data, static_data)
            if result:
                if self._check_debounce(code, mode):
                    triggered_signals.append({'code': code, 'mode': mode, 'trigger_time': time.time(), 'realtime': realtime_data, 'static': static_data})
                    self._record_trigger(code, mode)
        return triggered_signals

    def _is_mode_enabled(self, mode_name):
        return self.config_manager.get_mode_switch(mode_name)

    def _check_red_line(self, code, realtime_data, static_data):
        lianban = static_data.get('连板天数', 0)
        if lianban >= 3:
            return False
        up_limit = realtime_data.get('up_limit', 0)
        down_limit = realtime_data.get('down_limit', 0)
        last_price = realtime_data.get('last_price', 0)
        if last_price >= up_limit * 0.99:
            return False
        if last_price <= down_limit * 1.01 and down_limit > 0:
            return False
        return True

    def _check_mode_trigger(self, code, mode, realtime_data, static_data):
        if mode == self.MODE_ERBAN:
            return self._check_erban_trigger(realtime_data, static_data)
        elif mode == self.MODE_YIBAN:
            return self._check_yiban_trigger(realtime_data, static_data)
        elif mode == self.MODE_QUSHI:
            return self._check_qushi_trigger(realtime_data, static_data)
        elif mode == self.MODE_FANBAO:
            return self._check_fanbao_trigger(realtime_data, static_data)
        elif mode == self.MODE_TBAN:
            return self._check_tban_trigger(realtime_data, static_data)
        elif mode == self.MODE_BANKUAI:
            return self._check_bankuai_trigger(realtime_data, static_data)
        return False

    def _check_erban_trigger(self, realtime, static):
        last_price = realtime.get('last_price', 0)
        pre_close = realtime.get('pre_close', 0)
        if pre_close <= 0:
            return False
        change_pct = ((last_price - pre_close) / pre_close) * 100
        thresholds = self.config_manager.get_threshold(self.MODE_ERBAN)
        trigger_pct = thresholds.get('主板涨幅阈值', 9.7)
        if change_pct < trigger_pct:
            return False
        current_vol = realtime.get('volume', 0)
        yesterday_vol = static.get('yesterday_volume', 0)
        vol_ratio = thresholds.get('成交量比例', 0.8)
        if yesterday_vol > 0 and current_vol < yesterday_vol * vol_ratio:
            return False
        avg_price = realtime.get('avg_price', 0)
        if last_price < avg_price:
            return False
        outer = realtime.get('outer_volume', 0)
        inner = realtime.get('inner_volume', 0)
        if inner <= 0 or outer <= inner:
            return False
        high = realtime.get('high', 0)
        up_limit = realtime.get('up_limit', 0)
        if up_limit > 0 and high >= up_limit * 0.999:
            return False
        return True

    def _check_yiban_trigger(self, realtime, static):
        last_price = realtime.get('last_price', 0)
        pre_close = realtime.get('pre_close', 0)
        if pre_close <= 0:
            return False
        change_pct = ((last_price - pre_close) / pre_close) * 100
        thresholds = self.config_manager.get_threshold(self.MODE_YIBAN)
        trigger_pct = thresholds.get('主板涨幅阈值', 9.5)
        if change_pct < trigger_pct:
            return False
        current_vol = realtime.get('volume', 0)
        yesterday_vol = static.get('yesterday_volume', 0)
        vol_ratio = thresholds.get('成交量比例', 1.0)
        if yesterday_vol > 0 and current_vol < yesterday_vol * vol_ratio:
            return False
        avg_price = realtime.get('avg_price', 0)
        if last_price < avg_price:
            return False
        outer = realtime.get('outer_volume', 0)
        inner = realtime.get('inner_volume', 0)
        vol_ratio_req = thresholds.get('外盘内盘比', 1.3)
        if inner <= 0 or outer < inner * vol_ratio_req:
            return False
        return True

    def _check_qushi_trigger(self, realtime, static):
        last_price = realtime.get('last_price', 0)
        yesterday_close = static.get('yesterday_close', 0)
        platform_low = static.get('前3日横盘平台最低价', 0)
        if yesterday_close <= 0 or platform_low <= 0:
            return False
        if last_price < yesterday_close or last_price < platform_low:
            return False
        avg_price = realtime.get('avg_price', 0)
        if last_price < avg_price:
            return False
        current_vol = realtime.get('volume', 0)
        yesterday_vol = static.get('yesterday_volume', 0)
        thresholds = self.config_manager.get_threshold(self.MODE_QUSHI)
        vol_min = thresholds.get('成交量下限比例', 0.5)
        vol_max = thresholds.get('成交量上限比例', 1.5)
        if yesterday_vol > 0:
            vol_ratio = current_vol / yesterday_vol
            if vol_ratio < vol_min or vol_ratio > vol_max:
                return False
        return True

    def _check_fanbao_trigger(self, realtime, static):
        last_price = realtime.get('last_price', 0)
        yesterday_close = static.get('yesterday_close', 0)
        if yesterday_close <= 0 or last_price < yesterday_close:
            return False
        avg_price = realtime.get('avg_price', 0)
        if last_price < avg_price:
            return False
        current_vol = realtime.get('volume', 0)
        yesterday_vol = static.get('yesterday_volume', 0)
        thresholds = self.config_manager.get_threshold(self.MODE_FANBAO)
        vol_min = thresholds.get('成交量下限比例', 0.8)
        vol_max = thresholds.get('成交量上限比例', 2.0)
        if yesterday_vol > 0:
            vol_ratio = current_vol / yesterday_vol
            if vol_ratio < vol_min or vol_ratio > vol_max:
                return False
        return True

    def _check_tban_trigger(self, realtime, static):
        high = realtime.get('high', 0)
        low = realtime.get('low', 0)
        last_price = realtime.get('last_price', 0)
        up_limit = realtime.get('up_limit', 0)
        if up_limit <= 0 or high < up_limit * 0.999 or low < up_limit * 0.99 or last_price < up_limit * 0.999:
            return False
        up_volume = realtime.get('up_volume', 0)
        thresholds = self.config_manager.get_threshold(self.MODE_TBAN)
        min_amount = thresholds.get('封单金额阈值', 30000000)
        if up_volume < min_amount:
            return False
        current_vol = realtime.get('volume', 0)
        yesterday_vol = static.get('yesterday_volume', 0)
        vol_ratio = thresholds.get('成交量比例', 0.8)
        if yesterday_vol > 0 and current_vol < yesterday_vol * vol_ratio:
            return False
        return True

    def _check_bankuai_trigger(self, realtime, static):
        last_price = realtime.get('last_price', 0)
        pre_close = realtime.get('pre_close', 0)
        if pre_close <= 0:
            return False
        change_pct = ((last_price - pre_close) / pre_close) * 100
        thresholds = self.config_manager.get_threshold(self.MODE_BANKUAI)
        stock_pct = thresholds.get('个股涨幅阈值', 3.0)
        if change_pct < stock_pct:
            return False
        avg_price = realtime.get('avg_price', 0)
        if last_price < avg_price:
            return False
        current_vol = realtime.get('volume', 0)
        yesterday_vol = static.get('yesterday_volume', 0)
        vol_ratio = thresholds.get('成交量比例', 0.8)
        if yesterday_vol > 0 and current_vol < yesterday_vol * vol_ratio:
            return False
        return True

    def _check_debounce(self, code, mode):
        key = f"{code}_{mode}"
        counter = self.debounce_counter.get(key, {'count': 0})
        counter['count'] = counter.get('count', 0) + 1
        self.debounce_counter[key] = counter
        if counter['count'] >= 3:
            counter['count'] = 0
            return True
        return False

    def _record_trigger(self, code, mode):
        key = f"{code}_{mode}"
        now = time.time()
        if code in self.last_trigger_time and mode in self.last_trigger_time[code]:
            if now - self.last_trigger_time[code][mode] < self.cooldown_duration:
                return False
        if code not in self.last_trigger_time:
            self.last_trigger_time[code] = {}
        self.last_trigger_time[code][mode] = now
        self.trigger_count[key] = self.trigger_count.get(key, 0) + 1
        return True


if __name__ == '__main__':
    print("择时触发模块")
