#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
执行引擎
负责按顺序执行模块
"""

import logging
import time
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum

from modules.base_module import BaseModule
from .connection_engine import ConnectionEngine
from utils.logger import (
    ExecutionLogger, 
    trace_context, 
    get_logger,
    performance_monitor
)

logger = get_logger(__name__)


class ExecutionState(Enum):
    """执行状态"""
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class ExecutionContext:
    """执行上下文"""
    variables: Dict[str, any] = None
    loop_stack: List[dict] = None
    current_index: int = 0
    
    def __post_init__(self):
        if self.variables is None:
            self.variables = {}
        if self.loop_stack is None:
            self.loop_stack = []


class ExecutionEngine:
    """
    执行引擎
    按拓扑顺序执行模块
    """
    
    def __init__(self, connection_engine: ConnectionEngine):
        self._connection_engine = connection_engine
        self._modules: Dict[str, BaseModule] = {}
        self._state = ExecutionState.IDLE
        self._context = ExecutionContext()
        self._exec_logger: Optional[ExecutionLogger] = None
        self._stop_requested = False
        
        # 回调函数
        self._on_module_start: Optional[Callable[[str], None]] = None
        self._on_module_complete: Optional[Callable[[str, bool], None]] = None
        self._on_state_change: Optional[Callable[[ExecutionState], None]] = None
        self._on_log: Optional[Callable[[str], None]] = None
    
    def set_modules(self, modules: Dict[str, BaseModule]):
        """设置模块字典"""
        self._modules = modules
    
    def set_callbacks(self, 
                      on_module_start: Callable[[str], None] = None,
                      on_module_complete: Callable[[str, bool], None] = None,
                      on_state_change: Callable[[ExecutionState], None] = None,
                      on_log: Callable[[str], None] = None):
        """设置回调函数"""
        self._on_module_start = on_module_start
        self._on_module_complete = on_module_complete
        self._on_state_change = on_state_change
        self._on_log = on_log
    
    def run(self) -> bool:
        """
        运行所有模块
        
        Returns:
            是否执行成功
        """
        if self._state == ExecutionState.RUNNING:
            logger.warning("执行引擎已在运行中")
            return False
        
        # 创建新的执行日志器（带唯一执行 ID）
        self._exec_logger = ExecutionLogger()
        
        # 使用追踪上下文
        with trace_context(self._exec_logger.execution_id):
            return self._run_internal()
    
    def _run_internal(self) -> bool:
        """内部执行逻辑"""
        self._stop_requested = False
        self._set_state(ExecutionState.RUNNING)
        self._context = ExecutionContext()
        
        try:
            # 获取执行顺序
            module_ids = list(self._modules.keys())
            execution_order = self._connection_engine.get_execution_order(module_ids)
            
            total_modules = len(execution_order)
            self._log(f"开始执行，共 {total_modules} 个模块")
            self._exec_logger.log("Engine", "start", "info", 
                                  f"开始执行 {total_modules} 个模块",
                                  module_count=total_modules)
            
            execution_start = time.perf_counter()
            
            # 执行模块
            i = 0
            while i < len(execution_order):
                if self._stop_requested:
                    self._log("执行被用户停止")
                    self._exec_logger.log("Engine", "stop", "warning", "用户停止执行")
                    self._set_state(ExecutionState.STOPPED)
                    return False
                
                module_id = execution_order[i]
                module = self._modules.get(module_id)
                
                if not module:
                    logger.error(f"模块不存在: {module_id}")
                    i += 1
                    continue
                
                # 通知模块开始
                if self._on_module_start:
                    self._on_module_start(module_id)
                
                self._log(f"执行模块: {module.name} ({i+1}/{total_modules})")
                
                # 使用计时上下文执行模块
                with self._exec_logger.timed_operation(module.name, "execute"):
                    with performance_monitor.measure(f"module.{module.MODULE_TYPE}"):
                        success = self._execute_module(module)
                
                # 通知模块完成
                if self._on_module_complete:
                    self._on_module_complete(module_id, success)
                
                if not success:
                    self._set_state(ExecutionState.ERROR)
                    self._log_summary(False, time.perf_counter() - execution_start)
                    return False
                
                # 处理循环逻辑
                i = self._handle_loop_logic(module, i, execution_order)
                i += 1
            
            total_time = time.perf_counter() - execution_start
            self._log(f"执行完成，耗时 {total_time*1000:.2f}ms")
            self._set_state(ExecutionState.COMPLETED)
            self._log_summary(True, total_time)
            return True
            
        except Exception as e:
            logger.exception(f"执行出错: {e}")
            self._log(f"执行出错: {e}")
            self._exec_logger.log("Engine", "error", "error", str(e))
            self._set_state(ExecutionState.ERROR)
            return False
    
    def _log_summary(self, success: bool, duration: float):
        """记录执行摘要"""
        summary = self._exec_logger.get_summary()
        logger.info("=" * 50)
        logger.info("执行摘要")
        logger.info(f"  执行 ID: {summary['execution_id']}")
        logger.info(f"  状态: {'成功' if success else '失败'}")
        logger.info(f"  总操作数: {summary['total_operations']}")
        logger.info(f"  成功: {summary['success_count']}, 失败: {summary['error_count']}")
        logger.info(f"  成功率: {summary['success_rate']}")
        logger.info(f"  总耗时: {duration*1000:.2f}ms")
        logger.info("=" * 50)
    
    def stop(self):
        """停止执行"""
        self._stop_requested = True
        self._log("正在停止执行...")
    
    def _execute_module(self, module: BaseModule) -> bool:
        """执行单个模块"""
        try:
            return module.execute(self._context)
        except Exception as e:
            logger.exception(f"模块执行异常: {module.name}")
            self._log(f"模块 {module.name} 执行异常: {e}")
            return False
    
    def _handle_loop_logic(self, module: BaseModule, current_index: int, 
                           execution_order: List[str]) -> int:
        """处理循环逻辑"""
        from modules.flow_modules import LoopStartModule, LoopEndModule
        
        if isinstance(module, LoopStartModule):
            # 检查是否已经在此循环中（避免重复压栈）
            # 通过检查栈顶是否是同一个循环来判断
            if self._context.loop_stack:
                top_loop = self._context.loop_stack[-1]
                if top_loop.get("loop_id") == module.id:
                    # 已经在此循环中，不需要再次压栈
                    return current_index
            
            # 首次进入循环，记录循环开始位置
            loop_count = module.parameters.get("count", 1)
            self._context.loop_stack.append({
                "loop_id": module.id,  # 使用模块 ID 标识循环
                "start_index": current_index,
                "count": loop_count,
                "current": 0
            })
            self._exec_logger.log(module.name, "loop_start", "info", 
                                  f"开始循环，次数={loop_count}")
        
        elif isinstance(module, LoopEndModule):
            if self._context.loop_stack:
                loop_info = self._context.loop_stack[-1]
                loop_info["current"] += 1
                
                if loop_info["current"] < loop_info["count"]:
                    # 继续循环，返回到循环开始后的第一个模块
                    # 注意：跳回 start_index，外层 +1 后会执行 start_index+1 的模块
                    self._exec_logger.log(module.name, "loop_continue", "info",
                                          f"循环 {loop_info['current']}/{loop_info['count']}")
                    return loop_info["start_index"]  # 跳回循环开始，下次会跳过 LoopStart
                else:
                    # 循环结束
                    self._exec_logger.log(module.name, "loop_end", "info", "循环结束")
                    self._context.loop_stack.pop()
        
        return current_index
    
    def _set_state(self, state: ExecutionState):
        """设置执行状态"""
        old_state = self._state
        self._state = state
        logger.debug(f"状态变更: {old_state.value} -> {state.value}")
        if self._on_state_change:
            self._on_state_change(state)
    
    def _log(self, message: str):
        """记录日志"""
        logger.info(message)
        if self._on_log:
            self._on_log(message)
    
    @property
    def state(self) -> ExecutionState:
        """获取当前状态"""
        return self._state
    
    @property
    def context(self) -> ExecutionContext:
        """获取执行上下文"""
        return self._context
    
    def get_logs(self) -> List[dict]:
        """获取执行日志"""
        if self._exec_logger:
            return self._exec_logger.get_logs()
        return []
    
    def get_execution_summary(self) -> dict:
        """获取执行摘要"""
        if self._exec_logger:
            return self._exec_logger.get_summary()
        return {}
    
    def export_logs(self, filepath: str, format: str = "json"):
        """
        导出执行日志
        
        Args:
            filepath: 导出路径
            format: 格式 (json/csv)
        """
        if not self._exec_logger:
            logger.warning("没有可导出的日志")
            return
        
        if format == "csv":
            self._exec_logger.export_csv(filepath)
        else:
            self._exec_logger.export_json(filepath)
        
        logger.info(f"日志已导出: {filepath}")
