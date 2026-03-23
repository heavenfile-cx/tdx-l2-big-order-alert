@echo off
chcp 65001 >nul
echo ============================================================
echo TQ Data Service - 自动清理并重试
echo ============================================================
echo.

cd /d "%~dp0"

:retry
echo 启动 TQ Data Service...
python tq_data_service.py

echo.
echo 程序已退出，5 秒后重试...
timeout /t 5 /nobreak >nul

goto retry
