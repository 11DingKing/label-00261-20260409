#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ComputerAutomate - 可视化自动化编程工具
主程序入口
"""

import os
# 设置 Qt API 为 PyQt6（必须在导入任何 Qt 相关模块之前）
os.environ.setdefault('QT_API', 'pyqt6')

import sys
import logging
import argparse
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from ui.main_window import MainWindow
from utils.logger import setup_logger, set_trace_id, get_logger


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='ComputerAutomate - 可视化自动化编程工具')
    parser.add_argument('--debug', action='store_true', help='启用调试模式')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], 
                        default='INFO', help='日志级别')
    parser.add_argument('--no-console-log', action='store_true', help='禁用控制台日志')
    parser.add_argument('--project', type=str, help='启动时打开的项目文件')
    return parser.parse_args()


def main():
    """程序入口"""
    args = parse_args()
    
    # 设置日志级别
    log_level = logging.DEBUG if args.debug else getattr(logging, args.log_level)
    
    # 初始化日志系统
    setup_logger(
        level=log_level,
        enable_console=not args.no_console_log,
        enable_file=True,
        enable_json=True,
        async_logging=True
    )
    
    # 设置启动追踪 ID
    set_trace_id()
    
    logger = get_logger(__name__)
    logger.info("=" * 50)
    logger.info("ComputerAutomate 启动中...")
    logger.info(f"Python 版本: {sys.version}")
    logger.info(f"平台: {sys.platform}")
    logger.info(f"日志级别: {args.log_level}")
    logger.info("=" * 50)
    
    try:
        # 高DPI支持
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        
        # 创建应用
        app = QApplication(sys.argv)
        app.setApplicationName("ComputerAutomate")
        app.setApplicationVersion("1.0.0")
        
        # 设置默认字体
        font = QFont("Segoe UI", 10)
        app.setFont(font)
        
        # 创建主窗口
        window = MainWindow()
        
        # 如果指定了项目文件，打开它
        if args.project:
            logger.info(f"打开项目: {args.project}")
            window.load_project(args.project)
        
        window.show()
        
        logger.info("ComputerAutomate 启动完成")
        
        # 运行事件循环
        exit_code = app.exec()
        logger.info(f"ComputerAutomate 退出，代码: {exit_code}")
        return exit_code
        
    except Exception as e:
        logger.exception(f"启动失败: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
