@echo off
chcp 65001 >nul
REM ComputerAutomate 一键启动脚本 (Windows)

cd /d "%~dp0backend"

echo ==========================================
echo   ComputerAutomate 启动脚本
echo ==========================================
echo.

REM 查找 Python
echo [1/5] 检查 Python 环境...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.9+
    echo        下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 显示 Python 版本
for /f "tokens=*" %%i in ('python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"') do set PYTHON_VERSION=%%i
echo        Python 版本: %PYTHON_VERSION%

REM 创建虚拟环境
echo.
echo [2/5] 检查虚拟环境...
if not exist "venv" (
    echo        创建虚拟环境...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo [错误] 创建虚拟环境失败
        pause
        exit /b 1
    )
    echo        虚拟环境创建成功
) else (
    echo        虚拟环境已存在
)

REM 激活虚拟环境
echo.
echo [3/5] 激活虚拟环境...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [错误] 激活虚拟环境失败
    pause
    exit /b 1
)

REM 安装依赖
echo.
echo [4/5] 检查依赖包...
if not exist "venv\.installed" (
    echo        升级 pip...
    python -m pip install --upgrade pip
    if %errorlevel% neq 0 (
        echo [警告] pip 升级失败，继续安装...
    )
    
    echo.
    echo        安装 PyQt6 (这可能需要几分钟)...
    pip install PyQt6 PyQt6-Qt6 PyQt6-sip --only-binary :all:
    if %errorlevel% neq 0 (
        echo [错误] PyQt6 安装失败
        echo        请尝试手动运行: pip install PyQt6
        pause
        exit /b 1
    )
    
    echo.
    echo        安装其他依赖...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [错误] 依赖安装失败
        echo        请检查网络连接或手动安装依赖
        pause
        exit /b 1
    )
    
    echo. > venv\.installed
    echo        依赖安装完成
) else (
    echo        依赖已安装
)

REM 设置 Qt 环境变量
set QT_API=pyqt6

REM 启动应用
echo.
echo [5/5] 启动 ComputerAutomate...
echo ==========================================
echo.

REM 先测试导入是否正常
echo 检查依赖...
python -c "import PyQt6; print('PyQt6 OK')"
if %errorlevel% neq 0 (
    echo [错误] PyQt6 导入失败
    pause
    exit /b 1
)

python -c "import qtpynodeeditor; print('qtpynodeeditor OK')"
if %errorlevel% neq 0 (
    echo [错误] qtpynodeeditor 导入失败
    pause
    exit /b 1
)

echo 依赖检查通过，启动应用...
echo.
python main.py

if %errorlevel% neq 0 (
    echo.
    echo ==========================================
    echo [错误] 应用启动失败，错误代码: %errorlevel%
    echo ==========================================
    echo.
    echo 请尝试:
    echo   1. 删除 venv 文件夹后重新运行此脚本
    echo   2. 确保 Python 版本 >= 3.9
    echo   3. 运行: python main.py 查看详细错误
)

echo.
echo 按任意键退出...
pause >nul
