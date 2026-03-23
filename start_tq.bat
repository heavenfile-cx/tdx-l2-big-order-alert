@echo off
REM TQ Data Service - 一键启动脚本
REM 功能：清理旧进程，启动 TQ 服务

cd /d "%~dp0"

echo ============================================================
echo TQ Data Service 启动
echo ============================================================
echo.

REM 清理旧进程
echo 清理旧进程...
python cleanup_processes.py
echo.

REM 启动服务
echo 启动 TQ Data Service...
python tq_data_service.py

echo.
echo 程序已退出
pause
