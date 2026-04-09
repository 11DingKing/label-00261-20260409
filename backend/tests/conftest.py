#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pytest 配置文件
"""

import pytest
import sys
import logging
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 配置日志
logging.basicConfig(level=logging.WARNING)


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """设置测试环境"""
    # 禁用异步日志以便测试
    import utils.logger as logger_module
    logger_module.LOG_DIR = Path(__file__).parent / "test_logs"
    logger_module.LOG_DIR.mkdir(exist_ok=True)
    
    yield
    
    # 清理测试日志
    import shutil
    test_log_dir = Path(__file__).parent / "test_logs"
    if test_log_dir.exists():
        shutil.rmtree(test_log_dir)


@pytest.fixture
def temp_log_dir(tmp_path):
    """临时日志目录"""
    return tmp_path / "logs"
