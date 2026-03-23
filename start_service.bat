@echo off
chcp 65001 >nul
echo ============================================================
echo TQ Data Service - 数据服务
echo ============================================================
echo.
echo 功能：初始化 TQ，轮询股票数据，写入 Redis
echo.

cd /d "%~dp0"

REM 清理旧进程
echo 清理旧进程...
python cleanup_processes.py
echo.

REM 启动服务
echo 启动 TQ Data Service...
python tq_data_service.py

pause
