#!/bin/bash
# ComputerAutomate 一键启动脚本 (macOS/Linux)

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"

cd "$BACKEND_DIR"

echo "🔍 检查 Python 环境..."

# 查找 Python 3.9+ (优先使用高版本)
PYTHON_CMD=""

# 按优先级检查各个 Python 版本
for cmd in python3.13 python3.12 python3.11 python3.10 python3.9 python python3; do
    if command -v $cmd &> /dev/null; then
        # 检查版本是否 >= 3.9
        if $cmd -c "import sys; exit(0 if sys.version_info >= (3, 9) else 1)" 2>/dev/null; then
            PYTHON_CMD=$cmd
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo "❌ 未找到 Python 3.9+，请先安装"
    echo "   macOS: brew install python@3.11"
    echo "   Ubuntu: sudo apt install python3.11 python3.11-venv"
    exit 1
fi

# 显示 Python 版本
PYTHON_VERSION=$($PYTHON_CMD -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo "   使用: $PYTHON_CMD (版本 $PYTHON_VERSION)"

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    $PYTHON_CMD -m venv venv
fi

# 激活虚拟环境
echo "🔧 激活虚拟环境..."
source venv/bin/activate

# 安装依赖
if [ ! -f "venv/.installed" ]; then
    echo "📥 安装依赖包..."
    pip install --upgrade pip -q
    pip install -r requirements.txt -q
    touch venv/.installed
    echo "✅ 依赖安装完成"
fi

# 启动应用
echo "🚀 启动 ComputerAutomate..."
echo ""
python main.py
