# DXMS 短线择时预警系统 - 配置管理模块
import os
import yaml
import time
import threading

class ConfigManager:
    def __init__(self, config_file):
        self.config_file = config_file
        self.config = {}
        self.last_modified = 0
        self.lock = threading.RLock()
        self._callbacks = []
        self.load()

    def load(self):
        with self.lock:
            try:
                if not os.path.exists(self.config_file):
                    self._create_default_config()
                    return
                current_mtime = os.path.getmtime(self.config_file)
                if current_mtime != self.last_modified:
                    with open(self.config_file, 'r', encoding='utf-8') as f:
                        self.config = yaml.safe_load(f) or {}
                    self.last_modified = current_mtime
                    self._notify_watchers()
            except Exception as e:
                print(f"配置加载失败: {e}")

    def _create_default_config(self):
        default_config = {
            '通用配置': {'ST股剔除': True, '新股剔除': True, '三板及以上剔除': True, '新股上市天数阈值': 60},
            '模式开关': {'二板打板模式': True, '首板打板模式': True, '趋势票低吸模式': True, '缩量反包低吸模式': True, '低位T板回封模式': True, '板块超预期低吸模式': True},
            '阈值配置': {
                '二板打板模式': {'主板涨幅阈值': 9.7, '双创涨幅阈值': 19.5, '成交量比例': 0.8},
                '首板打板模式': {'主板涨幅阈值': 9.5, '双创涨幅阈值': 19.0, '成交量比例': 1.0, '外盘内盘比': 1.3, '板块涨幅阈值': 2.0},
                '趋势票低吸模式': {'成交量下限比例': 0.5, '成交量上限比例': 1.5},
                '缩量反包低吸模式': {'成交量下限比例': 0.8, '成交量上限比例': 2.0},
                '低位T板回封模式': {'封单金额阈值': 30000000, '成交量比例': 0.8},
                '板块超预期低吸模式': {'板块涨幅阈值': 3.0, '个股涨幅阈值': 3.0, '成交量比例': 0.8}
            },
            '监控板块': ['短线备选池'],
            '监控股票列表': [],
            '路径配置': {'通达信目录': r'D:\new_tdx64\T0002'},
            '飞书配置': {'启用': False, 'Webhook地址': '', '每日发送上限': 50},
            '轮询配置': {'间隔秒数': 0.1, '冷却时间秒': 300}
        }
        with open(self.config_file, 'w', encoding='utf-8') as f:
            yaml.dump(default_config, f, allow_unicode=True, default_flow_style=False)
        self.config = default_config
        self.last_modified = os.path.getmtime(self.config_file)

    def reload(self):
        self.load()

    def is_modified(self):
        try:
            if not os.path.exists(self.config_file):
                return False
            current_mtime = os.path.getmtime(self.config_file)
            return current_mtime != self.last_modified
        except:
            return False

    def watch(self, callback):
        with self.lock:
            self._callbacks.append(callback)

    def _notify_watchers(self):
        for callback in self._callbacks:
            try:
                callback(self.config)
            except:
                pass

    def get(self, key, default=None):
        with self.lock:
            keys = key.split('.')
            value = self.config
            for k in keys:
                if isinstance(value, dict):
                    value = value.get(k)
                else:
                    return default
                if value is None:
                    return default
            return value

    def get_monitor_stocks(self):
        with self.lock:
            return self.config.get('监控股票列表', [])

    def get_monitor_sectors(self):
        with self.lock:
            return self.config.get('监控板块', [])

    def get_mode_switch(self, mode_name):
        with self.lock:
            return self.config.get('模式开关', {}).get(mode_name, True)

    def get_threshold(self, mode_name):
        with self.lock:
            return self.config.get('阈值配置', {}).get(mode_name, {})

    def get_general_config(self):
        with self.lock:
            return self.config.get('通用配置', {})

    def get_path_config(self):
        with self.lock:
            return self.config.get('路径配置', {})

    def get_feishu_config(self):
        with self.lock:
            return self.config.get('飞书配置', {})

    def get_poll_config(self):
        with self.lock:
            return self.config.get('轮询配置', {})


class ConfigWatcher:
    def __init__(self, config_manager, interval=1.0):
        self.config_manager = config_manager
        self.interval = interval
        self.running = False
        self.thread = None

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._watch_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)

    def _watch_loop(self):
        while self.running:
            if self.config_manager.is_modified():
                self.config_manager.reload()
            time.sleep(self.interval)


if __name__ == '__main__':
    config_file = r'c:\Users\Administrator\Documents\trae_projects\L2 DLL\dxms_tq_config.yaml'
    cm = ConfigManager(config_file)
    print('配置加载成功')
    print(cm.config)
