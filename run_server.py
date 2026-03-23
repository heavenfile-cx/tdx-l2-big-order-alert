#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
服务器启动脚本 - 启动数据服务器和消费者

使用方法：
    python run_server.py          # 启动服务器
    python run_server.py --help   # 查看帮助
"""

import os
import sys
import time
import signal
import argparse
import logging
import threading

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Launcher")

PROJECT_PATH = r"c:\Users\Administrator\Documents\trae_projects\L2 DLL"
if PROJECT_PATH not in sys.path:
    sys.path.insert(0, PROJECT_PATH)

server_instance = None
consumer_instance = None


def run_server_only():
    global server_instance
    
    from tdx_data_server import TDXDataServer
    
    logger.info("=" * 60)
    logger.info("启动数据服务器 (独立模式)")
    logger.info("=" * 60)
    
    server_instance = TDXDataServer(max_connections=3)
    server_instance.start()
    
    signal.signal(signal.SIGINT, lambda s, f: shutdown())
    signal.signal(signal.SIGTERM, lambda s, f: shutdown())
    
    try:
        while server_instance.running:
            time.sleep(5)
            status = server_instance.get_status()
            logger.info(
                f"[服务器] 运行中 | 股票数: {status['stocks_count']} | "
                f"快照: {status['total_snapshots']} | 预警: {status['total_alerts']}"
            )
    except KeyboardInterrupt:
        logger.info("键盘中断")
    finally:
        shutdown()


def run_with_consumer():
    global server_instance, consumer_instance
    
    from tdx_data_server import TDXDataServer
    
    logger.info("=" * 60)
    logger.info("启动数据服务器 + 消费者模式")
    logger.info("=" * 60)
    
    server_instance = TDXDataServer(max_connections=3)
    server_instance.start()
    
    shared_dict = server_instance.get_shared_dict()
    
    consumer_thread = threading.Thread(
        target=run_consumer_loop,
        args=(shared_dict,),
        daemon=True,
        name="ConsumerThread"
    )
    consumer_thread.start()
    
    signal.signal(signal.SIGINT, lambda s, f: shutdown())
    signal.signal(signal.SIGTERM, lambda s, f: shutdown())
    
    try:
        while server_instance.running:
            time.sleep(5)
            status = server_instance.get_status()
            alerts_count = len(shared_dict.get("alerts", []))
            logger.info(
                f"[服务器] 运行中 | 股票数: {status['stocks_count']} | "
                f"快照: {status['total_snapshots']} | 预警: {status['total_alerts']} | "
                f"待处理预警: {alerts_count}"
            )
    except KeyboardInterrupt:
        logger.info("键盘中断")
    finally:
        shutdown()


def run_consumer_loop(shared_dict):
    global consumer_instance
    
    try:
        from ddyj_consumer import DDYJConsumer
        from shared_protocol import AlertSignal
        
        consumer_instance = DDYJConsumer(shared_dict)
        logger.info("消费者启动成功")
        
        last_index = 0
        while True:
            try:
                alerts = shared_dict.get("alerts", [])
                
                if len(alerts) > last_index:
                    new_alerts = alerts[last_index:]
                    for alert_data in new_alerts:
                        try:
                            alert_signal = AlertSignal.from_dict(alert_data)
                            consumer_instance.process_alert(alert_signal)
                        except Exception as e:
                            logger.error(f"处理预警失败: {e}")
                    last_index = len(alerts)
                
                time.sleep(0.01)
                
            except Exception as e:
                logger.error(f"消费者循环异常: {e}")
                time.sleep(1)
                
    except ImportError:
        logger.warning("未找到 ddyj_consumer.py，消费者线程退出")
    except Exception as e:
        logger.error(f"消费者线程异常: {e}")


def shutdown():
    global server_instance, consumer_instance
    
    logger.info("正在关闭...")
    
    if server_instance:
        server_instance.stop()
    
    logger.info("关闭完成")
    sys.exit(0)


def main():
    parser = argparse.ArgumentParser(description="通达信数据服务器启动器")
    parser.add_argument(
        "--mode",
        choices=["server", "all"],
        default="server",
        help="运行模式: server=仅服务器, all=服务器+消费者"
    )
    parser.add_argument(
        "--connections",
        type=int,
        default=3,
        help="连接池大小 (默认: 3)"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="每批拉取股票数量 (默认: 50)"
    )
    
    args = parser.parse_args()
    
    if args.mode == "server":
        run_server_only()
    elif args.mode == "all":
        run_with_consumer()


if __name__ == "__main__":
    main()
