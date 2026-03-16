@echo off
chcp 65001 >nul
echo ========================================
echo   微信收款提醒 - 一键打包工具
echo ========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python，请先安装Python 3.8+
    pause
    exit /b 1
)

:: 安装依赖
echo [1/3] 安装依赖...
pip install -r requirements.txt -q

:: 安装PyInstaller
echo [2/3] 安装打包工具...
pip install pyinstaller -q

:: 打包
echo [3/3] 开始打包...
pyinstaller build.spec --clean

echo.
echo ========================================
if exist "dist\WeChatVoiceReminder.exe" (
    echo   打包成功！
    echo   文件位置: dist\WeChatVoiceReminder.exe
) else (
    echo   打包失败，请检查错误信息
)
echo ========================================
echo.
pause
