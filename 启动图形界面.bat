@echo off
chcp 65001 >nul
title 启动 Steam 离线运行生成器 

echo ========================================
echo   正在检查和安装依赖库...
echo   可能需要几秒钟，请稍候。
echo ========================================

:: 检查 Python 
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 系统未安装 Python，或者未添加到环境变量。
    echo 请前往 https://www.python.org/ 下载并安装，确保勾选 "Add Python to PATH"。
    pause
    exit /b
)

:: 尝试安装 customtkinter
pip install customtkinter packaging windows-curses==2.3.0 >nul 2>&1
pip install customtkinter >nul 2>&1

echo.
echo [成功] 依赖检查完毕，正在启动界面...

:: 启动 Python GUI
start pythonw SteamEmuTool.py

exit
