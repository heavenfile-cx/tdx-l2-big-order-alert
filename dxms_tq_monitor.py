# DXMS 短线择时预警系统 - 主程序入口
# 程序标识（让其他程序知道是谁在占用 TQ）
PROGRAM_NAME = "DXMS 短线择时预警"
PROGRAM_VERSION = "v1.0"

import os
import sys
import time
import signal
import threading
import datetime
import tempfile
import msvcrt

PROJECT_DIR = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
sys.path.insert(0, PROJECT_DIR)

TDX_DIR = r"D:\new_tdx64\PYPlugins\sys"
USER_DIR = r"D:\new_tdx64\PYPlugins\user"

STRATEGY_ID = "dxms_tq_monitor"

if os.path.exists(TDX_DIR):
    sys.path.insert(0, TDX_DIR)
if os.path.exists(USER_DIR):
    sys.path.insert(0, USER_DIR)

from config_manager import ConfigManager, ConfigWatcher
from data_provider import DataProvider
from mode_classifier import ModeClassifier
from timing_checker import TimingChecker
from signal_output import SignalOutput, SignalLogger
from logger_module import Logger, AlertManager, get_logger


def log_tq_occupied_by():
    """记录 TQ 被哪个程序占用了"""
    print(f"[{PROGRAM_NAME}] TQ已被其他程序占用！")
    print(f"[{PROGRAM_NAME}] 正在查找占用TQ的进程...")

    try:
        import psutil
        import os

        current_pid = os.getpid()

        found_processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['pid'] == current_pid:
                    continue
                if 'python' in proc.info['name'].lower():
                    cmdline = ' '.join(proc.info['cmdline'] or [])
                    if any(keyword in cmdline.lower() for keyword in ['ddyj', 'monitor', 'dxms', 'tq']):
                        found_processes.append({'pid': proc.info['pid'], 'cmdline': cmdline})
            except:
                pass

        if found_processes:
            print(f"[{PROGRAM_NAME}] 发现 {len(found_processes)} 个其他监控进程:")
            for i, proc in enumerate(found_processes, 1):
                print(f"[{PROGRAM_NAME}]   [{i}] PID={proc['pid']}")
                print(f"[{PROGRAM_NAME}]      程序: {proc['cmdline'][:150]}")
        else:
            print(f"[{PROGRAM_NAME}] 未发现其他Python监控进程")
            print(f"[{PROGRAM_NAME}] 可能是通达信客户端本身占用了TQ")
    except Exception as e:
        print(f"[{PROGRAM_NAME}] 无法检测占用进程: {e}")
    print(f"[{PROGRAM_NAME}] 建议: 检查是否有其他监控程序正在运行")


