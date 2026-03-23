# DXMS 短线择时预警系统 - 信号输出模块
import os
import time
import datetime
import threading
import requests
from collections import defaultdict

class SignalOutput:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.today_signals = defaultdict(list)
        self.feishu_count = 0
        self.feishu_limit = 50
        self.last_reset_date = None
        self.lock = threading.Lock()
        self.test_mode = config_manager.get('通用配置.测试模式', False)
        self._reset_daily_count()

    def _reset_daily_count(self):
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        if self.last_reset_date != today:
            self.feishu_count = 0
            self.last_reset_date = today
            self.today_signals = defaultdict(list)

    def send_signal(self, signal_data):
        self._reset_daily_count()
        code = signal_data.get('code', '')
        mode = signal_data.get('mode', '')
        realtime = signal_data.get('realtime', {})
        last_price = realtime.get('last_price', 0)
        volume = realtime.get('volume', 0)
        amount = realtime.get('amount', 0)
        stock_name = realtime.get('stock_name', code)
        signal_key = f"{code}_{mode}_{datetime.datetime.now().strftime('%Y-%m-%d')}"
        with self.lock:
            if signal_key in self.today_signals[code]:
                return False
            self.today_signals[code].append(signal_key)
        self._save_signal_file(signal_data)
        self._send_to_tq(code, mode, last_price, volume, amount)
        if self._should_send_feishu():
            self._send_to_feishu(code, mode, stock_name, last_price, volume, amount)
            self.feishu_count += 1
        return True

    def _save_signal_file(self, signal_data):
        try:
            path_config = self.config_manager.get_path_config()
            output_dir = path_config.get('信号输出目录', r'c:\Users\Administrator\Documents\trae_projects\L2 DLL')
            os.makedirs(output_dir, exist_ok=True)
            today = datetime.datetime.now().strftime('%Y%m%d')
            filename = f"tq_signals_{today}.txt"
            filepath = os.path.join(output_dir, filename)
            code = signal_data.get('code', '')
            mode = signal_data.get('mode', '')
            realtime = signal_data.get('realtime', {})
            time_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            content = f"{time_str}|{code}|{mode}|{realtime.get('last_price', 0):.2f}|{realtime.get('volume', 0)}\n"
            with open(filepath, 'a', encoding='utf-8') as f:
                f.write(content)
        except Exception as e:
            print(f"保存信号文件失败: {e}")

    def _send_to_tq(self, code, mode, price, volume, amount):
        try:
            from tqcenter import tq
            time_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if self.test_mode:
                warn_reason = f"[测试用] {mode}"
            else:
                warn_reason = mode
            tq.send_warn(stock_list=[code], time_list=[time_str], price_list=[f"{price:.2f}"], volume_list=[str(int(volume))], warn_type="1", bs_flag="1", warn_reason=warn_reason)
        except Exception as e:
            print(f"发送通达信信号失败: {e}")

    def _should_send_feishu(self):
        feishu_config = self.config_manager.get_feishu_config()
        if not feishu_config.get('启用', True):
            return False
        self.feishu_limit = feishu_config.get('每日发送上限', 50)
        return self.feishu_count < self.feishu_limit

    def _send_to_feishu(self, code, mode, stock_name, price, volume, amount):
        try:
            feishu_config = self.config_manager.get_feishu_config()
            webhook = feishu_config.get('Webhook地址', '')
            if not webhook:
                return
            time_str = datetime.datetime.now().strftime("%H:%M:%S")
            if self.test_mode:
                msg = f"[测试用] 【{mode}】 {stock_name} {time_str}"
            else:
                msg = f"【{mode}】 {stock_name} {time_str}"
            data = {"msg_type": "text", "content": {"text": msg}}
            requests.post(webhook, json=data, timeout=5)
        except Exception as e:
            print(f"发送飞书消息失败: {e}")

    def get_today_signals(self, code=None):
        self._reset_daily_count()
        with self.lock:
            if code:
                return self.today_signals.get(code, [])
            return dict(self.today_signals)


class SignalLogger:
    def __init__(self, config_manager):
        self.config_manager = config_manager
        self.log_file = None
        self.archive_dir = None
        self.current_date = None
        self._init_log_file()
        self._check_and_archive()

    def _init_log_file(self):
        try:
            path_config = self.config_manager.get_path_config()
            log_dir = path_config.get('日志目录', r'c:\Users\Administrator\Documents\trae_projects\L2 DLL')
            self.archive_dir = os.path.join(log_dir, 'archive')
            os.makedirs(log_dir, exist_ok=True)
            os.makedirs(self.archive_dir, exist_ok=True)
            today = datetime.datetime.now().strftime('%Y%m%d')
            self.current_date = today
            self.log_file = os.path.join(log_dir, f"dxms_signal_{today}.log")
        except:
            pass

    def _check_and_archive(self):
        try:
            path_config = self.config_manager.get_path_config()
            log_dir = path_config.get('日志目录', r'c:\Users\Administrator\Documents\trae_projects\L2 DLL')
            today = datetime.datetime.now().strftime('%Y%m%d')
            
            if self.current_date != today:
                self._archive_yesterday_files(log_dir)
                self._init_log_file()
        except:
            pass

    def _archive_yesterday_files(self, log_dir):
        try:
            yesterday = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y%m%d')
            signal_file = os.path.join(log_dir, f"dxms_signal_{yesterday}.log")
            if os.path.exists(signal_file):
                archive_file = os.path.join(self.archive_dir, f"dxms_signal_{yesterday}.log")
                import shutil
                shutil.move(signal_file, archive_file)
        except:
            pass

    def _cleanup_old_archives(self):
        try:
            if not self.archive_dir or not os.path.exists(self.archive_dir):
                return
            cutoff_date = datetime.datetime.now() - datetime.timedelta(days=30)
            cutoff_str = cutoff_date.strftime('%Y%m%d')
            for filename in os.listdir(self.archive_dir):
                if filename.startswith('dxms_signal_') and filename.endswith('.log'):
                    date_part = filename.replace('dxms_signal_', '').replace('.log', '')
                    if date_part < cutoff_str:
                        try:
                            os.remove(os.path.join(self.archive_dir, filename))
                        except:
                            pass
        except:
            pass

    def log_signal(self, signal_data):
        try:
            self._check_and_archive()
            if not self.log_file:
                self._init_log_file()
            code = signal_data.get('code', '')
            mode = signal_data.get('mode', '')
            realtime = signal_data.get('realtime', {})
            time_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            log_line = f"[{time_str}] SIGNAL: {code} | {mode} | 价格:{realtime.get('last_price', 0):.2f}\n"
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_line)
            self._cleanup_old_archives()
        except Exception as e:
            print(f"记录信号日志失败: {e}")


if __name__ == '__main__':
    print("信号输出模块测试")
