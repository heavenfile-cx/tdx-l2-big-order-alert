@echo off
chcp 65001 >nul
echo ============================================================
echo DDYJ Consumer 启动
echo ============================================================
echo.

cd /d "%~dp0"

echo 正在启动 DDYJ Consumer...
echo.

python ddyj_consumer.py

pause
