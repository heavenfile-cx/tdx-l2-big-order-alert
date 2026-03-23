import threading
import time
import logging
import tqcenter
from typing import Optional

logger = logging.getLogger("TDXServer")


class TQConnectionPool:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls, max_size=3):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._init_pool(max_size)
            return cls._instance

    def _init_pool(self, max_size):
        self.max_size = max_size
        self._pool = []
        self._in_use = set()
        self._pool_lock = threading.RLock()
        self._create_connection()

    def _create_connection(self):
        try:
            tqcenter.tq._initialized = False
            tqcenter.tq.run_id = -1
            result = tqcenter.tq.initialize(__file__)
            if result is None or result >= 0:
                self._pool.append(tqcenter.tq)
                logger.info(f"[连接池] 连接创建成功，池大小: {len(self._pool) + len(self._in_use)}")
                return tqcenter.tq
            else:
                logger.error(f"[连接池] 连接创建失败，返回码: {result}")
                return None
        except Exception as e:
            logger.error(f"[连接池] 连接创建失败: {e}")
            return None

    def get_connection(self, timeout=5.0):
        end_time = time.time() + timeout
        while time.time() < end_time:
            with self._pool_lock:
                if self._pool:
                    conn = self._pool.pop()
                    self._in_use.add(id(conn))
                    return conn
                if (len(self._pool) + len(self._in_use)) < self.max_size:
                    conn = self._create_connection()
                    if conn:
                        self._in_use.add(id(conn))
                        return conn
            time.sleep(0.05)
        logger.error("[连接池] 获取连接超时")
        return None

    def release_connection(self, conn):
        if conn is None:
            return
        with self._pool_lock:
            conn_id = id(conn)
            if conn_id in self._in_use:
                self._in_use.remove(conn_id)
                self._pool.append(conn)

    def close_all(self):
        with self._pool_lock:
            for conn in self._pool:
                try:
                    if hasattr(conn, 'close'):
                        conn.close()
                except Exception as e:
                    logger.warning(f"[连接池] 关闭连接失败: {e}")
            self._pool.clear()
            self._in_use.clear()
            logger.info("[连接池] 所有连接已关闭")