class DXMSMonitor:
    def __init__(self):
        self.running = False
        self.thread = None
        self.last_data_time = {}
        self.last_volumes = {}
        self._archived_today = False
        self.config_file = os.path.join(PROJECT_DIR, "dxms_tq_config.yaml")

        self.logger = get_logger("dxms_monitor")

        self._init_data_provider()

    def _init_data_provider(self):
        try:
            self.config_manager = ConfigManager(self.config_file)
        except Exception as e:
            self.logger.error(f"配置文件加载失败: {e}")
            self.config_manager = None
            return

        try:
            self.config_manager.load()
            self.logger.log_config_load(self.config_manager)
        except Exception as e:
            self.logger.error(f"配置文件加载失败: {e}")
            return

        path_config = self.config_manager.get_path_config()
        tdx_dir = path_config.get('通达信目录', r'D:\new_tdx64\T0002')

        self.data_provider = DataProvider(tdx_dir=tdx_dir)
        self.mode_classifier = ModeClassifier(self.data_provider)
        self.timing_checker = TimingChecker(self.config_manager, self.data_provider)
        self.signal_output = SignalOutput(self.config_manager)
        self.signal_logger = SignalLogger(self.config_manager)
        self.alert_manager = AlertManager(self.logger)

        self._load_monitor_stocks_from_config()

    def _load_monitor_stocks_from_config(self):
        if not self.config_manager:
            return

        monitor_sectors = self.config_manager.get_monitor_sectors()
        self.monitor_stocks = []

        for sector in monitor_sectors:
            try:
                stocks = self.data_provider.get_sector_stocks(sector)
                if stocks:
                    self.monitor_stocks.extend(stocks)
            except Exception as e:
                self.logger.warn(f"获取板块 {sector} 失败: {e}")

        self.monitor_stocks = list(set(self.monitor_stocks))

        self.stock_modes = {}
        for code in self.monitor_stocks:
            modes = self.mode_classifier.classify_mode(code)
            if modes:
                self.stock_modes[code] = modes

        self.logger.info(f"模式归属完成: {len([m for m in self.stock_modes.values() if m])}只股票有模式归属")
        self.logger.info(f"监控启动: {len(self.monitor_stocks)}只股票")

    def _reload_config(self):
        self.config_manager.load_config()
        self._load_monitor_stocks_from_config()

    def start(self):
        if self.running:
            return

        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
        self.logger.info("监控线程已启动")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        self.logger.log_monitor_stop()
        self.logger.info("系统已停止")

    def _monitor_loop(self):
        tq = None
        tq_init_attempted = False
        tq_available = False
        last_tq_check_time = 0
        tq_check_interval = 300
        last_no_data_log = 0

        poll_interval = 0.1
        self.logger.info(f"监控股票数量: {len(self.monitor_stocks)}")
        self.logger.info(f"轮询间隔: {poll_interval}秒")

        self.logger.info("开始监控...")

        while self.running:
            try:
                now = datetime.datetime.now()

                if self.config_manager.is_modified():
                    self._reload_config()

                if not self._is_trading_time():
                    self.logger.info(f"非交易时间检查: 当前时间{now.strftime('%H%M%S')}不在交易时段")
                    if self._is_market_close_time():
                        self._do_daily_archive()
                    self.logger.info("非交易时间，休息60秒")
                    time.sleep(60)
                    continue

                data_changed = self._process_realtime_data(tq)

                if not data_changed and not tq_available:
                    current_time = time.time()
                    if current_time - last_tq_check_time > tq_check_interval:
                        last_tq_check_time = current_time
                        self.logger.info("数据无变化，尝试初始化TQ...")

                        try:
                            from tqcenter import tq as tq_new
                            tdx_plugin_path = __file__
                            result = tq_new.initialize(tdx_plugin_path)
                            self.logger.info(f"[{PROGRAM_NAME}] TQ initialize result: {result}")

                            if result:
                                tq = tq_new
                                tq_available = True
                                tq_init_attempted = True
                                self.logger.info(f"[{PROGRAM_NAME}] TQ初始化成功!")
                            else:
                                self.logger.warn(f"[{PROGRAM_NAME}] TQ初始化返回False，可能已被其他程序占用")
                                log_tq_occupied_by()
                                self.logger.warn("请检查其他程序是否占用TQ，或重启通达信客户端")
                        except Exception as e:
                            self.logger.warn(f"[{PROGRAM_NAME}] TQ初始化失败: {e}")
                            log_tq_occupied_by()
                            self.logger.warn("请检查网络连接或重启通达信客户端")

                time.sleep(poll_interval)

            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                time.sleep(5)

        self.stop()

    def _is_trading_time(self):
        now = datetime.datetime.now()
        weekday = now.weekday()

        if weekday >= 5:
            return False

        time_str = now.strftime("%H%M%S")
        time_int = int(time_str)

        if 91500 <= time_int <= 92500:
            return True
        if 93000 <= time_int <= 113000:
            return True
        if 130000 <= time_int <= 150000:
            return True

        return False

    def _is_market_close_time(self):
        now = datetime.datetime.now()
        time_str = now.strftime("%H%M%S")
        return "150000" <= time_str <= "235959"

    def _do_daily_archive(self):
        if hasattr(self, '_archived_today') and self._archived_today:
            return
        try:
            if self.signal_logger:
                self.signal_logger._check_and_archive()
            self._archived_today = True
            self.logger.info("每日信号归档完成")
        except:
            pass

    def _process_realtime_data(self, tq):
        data_changed = False

        for code in self.monitor_stocks:
            try:
                if code not in self.stock_modes:
                    continue

                modes = self.stock_modes[code]
                if not modes:
                    continue

                realtime = self.data_provider.get_realtime_snapshot(tq, code)
                if not realtime:
                    continue

                valid, msg = self.data_provider.validate_realtime_data(realtime, self.logger)
                if not valid:
                    self.logger.log_data_validate_fail(code, msg)
                    continue

                current_vol = realtime.get('volume', 0)
                if current_vol == 0:
                    continue

                if code in self.last_volumes and current_vol <= self.last_volumes[code]:
                    continue

                self.last_volumes[code] = current_vol
                data_changed = True

                static = self.data_provider.get_static_data(code)

                for mode in modes:
                    signal_type = self.timing_checker.check_timing(code, realtime, mode, static, self.logger)
                    if signal_type and signal_type != "无信号":
                        self.logger.info(f"发现信号: {code} {mode} {signal_type}")

                        if self.config_manager.is_signal_enabled(signal_type):
                            self.signal_output.output_signal(code, mode, signal_type, realtime, static)
                            self.signal_logger.log_signal(code, mode, signal_type, realtime, static)
                            self.alert_manager.send_alert(code, mode, signal_type, realtime, static)

            except Exception as e:
                self.logger.error(f"处理股票 {code} 时异常: {e}")

        return data_changed


def signal_handler(signum, frame):
    print("\n收到退出信号，正在关闭...")
    if hasattr(DXMSMonitor, 'running'):
        DXMSMonitor.running = False
    sys.exit(0)


if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    print("=" * 60)
    print(f"{PROGRAM_NAME} {PROGRAM_VERSION} 启动")
    print("=" * 60)

    monitor = DXMSMonitor()
    monitor.start()

    try:
        while monitor.running:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n收到键盘退出信号")
    finally:
        monitor.stop()
