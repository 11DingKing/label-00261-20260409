#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
日志系统测试用例
"""

import pytest
import logging
import json
import tempfile
import os
import time
import threading
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.logger import (
    setup_logger, get_logger, get_trace_id, set_trace_id, trace_context,
    ExecutionLogger, PerformanceMonitor, SensitiveFilter, JsonFormatter,
    ColoredFormatter, LogLevel, LOG_DIR
)


class TestLoggerSetup:
    """日志设置测试"""
    
    def test_setup_logger_returns_logger(self):
        """测试 setup_logger 返回日志器"""
        logger = setup_logger(level=logging.DEBUG, enable_file=False, enable_json=False)
        assert isinstance(logger, logging.Logger)
    
    def test_setup_logger_with_all_handlers(self):
        """测试启用所有处理器"""
        with tempfile.TemporaryDirectory() as tmpdir:
            original_log_dir = LOG_DIR
            # 临时修改日志目录
            import utils.logger as logger_module
            logger_module.LOG_DIR = Path(tmpdir)
            
            logger = setup_logger(
                level=logging.INFO,
                log_file="test.log",
                json_log_file="test.json.log",
                enable_console=True,
                enable_file=True,
                enable_json=True,
                async_logging=False
            )
            
            # 写入测试日志
            logger.info("测试消息")
            
            # 验证文件创建
            assert (Path(tmpdir) / "test.log").exists()
            assert (Path(tmpdir) / "test.json.log").exists()
            
            logger_module.LOG_DIR = original_log_dir
    
    def test_log_levels(self):
        """测试日志级别"""
        assert LogLevel.DEBUG.value == logging.DEBUG
        assert LogLevel.INFO.value == logging.INFO
        assert LogLevel.WARNING.value == logging.WARNING
        assert LogLevel.ERROR.value == logging.ERROR
        assert LogLevel.CRITICAL.value == logging.CRITICAL


class TestTraceId:
    """追踪 ID 测试"""
    
    def test_set_and_get_trace_id(self):
        """测试设置和获取追踪 ID"""
        set_trace_id("test123")
        assert get_trace_id() == "test123"
    
    def test_auto_generate_trace_id(self):
        """测试自动生成追踪 ID"""
        set_trace_id()
        trace_id = get_trace_id()
        assert trace_id is not None
        assert len(trace_id) == 8
    
    def test_trace_context_manager(self):
        """测试追踪上下文管理器"""
        set_trace_id("original")
        
        with trace_context("context123") as tid:
            assert tid == "context123"
            assert get_trace_id() == "context123"
        
        # 上下文结束后恢复原值
        assert get_trace_id() == "original"
    
    def test_trace_id_thread_isolation(self):
        """测试追踪 ID 线程隔离"""
        results = {}
        
        def thread_func(name, trace_id):
            set_trace_id(trace_id)
            time.sleep(0.01)
            results[name] = get_trace_id()
        
        t1 = threading.Thread(target=thread_func, args=("t1", "trace_t1"))
        t2 = threading.Thread(target=thread_func, args=("t2", "trace_t2"))
        
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        
        assert results["t1"] == "trace_t1"
        assert results["t2"] == "trace_t2"


class TestSensitiveFilter:
    """敏感信息过滤测试"""
    
    def test_filter_password(self):
        """测试过滤密码"""
        filter = SensitiveFilter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg='password="secret123"', args=(), exc_info=None
        )
        filter.filter(record)
        assert "secret123" not in record.msg
        assert "password=***" in record.msg
    
    def test_filter_token(self):
        """测试过滤 token"""
        filter = SensitiveFilter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg='token: abc-xyz-123', args=(), exc_info=None
        )
        filter.filter(record)
        assert "abc-xyz-123" not in record.msg
    
    def test_filter_api_key(self):
        """测试过滤 API Key"""
        filter = SensitiveFilter()
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg='api_key="my-secret-key"', args=(), exc_info=None
        )
        filter.filter(record)
        assert "my-secret-key" not in record.msg


class TestJsonFormatter:
    """JSON 格式化器测试"""
    
    def test_format_basic_record(self):
        """测试基本记录格式化"""
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test.module", level=logging.INFO, pathname="test.py",
            lineno=42, msg="测试消息", args=(), exc_info=None
        )
        record.funcName = "test_func"
        record.module = "test"
        
        output = formatter.format(record)
        data = json.loads(output)
        
        assert data["level"] == "INFO"
        assert data["logger"] == "test.module"
        assert data["message"] == "测试消息"
        assert data["line"] == 42
        assert data["function"] == "test_func"
    
    def test_format_with_extra_fields(self):
        """测试带额外字段的格式化"""
        formatter = JsonFormatter(include_extra=True)
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="测试", args=(), exc_info=None
        )
        record.funcName = "test"
        record.module = "test"
        record.execution_id = "exec123"
        record.duration_ms = 150.5
        
        output = formatter.format(record)
        data = json.loads(output)
        
        assert data["execution_id"] == "exec123"
        assert data["duration_ms"] == 150.5


class TestExecutionLogger:
    """执行日志记录器测试"""
    
    def test_create_execution_logger(self):
        """测试创建执行日志器"""
        exec_logger = ExecutionLogger()
        assert exec_logger.execution_id is not None
        assert len(exec_logger.execution_id) == 8
    
    def test_create_with_custom_id(self):
        """测试使用自定义 ID 创建"""
        exec_logger = ExecutionLogger(execution_id="custom01")
        assert exec_logger.execution_id == "custom01"
    
    def test_log_operation(self):
        """测试记录操作"""
        exec_logger = ExecutionLogger()
        exec_logger.log("MouseClick", "execute", "success", "点击完成", duration_ms=50.0)
        
        logs = exec_logger.get_logs()
        assert len(logs) == 1
        assert logs[0]["module"] == "MouseClick"
        assert logs[0]["action"] == "execute"
        assert logs[0]["status"] == "success"
        assert logs[0]["duration_ms"] == 50.0
    
    def test_timer_operations(self):
        """测试计时操作"""
        exec_logger = ExecutionLogger()
        
        exec_logger.start_timer("test_op")
        time.sleep(0.05)  # 50ms
        duration = exec_logger.stop_timer("test_op")
        
        assert duration >= 45  # 允许一些误差
        assert duration < 100
    
    def test_timed_operation_context(self):
        """测试计时上下文管理器"""
        exec_logger = ExecutionLogger()
        
        with exec_logger.timed_operation("TestModule", "process"):
            time.sleep(0.02)
        
        logs = exec_logger.get_logs()
        assert len(logs) == 1
        assert logs[0]["status"] == "success"
        assert logs[0]["duration_ms"] >= 15
    
    def test_timed_operation_with_error(self):
        """测试计时上下文管理器处理错误"""
        exec_logger = ExecutionLogger()
        
        with pytest.raises(ValueError):
            with exec_logger.timed_operation("TestModule", "fail"):
                raise ValueError("测试错误")
        
        logs = exec_logger.get_logs()
        assert len(logs) == 1
        assert logs[0]["status"] == "error"
        assert "测试错误" in logs[0]["message"]
    
    def test_get_summary(self):
        """测试获取执行摘要"""
        exec_logger = ExecutionLogger()
        exec_logger.log("Module1", "exec", "success", "", duration_ms=100)
        exec_logger.log("Module2", "exec", "success", "", duration_ms=200)
        exec_logger.log("Module3", "exec", "error", "失败", duration_ms=50)
        
        summary = exec_logger.get_summary()
        
        assert summary["total_operations"] == 3
        assert summary["success_count"] == 2
        assert summary["error_count"] == 1
        assert summary["total_duration_ms"] == 350
    
    def test_clear_logs(self):
        """测试清空日志"""
        exec_logger = ExecutionLogger()
        exec_logger.log("Test", "action", "success", "")
        exec_logger.log("Test", "action", "success", "")
        
        assert len(exec_logger.get_logs()) == 2
        
        exec_logger.clear()
        assert len(exec_logger.get_logs()) == 0
    
    def test_export_json(self):
        """测试导出 JSON"""
        exec_logger = ExecutionLogger(execution_id="export01")
        exec_logger.log("Module", "action", "success", "测试", duration_ms=100)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            filepath = f.name
        
        try:
            exec_logger.export_json(filepath)
            
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            assert data["execution_id"] == "export01"
            assert "summary" in data
            assert "logs" in data
            assert len(data["logs"]) == 1
        finally:
            os.unlink(filepath)
    
    def test_export_csv(self):
        """测试导出 CSV"""
        exec_logger = ExecutionLogger()
        exec_logger.log("Module1", "action1", "success", "消息1", duration_ms=100)
        exec_logger.log("Module2", "action2", "error", "消息2", duration_ms=200)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            filepath = f.name
        
        try:
            exec_logger.export_csv(filepath)
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            assert "Module1" in content
            assert "Module2" in content
            assert "success" in content
            assert "error" in content
        finally:
            os.unlink(filepath)


class TestPerformanceMonitor:
    """性能监控器测试"""
    
    def test_record_metric(self):
        """测试记录指标"""
        monitor = PerformanceMonitor()
        monitor.record("test_metric", 100.0)
        monitor.record("test_metric", 200.0)
        
        stats = monitor.get_stats("test_metric")
        assert stats["count"] == 2
        assert stats["min"] == 100.0
        assert stats["max"] == 200.0
        assert stats["avg"] == 150.0
    
    def test_measure_context(self):
        """测试测量上下文管理器"""
        monitor = PerformanceMonitor()
        
        with monitor.measure("operation"):
            time.sleep(0.02)
        
        stats = monitor.get_stats("operation")
        assert stats["count"] == 1
        assert stats["avg"] >= 15  # 允许误差
    
    def test_empty_stats(self):
        """测试空指标统计"""
        monitor = PerformanceMonitor()
        stats = monitor.get_stats("nonexistent")
        assert stats == {}
    
    def test_thread_safety(self):
        """测试线程安全"""
        monitor = PerformanceMonitor()
        
        def record_values():
            for i in range(100):
                monitor.record("concurrent", float(i))
        
        threads = [threading.Thread(target=record_values) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        
        stats = monitor.get_stats("concurrent")
        assert stats["count"] == 500


class TestColoredFormatter:
    """彩色格式化器测试"""
    
    def test_format_without_color(self):
        """测试无颜色格式化"""
        formatter = ColoredFormatter(
            fmt='%(levelname)s - %(message)s',
            use_color=False
        )
        record = logging.LogRecord(
            name="test", level=logging.INFO, pathname="", lineno=0,
            msg="测试消息", args=(), exc_info=None
        )
        
        output = formatter.format(record)
        assert "INFO" in output
        assert "测试消息" in output
        # 不应包含 ANSI 转义码
        assert "\033[" not in output


class TestGetLogger:
    """获取日志器测试"""
    
    def test_get_named_logger(self):
        """测试获取命名日志器"""
        logger = get_logger("my.module")
        assert logger.name == "my.module"
    
    def test_same_name_returns_same_logger(self):
        """测试相同名称返回相同日志器"""
        logger1 = get_logger("same.name")
        logger2 = get_logger("same.name")
        assert logger1 is logger2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
