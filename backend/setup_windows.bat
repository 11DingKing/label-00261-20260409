@echo off
chcp 65001 >nul
REM ComputerAutomate Windows 安装脚本
REM 如果 start.bat 安装失败，请运行此脚本

cd /d "%~dp0"

echo ==========================================
echo   ComputerAutomate Windows 安装脚本
echo ==========================================
echo.

REM 检查 Python
echo [1/6] 检查 Python...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python
    echo        请从 https://www.python.org/downloads/ 下载安装
    echo        安装时请勾选 "Add Python to PATH"
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do echo        %%i

REM 删除旧的虚拟环境
echo.
echo [2/6] 清理旧环境...
if exist "venv" (
    echo        删除旧的 venv 文件夹...
    rmdir /s /q venv
)

REM 创建新的虚拟环境
echo.
echo [3/6] 创建虚拟环境...
python -m venv venv
if %errorlevel% neq 0 (
    echo [错误] 创建虚拟环境失败
    pause
    exit /b 1
)

REM 激活虚拟环境
echo.
echo [4/6] 激活虚拟环境...
call venv\Scripts\activate.bat

REM 升级 pip
echo.
echo [5/6] 升级 pip...
python -m pip install --upgrade pip
if %errorlevel% neq 0 (
    echo [警告] pip 升级失败，继续...
)

REM 分步安装依赖
echo.
echo [6/6] 安装依赖包...
echo.

echo        [6.1] 安装 PyQt6...
pip install PyQt6 PyQt6-Qt6 PyQt6-sip --only-binary :all:
if %errorlevel% neq 0 (
    echo [错误] PyQt6 安装失败
    echo        可能原因:
    echo        1. Python 版本不兼容 (需要 3.9+)
    echo        2. 网络问题
    echo        3. 系统缺少 Visual C++ 运行库
    pause
    exit /b 1
)

echo.
echo        [6.2] 安装 qtpy...
pip install qtpy>=2.4.0
if %errorlevel% neq 0 (
    echo [错误] qtpy 安装失败
    pause
    exit /b 1
)

echo.
echo        [6.3] 安装 qtpynodeeditor...
pip install qtpynodeeditor>=0.3.0
if %errorlevel% neq 0 (
    echo [错误] qtpynodeeditor 安装失败
    pause
    exit /b 1
)

echo.
echo        [6.4] 安装其他依赖...
pip install PyAutoGUI>=0.9.54 Pillow>=10.0.0 pyperclip>=1.8.2
pip install opencv-python>=4.8.0 pygetwindow>=0.0.9
pip install pytest>=7.0.0 pytest-cov>=4.0.0

echo.
echo ==========================================
echo   安装完成!
echo ==========================================
echo.
echo   运行方式:
echo   1. 双击 start.bat
echo   或
echo   2. 在命令行运行:
echo      cd backend
echo      venv\Scripts\activate
echo      python main.py
echo.

REM 创建安装标记
echo. > venv\.installed

pause
