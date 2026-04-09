#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
执行引擎
负责按顺序执行模块
"""

import logging
import time
import copy
import asyncio
import threading
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_EXCEPTION
from typing import Dict, List, Optional, Callable, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from modules.base_module import BaseModule
from modules.flow_modules import ParallelModule, ParallelBranch, MergeStrategy, FailureStrategy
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
    variables: Dict[str, Any] = None
    loop_stack: List[dict] = None
    current_index: int = 0
    branch_id: Optional[str] = None
    
    def __post_init__(self):
        if self.variables is None:
            self.variables = {}
        if self.loop_stack is None:
            self.loop_stack = []
    
    def deep_copy(self) -> 'ExecutionContext':
        """创建深拷贝"""
        return ExecutionContext(
            variables=copy.deepcopy(self.variables),
            loop_stack=copy.deepcopy(self.loop_stack),
            current_index=self.current_index,
            branch_id=self.branch_id
        )
    
    def merge_from(self, other: 'ExecutionContext', strategy: MergeStrategy = MergeStrategy.OVERWRITE):
        """
        从另一个上下文合并变量
        
        Args:
            other: 源上下文
            strategy: 合并策略
                - OVERWRITE: 覆盖模式，other 的变量覆盖当前变量
                - APPEND: 追加模式，对于列表类型追加，其他类型覆盖
        """
        if strategy == MergeStrategy.OVERWRITE:
            self.variables.update(copy.deepcopy(other.variables))
        elif strategy == MergeStrategy.APPEND:
            for key, value in other.variables.items():
                if key in self.variables:
                    current_value = self.variables[key]
                    if isinstance(current_value, list) and isinstance(value, list):
                        self.variables[key] = current_value + copy.deepcopy(value)
                    elif isinstance(current_value, dict) and isinstance(value, dict):
                        self.variables[key].update(copy.deepcopy(value))
                    else:
                        self.variables[key] = copy.deepcopy(value)
                else:
                    self.variables[key] = copy.deepcopy(value)


@dataclass
class BranchExecutionResult:
    """分支执行结果"""
    branch_id: str
    success: bool
    context: Optional[ExecutionContext] = None
    error: Optional[str] = None
    retry_count: int = 0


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
        self._branch_stop_requested: Dict[str, bool] = {}
        
        # 回调函数
        self._on_module_start: Optional[Callable[[str], None]] = None
        self._on_module_complete: Optional[Callable[[str, bool], None]] = None
        self._on_state_change: Optional[Callable[[ExecutionState], None]] = None
        self._on_log: Optional[Callable[[str], None]] = None
        
        # 并行执行相关回调
        self._on_branch_start: Optional[Callable[[str, str], None]] = None
        self._on_branch_complete: Optional[Callable[[str, str, bool], None]] = None
        self._on_branch_status: Optional[Callable[[str, str, str], None]] = None
    
    def set_modules(self, modules: Dict[str, BaseModule]):
        """设置模块字典"""
        self._modules = modules
    
    def set_callbacks(self, 
                      on_module_start: Callable[[str], None] = None,
                      on_module_complete: Callable[[str, bool], None] = None,
                      on_state_change: Callable[[ExecutionState], None] = None,
                      on_log: Callable[[str], None] = None,
                      on_branch_start: Callable[[str, str], None] = None,
                      on_branch_complete: Callable[[str, str, bool], None] = None,
                      on_branch_status: Callable[[str, str, str], None] = None):
        """设置回调函数"""
        self._on_module_start = on_module_start
        self._on_module_complete = on_module_complete
        self._on_state_change = on_state_change
        self._on_log = on_log
        self._on_branch_start = on_branch_start
        self._on_branch_complete = on_branch_complete
        self._on_branch_status = on_branch_status
    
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
    
    def _get_parallel_branch_module_ids(self) -> set:
        """获取所有属于并行分支的模块ID集合"""
        branch_module_ids = set()
        
        for module in self._modules.values():
            if isinstance(module, ParallelModule):
                for branch in module.branches.values():
                    for module_id in branch.module_ids:
                        branch_module_ids.add(module_id)
        
        return branch_module_ids
    
    def _run_internal(self) -> bool:
        """内部执行逻辑"""
        self._stop_requested = False
        self._branch_stop_requested = {}
        self._set_state(ExecutionState.RUNNING)
        self._context = ExecutionContext()
        
        try:
            # 获取执行顺序
            module_ids = list(self._modules.keys())
            execution_order = self._connection_engine.get_execution_order(module_ids)
            
            # 获取所有属于并行分支的模块ID，这些模块将在并行模块执行时处理
            # 不在主循环中执行
            branch_module_ids = self._get_parallel_branch_module_ids()
            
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
                
                # 检查是否是并行模块
                if isinstance(module, ParallelModule):
                    # 执行并行模块
                    success = self._execute_parallel_module(module)
                    
                    # 通知模块完成
                    if self._on_module_complete:
                        self._on_module_complete(module_id, success)
                    
                    if not success:
                        self._set_state(ExecutionState.ERROR)
                        self._log_summary(False, time.perf_counter() - execution_start)
                        return False
                elif module_id in branch_module_ids:
                    # 这个模块属于某个并行分支，已经在并行模块执行时处理过了
                    # 跳过，不重复执行
                    self._log(f"跳过模块 {module.name}，属于并行分支")
                else:
                    # 普通模块执行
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
    
    def _execute_parallel_module(self, parallel_module: ParallelModule) -> bool:
        """
        执行并行模块
        
        Args:
            parallel_module: 并行模块实例
            
        Returns:
            是否执行成功
        """
        merge_strategy_str = parallel_module.get_parameter("merge_strategy", "overwrite")
        failure_strategy_str = parallel_module.get_parameter("failure_strategy", "fail_fast")
        max_retries = parallel_module.get_parameter("max_retries", 2)
        
        # 转换为枚举
        try:
            merge_strategy = MergeStrategy(merge_strategy_str)
        except ValueError:
            merge_strategy = MergeStrategy.OVERWRITE
        
        try:
            failure_strategy = FailureStrategy(failure_strategy_str)
        except ValueError:
            failure_strategy = FailureStrategy.FAIL_FAST
        
        branches = parallel_module.branches
        if not branches:
            self._log(f"并行模块 {parallel_module.name} 没有分支，跳过执行")
            return True
        
        self._log(f"开始执行并行模块: {parallel_module.name}, 分支数: {len(branches)}")
        self._log(f"  合并策略: {merge_strategy.value}")
        self._log(f"  失败策略: {failure_strategy.value}")
        
        # 准备分支执行
        branch_results: Dict[str, BranchExecutionResult] = {}
        branch_execution_order = self._get_branch_execution_order(parallel_module)
        
        # 使用线程池执行并行分支
        with ThreadPoolExecutor(max_workers=len(branches)) as executor:
            futures = {}
            
            for branch_id, branch in branches.items():
                # 重置分支状态
                parallel_module.set_branch_status(branch_id, "waiting")
                if self._on_branch_status:
                    self._on_branch_status(parallel_module.id, branch_id, "waiting")
                
                # 提交分支执行任务
                future = executor.submit(
                    self._execute_branch,
                    parallel_module,
                    branch_id,
                    branch_execution_order.get(branch_id, []),
                    max_retries if failure_strategy == FailureStrategy.RETRY else 0,
                    failure_strategy
                )
                futures[future] = branch_id
            
            # 等待所有分支完成或根据失败策略处理
            if failure_strategy == FailureStrategy.FAIL_FAST:
                # fail-fast: 等待第一个异常或所有完成
                done, not_done = wait(futures.keys(), return_when=FIRST_EXCEPTION)
                
                # 检查是否有失败
                for future in done:
                    branch_id = futures[future]
                    try:
                        result = future.result()
                        branch_results[branch_id] = result
                    except Exception as e:
                        self._log(f"分支 {branch_id} 执行失败: {e}")
                        # 取消其他未完成的分支
                        for f in not_done:
                            f.cancel()
                        return False
                
                # 等待剩余的分支
                for future in not_done:
                    branch_id = futures[future]
                    try:
                        result = future.result()
                        branch_results[branch_id] = result
                    except Exception as e:
                        self._log(f"分支 {branch_id} 执行失败: {e}")
                        return False
            else:
                # best-effort 或 retry: 等待所有分支完成
                for future in futures.keys():
                    branch_id = futures[future]
                    try:
                        result = future.result()
                        branch_results[branch_id] = result
                    except Exception as e:
                        self._log(f"分支 {branch_id} 执行异常: {e}")
                        branch_results[branch_id] = BranchExecutionResult(
                            branch_id=branch_id,
                            success=False,
                            error=str(e)
                        )
        
        # 检查执行结果
        all_success = True
        for branch_id, result in branch_results.items():
            if not result.success:
                all_success = False
                self._log(f"分支 {branch_id} 执行失败: {result.error}")
                
                if failure_strategy == FailureStrategy.FAIL_FAST:
                    return False
                elif failure_strategy == FailureStrategy.BEST_EFFORT:
                    # 继续执行，但记录失败
                    self._log(f"忽略失败分支 {branch_id}，继续执行")
                elif failure_strategy == FailureStrategy.RETRY:
                    # 已经在 _execute_branch 中重试了
                    pass
        
        # 合并分支结果到主上下文
        self._merge_branch_results(parallel_module, branch_results, merge_strategy)
        
        self._log(f"并行模块 {parallel_module.name} 执行完成")
        return all_success if failure_strategy == FailureStrategy.FAIL_FAST else True
    
    def _get_branch_execution_order(self, parallel_module: ParallelModule) -> Dict[str, List[str]]:
        """
        获取每个分支的执行顺序
        
        Args:
            parallel_module: 并行模块
            
        Returns:
            字典: branch_id -> [module_id, ...]
        """
        branch_order = {}
        
        for branch_id, branch in parallel_module.branches.items():
            module_ids = branch.module_ids
            if module_ids:
                # 使用连接引擎获取分支内的执行顺序
                order = self._connection_engine.get_execution_order(module_ids)
                branch_order[branch_id] = order
            else:
                branch_order[branch_id] = []
        
        return branch_order
    
    def _execute_branch(self, 
                        parallel_module: ParallelModule,
                        branch_id: str,
                        module_order: List[str],
                        max_retries: int,
                        failure_strategy: FailureStrategy) -> BranchExecutionResult:
        """
        执行单个分支（在线程中运行）
        
        Args:
            parallel_module: 并行模块
            branch_id: 分支ID
            module_order: 分支内模块执行顺序
            max_retries: 最大重试次数
            failure_strategy: 失败策略
            
        Returns:
            分支执行结果
        """
        branch = parallel_module.branches.get(branch_id)
        if not branch:
            return BranchExecutionResult(
                branch_id=branch_id,
                success=False,
                error="分支不存在"
            )
        
        retry_count = 0
        last_error = None
        
        while retry_count <= max_retries:
            # 创建分支上下文（深拷贝主上下文）
            branch_context = self._context.deep_copy()
            branch_context.branch_id = branch_id
            
            try:
                # 更新分支状态为运行中
                parallel_module.set_branch_status(branch_id, "running")
                if self._on_branch_start:
                    self._on_branch_start(parallel_module.id, branch_id)
                if self._on_branch_status:
                    self._on_branch_status(parallel_module.id, branch_id, "running")
                
                self._log(f"分支 {branch.name} ({branch_id}) 开始执行 (尝试 {retry_count + 1}/{max_retries + 1})")
                
                # 执行分支内的模块
                for module_id in module_order:
                    if self._stop_requested or self._branch_stop_requested.get(branch_id, False):
                        self._log(f"分支 {branch_id} 被停止")
                        return BranchExecutionResult(
                            branch_id=branch_id,
                            success=False,
                            error="被用户停止",
                            retry_count=retry_count
                        )
                    
                    module = self._modules.get(module_id)
                    if not module:
                        logger.warning(f"分支 {branch_id} 中的模块不存在: {module_id}")
                        continue
                    
                    # 通知模块开始（使用分支ID作为前缀）
                    if self._on_module_start:
                        self._on_module_start(module_id)
                    
                    # 执行模块
                    try:
                        success = module.execute(branch_context)
                    except Exception as e:
                        logger.exception(f"模块 {module.name} 执行异常")
                        success = False
                    
                    # 通知模块完成
                    if self._on_module_complete:
                        self._on_module_complete(module_id, success)
                    
                    if not success:
                        raise Exception(f"模块 {module.name} 执行失败")
                
                # 执行成功
                parallel_module.set_branch_status(branch_id, "success")
                if self._on_branch_complete:
                    self._on_branch_complete(parallel_module.id, branch_id, True)
                if self._on_branch_status:
                    self._on_branch_status(parallel_module.id, branch_id, "success")
                
                self._log(f"分支 {branch.name} 执行成功")
                
                return BranchExecutionResult(
                    branch_id=branch_id,
                    success=True,
                    context=branch_context,
                    retry_count=retry_count
                )
                
            except Exception as e:
                last_error = str(e)
                retry_count += 1
                
                parallel_module.set_branch_status(branch_id, "error", last_error)
                if self._on_branch_status:
                    self._on_branch_status(parallel_module.id, branch_id, "error")
                
                self._log(f"分支 {branch.name} 执行失败 (尝试 {retry_count}/{max_retries + 1}): {e}")
                
                if retry_count <= max_retries and failure_strategy == FailureStrategy.RETRY:
                    self._log(f"等待后重试分支 {branch.name}...")
                    time.sleep(0.5)  # 重试前等待
                else:
                    break
        
        # 所有重试都失败
        if self._on_branch_complete:
            self._on_branch_complete(parallel_module.id, branch_id, False)
        
        return BranchExecutionResult(
            branch_id=branch_id,
            success=False,
            error=last_error,
            retry_count=retry_count - 1
        )
    
    def _merge_branch_results(self, 
                               parallel_module: ParallelModule,
                               results: Dict[str, BranchExecutionResult],
                               strategy: MergeStrategy):
        """
        合并分支结果到主上下文
        
        Args:
            parallel_module: 并行模块
            results: 分支执行结果
            strategy: 合并策略
        """
        for branch_id, result in results.items():
            if result.success and result.context:
                branch = parallel_module.branches.get(branch_id)
                branch_name = branch.name if branch else branch_id
                
                self._log(f"合并分支 {branch_name} 的结果到主上下文 (策略: {strategy.value})")
                
                # 合并变量
                self._context.merge_from(result.context, strategy)
    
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
