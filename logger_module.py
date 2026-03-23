# DXMS 短线择时预警系统 - 日志与告警模块
import os
import time
import datetime
import threading
import ctypes
import sys

LOG_LEVEL_DEBUG = 0
LOG_LEVEL_INFO = 1
LOG_LEVEL_WARN = 2
LOG_LEVEL_ERROR = 3
LOG_LEVEL_NAMES = {LOG_LEVEL_DEBUG: "DEBUG", LOG_LEVEL_INFO: "INFO", LOG_LEVEL_WARN: "WARN", LOG_LEVEL_ERROR: "ERROR"}

class Logger:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            with cls._lock:
                if not cls._instance:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, log_dir=None, log_level=LOG_LEVEL_INFO):
        if hasattr(self, '_initialized'):
            return
        self._initialized = True
        self.log_dir = log_dir or r'c:\Users\Administrator\Documents\trae_projects\L2 DLL'
        self.log_level = log_level
        self.log_file = None
        self.log_file_handle = None
        self.date = None
        self._init_log_file()

    def _init_log_file(self):
        today = datetime.datetime.now().strftime('%Y%m%d')
        if self.date != today:
            if self.log_file_handle:
                try:
                    self.log_file_handle.close()
                except:
                    pass
            self.date = today
            os.makedirs(self.log_dir, exist_ok=True)
            self.log_file = os.path.join(self.log_dir, f"dxms_monitor_{today}.log")
            self.log_file_handle = open(self.log_file, 'a', encoding='utf-8')
            self._cleanup_old_logs()

    def _cleanup_old_logs(self):
        try:
            if not os.path.exists(self.log_dir):
                return
            cutoff_date = datetime.datetime.now() - datetime.timedelta(days=30)
            cutoff_str = cutoff_date.strftime('%Y%m%d')
            for filename in os.listdir(self.log_dir):
                if filename.startswith('dxms_monitor_') and filename.endswith('.log'):
                    date_part = filename.replace('dxms_monitor_', '').replace('.log', '')
                    if date_part < cutoff_str:
                        try:
                            os.remove(os.path.join(self.log_dir, filename))
                        except:
                            pass
        except:
            pass

    def _write(self, level, msg):
        if level < self.log_level:
            return
        self._init_log_file()
        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        level_name = LOG_LEVEL_NAMES.get(level, "INFO")
        log_line = f"[{timestamp}] [{level_name}] {msg}\n"
        try:
            print(log_line.strip(), flush=True)
        except:
            pass
        if self.log_file_handle:
            try:
                self.log_file_handle.write(log_line)
                self.log_file_handle.flush()
            except:
                pass

    def debug(self, msg):
        self._write(LOG_LEVEL_DEBUG, msg)
    def info(self, msg):
        self._write(LOG_LEVEL_INFO, msg)
    def warn(self, msg):
        self._write(LOG_LEVEL_WARN, msg)
    def error(self, msg):
        self._write(LOG_LEVEL_ERROR, msg)
    def log_signal_trigger(self, code, mode, price, reason=""):
        self.info(f"信号触发: {code} | {mode} | 价格:{price:.2f} | {reason}")
    def log_config_load(self, filename):
        self.info(f"配置文件加载: {filename}")
    def log_config_reload(self, filename):
        self.info(f"配置文件热重载: {filename}")
    def log_monitor_start(self, stock_count):
        self.info(f"监控启动: {stock_count}只股票")
    def log_monitor_stop(self):
        self.info(f"监控停止")
    def log_error(self, location, error_msg):
        self.error(f"{location} - {error_msg}")
    def log_redline_filter(self, code, reason):
        self.debug(f"红线过滤: {code} | 原因:{reason}")

    def log_data_validate_fail(self, code, reason):
        self.warn(f"数据校验失败: {code} | 原因:{reason}")
    def close(self):
        if self.log_file_handle:
            try:
                self.log_file_handle.close()
            except:
                pass


class AlertManager:
    def __init__(self, logger=None):
        self.logger = logger
        self.alert_queue = []
        self.alert_thread = None
        self.running = False
        self.lock = threading.Lock()

    def start(self):
        self.running = True
        self.alert_thread = threading.Thread(target=self._alert_loop, daemon=True)
        self.alert_thread.start()

    def stop(self):
        self.running = False
        if self.alert_thread:
            self.alert_thread.join(timeout=2)

    def _alert_loop(self):
        while self.running:
            self._process_alerts()
            time.sleep(1)

    def _process_alerts(self):
        with self.lock:
            alerts = self.alert_queue
            self.alert_queue = []
        for alert in alerts:
            self._send_alert(alert)

    def add_alert(self, alert_type, message, level="warn"):
        alert = {'type': alert_type, 'message': message, 'level': level, 'timestamp': time.time()}
        with self.lock:
            self.alert_queue.append(alert)
        if level == "error":
            self._popup_message(alert_type, message)

    def _send_alert(self, alert):
        if self.logger:
            if alert['level'] == 'error':
                self.logger.error(f"[告警] {alert['type']} - {alert['message']}")
            else:
                self.logger.warn(f"[告警] {alert['type']} - {alert['message']}")

    def _popup_message(self, title, message):
        try:
            if sys.platform == 'win32':
                ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
        except:
            pass


def get_logger(log_dir=None, log_level=LOG_LEVEL_INFO):
    return Logger(log_dir, log_level)


if __name__ == '__main__':
    logger = get_logger()
    logger.info("测试日志")
    logger.warn("测试警告")
    logger.error("测试错误")
