#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
企业级日志工具模块

特性:
- 文件日志轮转（按大小/时间）
- 结构化日志（JSON 格式）
- 异步日志写入
- 日志级别动态调整
- 敏感信息脱敏
- 执行追踪 ID
- 性能指标记录
"""

import logging
import logging.handlers
import sys
import os
import json
import uuid
import re
import threading
import queue
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field, asdict
from enum import Enum
from contextlib import contextmanager
import time

# 日志目录
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# 敏感信息正则模式
SENSITIVE_PATTERNS = [
    (re.compile(r'password["\s:=]+["\']?[\w@#$%^&*]+["\']?', re.I), 'password=***'),
    (re.compile(r'token["\s:=]+["\']?[\w\-._]+["\']?', re.I), 'token=***'),
    (re.compile(r'api[_-]?key["\s:=]+["\']?[\w\-]+["\']?', re.I), 'api_key=***'),
    (re.compile(r'secret["\s:=]+["\']?[\w\-]+["\']?', re.I), 'secret=***'),
]


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


class SensitiveFilter(logging.Filter):
    """敏感信息过滤器"""
    
    def filter(self, record: logging.LogRecord) -> bool:
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            for pattern, replacement in SENSITIVE_PATTERNS:
                record.msg = pattern.sub(replacement, record.msg)
        return True


class JsonFormatter(logging.Formatter):
    """JSON 格式化器"""
    
    def __init__(self, include_extra: bool = True):
        super().__init__()
        self.include_extra = include_extra
    
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # 添加追踪 ID
        if hasattr(record, 'trace_id'):
            log_data["trace_id"] = record.trace_id
        
        # 添加额外字段
        if self.include_extra:
            for key in ['execution_id', 'module_name', 'duration_ms', 'user_action']:
                if hasattr(record, key):
                    log_data[key] = getattr(record, key)
        
        # 添加异常信息
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False)


class ColoredFormatter(logging.Formatter):
    """彩色控制台格式化器"""
    
    COLORS = {
        'DEBUG': '\033[36m',     # 青色
        'INFO': '\033[32m',      # 绿色
        'WARNING': '\033[33m',   # 黄色
        'ERROR': '\033[31m',     # 红色
        'CRITICAL': '\033[35m',  # 紫色
    }
    RESET = '\033[0m'
    
    def __init__(self, fmt: str = None, datefmt: str = None, use_color: bool = True):
        super().__init__(fmt, datefmt)
        self.use_color = use_color and sys.stdout.isatty()
    
    def format(self, record: logging.LogRecord) -> str:
        if self.use_color:
            color = self.COLORS.get(record.levelname, '')
            record.levelname = f"{color}{record.levelname}{self.RESET}"
        return super().format(record)


class AsyncLogHandler(logging.Handler):
    """异步日志处理器"""
    
    def __init__(self, handler: logging.Handler):
        super().__init__()
        self._handler = handler
        self._queue: queue.Queue = queue.Queue(maxsize=10000)
        self._thread = threading.Thread(target=self._process_logs, daemon=True)
        self._running = True
        self._thread.start()
    
    def emit(self, record: logging.LogRecord):
        try:
            self._queue.put_nowait(record)
        except queue.Full:
            # 队列满时直接写入，避免丢失
            self._handler.emit(record)
    
    def _process_logs(self):
        while self._running:
            try:
                record = self._queue.get(timeout=1)
                self._handler.emit(record)
            except queue.Empty:
                continue
            except Exception:
                pass
    
    def close(self):
        self._running = False
        self._thread.join(timeout=2)
        # 处理剩余日志
        while not self._queue.empty():
            try:
                record = self._queue.get_nowait()
                self._handler.emit(record)
            except queue.Empty:
                break
        self._handler.close()
        super().close()


# 全局追踪 ID 存储
_trace_id_local = threading.local()


def get_trace_id() -> str:
    """获取当前追踪 ID"""
    if not hasattr(_trace_id_local, 'trace_id'):
        _trace_id_local.trace_id = str(uuid.uuid4())[:8]
    return _trace_id_local.trace_id


def set_trace_id(trace_id: str = None):
    """设置追踪 ID"""
    _trace_id_local.trace_id = trace_id or str(uuid.uuid4())[:8]


@contextmanager
def trace_context(trace_id: str = None):
    """追踪上下文管理器"""
    old_id = getattr(_trace_id_local, 'trace_id', None)
    set_trace_id(trace_id)
    try:
        yield get_trace_id()
    finally:
        if old_id:
            _trace_id_local.trace_id = old_id
        elif hasattr(_trace_id_local, 'trace_id'):
            del _trace_id_local.trace_id


class TraceIdFilter(logging.Filter):
    """追踪 ID 过滤器"""
    
    def filter(self, record: logging.LogRecord) -> bool:
        record.trace_id = get_trace_id()
        return True


def setup_logger(
    level: int = logging.INFO,
    log_file: str = "app.log",
    json_log_file: str = "app.json.log",
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
    enable_console: bool = True,
    enable_file: bool = True,
    enable_json: bool = True,
    async_logging: bool = True
) -> logging.Logger:
    """
    设置企业级日志配置
    
    Args:
        level: 日志级别
        log_file: 普通日志文件名
        json_log_file: JSON 日志文件名
        max_bytes: 单个日志文件最大大小
        backup_count: 保留的备份文件数量
        enable_console: 是否启用控制台输出
        enable_file: 是否启用文件日志
        enable_json: 是否启用 JSON 格式日志
        async_logging: 是否启用异步日志
    
    Returns:
        配置好的根日志器
    """
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    
    # 清除现有处理器
    root_logger.handlers.clear()
    
    # 添加过滤器
    sensitive_filter = SensitiveFilter()
    trace_filter = TraceIdFilter()
    
    # 控制台处理器
    if enable_console:
        console_formatter = ColoredFormatter(
            fmt='%(asctime)s │ %(levelname)-8s │ %(name)-20s │ %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(level)
        console_handler.addFilter(sensitive_filter)
        console_handler.addFilter(trace_filter)
        root_logger.addHandler(console_handler)
    
    # 文件处理器（轮转）
    if enable_file:
        file_formatter = logging.Formatter(
            fmt='%(asctime)s | %(levelname)-8s | [%(trace_id)s] | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler = logging.handlers.RotatingFileHandler(
            LOG_DIR / log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(level)
        file_handler.addFilter(sensitive_filter)
        file_handler.addFilter(trace_filter)
        
        if async_logging:
            file_handler = AsyncLogHandler(file_handler)
        
        root_logger.addHandler(file_handler)
    
    # JSON 日志处理器
    if enable_json:
        json_formatter = JsonFormatter()
        json_handler = logging.handlers.RotatingFileHandler(
            LOG_DIR / json_log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        json_handler.setFormatter(json_formatter)
        json_handler.setLevel(level)
        json_handler.addFilter(sensitive_filter)
        json_handler.addFilter(trace_filter)
        
        if async_logging:
            json_handler = AsyncLogHandler(json_handler)
        
        root_logger.addHandler(json_handler)
    
    # 降低第三方库日志级别
    for lib in ['PIL', 'PyQt6', 'urllib3', 'asyncio']:
        logging.getLogger(lib).setLevel(logging.WARNING)
    
    return root_logger


def get_logger(name: str) -> logging.Logger:
    """获取命名日志器"""
    return logging.getLogger(name)


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: str
    level: str
    module: str
    action: str
    status: str
    message: str
    duration_ms: Optional[float] = None
    trace_id: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)


class ExecutionLogger:
    """
    执行日志记录器
    
    提供结构化的执行日志记录，支持：
    - 执行追踪
    - 性能计时
    - 日志导出
    """
    
    def __init__(self, execution_id: str = None):
        self.execution_id = execution_id or str(uuid.uuid4())[:8]
        self.logger = logging.getLogger('Execution')
        self.logs: List[LogEntry] = []
        self._timers: Dict[str, float] = {}
        self._lock = threading.Lock()
    
    def start_timer(self, name: str):
        """开始计时"""
        self._timers[name] = time.perf_counter()
    
    def stop_timer(self, name: str) -> float:
        """停止计时并返回耗时（毫秒）"""
        if name in self._timers:
            duration = (time.perf_counter() - self._timers[name]) * 1000
            del self._timers[name]
            return round(duration, 2)
        return 0
    
    def log(
        self, 
        module_name: str, 
        action: str, 
        status: str, 
        message: str = "",
        duration_ms: float = None,
        **extra
    ):
        """
        记录执行日志
        
        Args:
            module_name: 模块名称
            action: 执行动作
            status: 状态 (success/error/warning/info)
            message: 附加消息
            duration_ms: 执行耗时（毫秒）
            **extra: 额外字段
        """
        entry = LogEntry(
            timestamp=datetime.now().isoformat(),
            level=status.upper(),
            module=module_name,
            action=action,
            status=status,
            message=message,
            duration_ms=duration_ms,
            trace_id=get_trace_id(),
            extra=extra
        )
        
        with self._lock:
            self.logs.append(entry)
        
        # 同时写入标准日志
        log_msg = f"[{self.execution_id}] [{module_name}] {action}: {message}"
        if duration_ms is not None:
            log_msg += f" ({duration_ms:.2f}ms)"
        
        extra_data = {
            'execution_id': self.execution_id,
            'module_name': module_name,
            'duration_ms': duration_ms
        }
        
        if status == 'error':
            self.logger.error(log_msg, extra=extra_data)
        elif status == 'warning':
            self.logger.warning(log_msg, extra=extra_data)
        elif status == 'success':
            self.logger.info(log_msg, extra=extra_data)
        else:
            self.logger.debug(log_msg, extra=extra_data)
    
    @contextmanager
    def timed_operation(self, module_name: str, action: str):
        """
        计时操作上下文管理器
        
        Usage:
            with exec_logger.timed_operation("MouseClick", "execute"):
                # 执行操作
                pass
        """
        start = time.perf_counter()
        error = None
        try:
            yield
        except Exception as e:
            error = e
            raise
        finally:
            duration = (time.perf_counter() - start) * 1000
            if error:
                self.log(module_name, action, "error", str(error), duration)
            else:
                self.log(module_name, action, "success", "", duration)
    
    def clear(self):
        """清空日志"""
        with self._lock:
            self.logs.clear()
        self._timers.clear()
    
    def get_logs(self) -> List[Dict]:
        """获取所有日志（字典格式）"""
        with self._lock:
            return [asdict(log) for log in self.logs]
    
    def get_summary(self) -> Dict[str, Any]:
        """获取执行摘要"""
        with self._lock:
            total = len(self.logs)
            success = sum(1 for log in self.logs if log.status == 'success')
            errors = sum(1 for log in self.logs if log.status == 'error')
            warnings = sum(1 for log in self.logs if log.status == 'warning')
            
            durations = [log.duration_ms for log in self.logs if log.duration_ms]
            avg_duration = sum(durations) / len(durations) if durations else 0
            total_duration = sum(durations)
            
            return {
                "execution_id": self.execution_id,
                "total_operations": total,
                "success_count": success,
                "error_count": errors,
                "warning_count": warnings,
                "success_rate": f"{(success/total*100):.1f}%" if total > 0 else "N/A",
                "total_duration_ms": round(total_duration, 2),
                "avg_duration_ms": round(avg_duration, 2)
            }
    
    def export_json(self, filepath: str):
        """导出日志为 JSON 文件"""
        data = {
            "execution_id": self.execution_id,
            "exported_at": datetime.now().isoformat(),
            "summary": self.get_summary(),
            "logs": self.get_logs()
        }
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def export_csv(self, filepath: str):
        """导出日志为 CSV 文件"""
        import csv
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'level', 'module', 'action', 'status', 'message', 'duration_ms'])
            for log in self.logs:
                writer.writerow([
                    log.timestamp, log.level, log.module, 
                    log.action, log.status, log.message, log.duration_ms
                ])


class PerformanceMonitor:
    """性能监控器"""
    
    def __init__(self):
        self.logger = logging.getLogger('Performance')
        self._metrics: Dict[str, List[float]] = {}
        self._lock = threading.Lock()
    
    def record(self, metric_name: str, value: float):
        """记录指标"""
        with self._lock:
            if metric_name not in self._metrics:
                self._metrics[metric_name] = []
            self._metrics[metric_name].append(value)
    
    @contextmanager
    def measure(self, metric_name: str):
        """测量执行时间"""
        start = time.perf_counter()
        try:
            yield
        finally:
            duration = (time.perf_counter() - start) * 1000
            self.record(metric_name, duration)
    
    def get_stats(self, metric_name: str) -> Dict[str, float]:
        """获取指标统计"""
        with self._lock:
            values = self._metrics.get(metric_name, [])
        
        if not values:
            return {}
        
        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "total": sum(values)
        }
    
    def report(self):
        """输出性能报告"""
        self.logger.info("=" * 50)
        self.logger.info("性能报告")
        self.logger.info("=" * 50)
        
        with self._lock:
            for name, values in self._metrics.items():
                stats = self.get_stats(name)
                self.logger.info(
                    f"{name}: count={stats['count']}, "
                    f"avg={stats['avg']:.2f}ms, "
                    f"min={stats['min']:.2f}ms, "
                    f"max={stats['max']:.2f}ms"
                )


# 全局性能监控器实例
performance_monitor = PerformanceMonitor()
