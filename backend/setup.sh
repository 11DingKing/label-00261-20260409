#!/bin/bash
# ComputerAutomate 一键安装启动脚本
# 适用于 macOS / Linux

set -e

echo "=========================================="
echo "  ComputerAutomate 安装脚本"
echo "=========================================="

# 检查 Python 版本
echo "检查 Python 版本..."
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到 Python3，请先安装 Python 3.9+"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "Python 版本: $PYTHON_VERSION"

# 检查版本是否 >= 3.9
if python3 -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)"; then
    echo "✓ Python 版本符合要求"
else
    echo "错误: 需要 Python 3.9 或更高版本"
    exit 1
fi

# 创建虚拟环境
echo ""
echo "创建虚拟环境..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ 虚拟环境创建成功"
else
    echo "✓ 虚拟环境已存在"
fi

# 激活虚拟环境
echo ""
echo "激活虚拟环境..."
source venv/bin/activate

# 升级 pip
echo ""
echo "升级 pip..."
pip install --upgrade pip -q

# 安装依赖
echo ""
echo "安装依赖包..."
pip install -r requirements.txt -q

# macOS 特殊处理：pyautogui 需要辅助功能权限
if [[ "$OSTYPE" == "darwin"* ]]; then
    echo ""
    echo "=========================================="
    echo "  macOS 注意事项"
    echo "=========================================="
    echo "PyAutoGUI 需要辅助功能权限才能控制鼠标和键盘。"
    echo "请在 系统偏好设置 > 安全性与隐私 > 隐私 > 辅助功能"
    echo "中添加您的终端应用（如 Terminal 或 iTerm）。"
    echo "=========================================="
fi

echo ""
echo "✓ 安装完成！"
echo ""
echo "启动方式："
echo "  source venv/bin/activate"
echo "  python main.py"
echo ""
echo "或直接运行："
echo "  ./run.sh"
