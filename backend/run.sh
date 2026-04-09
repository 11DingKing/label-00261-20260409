#!/bin/bash
# ComputerAutomate 启动脚本

cd "$(dirname "$0")"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "虚拟环境不存在，正在运行安装脚本..."
    bash setup.sh
fi

# 激活虚拟环境并启动
source venv/bin/activate
python main.py "$@"
