#!/bin/bash
# ComputerAutomate 测试运行脚本

cd "$(dirname "$0")"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "虚拟环境不存在，正在运行安装脚本..."
    bash setup.sh
fi

# 激活虚拟环境并运行测试
source venv/bin/activate
echo "运行单元测试..."
python tests/run_tests.py
