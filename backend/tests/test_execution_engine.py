#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
执行引擎测试用例
"""

import pytest
import sys
import time
from pathlib import Path
from unittest.mock import MagicMock, patch, call

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.execution_engine import ExecutionEngine, ExecutionState, ExecutionContext
from core.connection_engine import ConnectionEngine
from modules.base_module import BaseModule
from modules.flow_modules import DelayModule, LoopStartModule, LoopEndModule


class MockModule(BaseModule):
    """测试用模拟模块"""
    MODULE_TYPE = "mock"
    MODULE_NAME = "模拟模块"
    CATEGORY = "测试"
    
    def __init__(self, should_succeed=True, **kwargs):
        super().__init__(**kwargs)
        self.should_succeed = should_succeed
        self.executed = False
        self.execute_count = 0
    
    def execute(self, context):
        self.executed = True
        self.execute_count += 1
        return self.should_succeed


class TestExecutionContext:
    """执行上下文测试"""
    
    def test_default_context(self):
        """测试默认上下文"""
        ctx = ExecutionContext()
        assert ctx.variables == {}
        assert ctx.loop_stack == []
        assert ctx.current_index == 0
    
    def test_context_with_values(self):
        """测试带值的上下文"""
        ctx = ExecutionContext(
            variables={"x": 1},
            loop_stack=[{"count": 3}],
            current_index=5
        )
        assert ctx.variables["x"] == 1
        assert len(ctx.loop_stack) == 1
        assert ctx.current_index == 5


class TestExecutionState:
    """执行状态测试"""
    
    def test_state_values(self):
        """测试状态值"""
        assert ExecutionState.IDLE.value == "idle"
        assert ExecutionState.RUNNING.value == "running"
        assert ExecutionState.PAUSED.value == "paused"
        assert ExecutionState.STOPPED.value == "stopped"
        assert ExecutionState.COMPLETED.value == "completed"
        assert ExecutionState.ERROR.value == "error"


class TestExecutionEngine:
    """执行引擎测试"""
    
    @pytest.fixture
    def connection_engine(self):
        """创建连接引擎"""
        engine = ConnectionEngine()
        return engine
    
    @pytest.fixture
    def execution_engine(self, connection_engine):
        """创建执行引擎"""
        return ExecutionEngine(connection_engine)
    
    def test_initial_state(self, execution_engine):
        """测试初始状态"""
        assert execution_engine.state == ExecutionState.IDLE
    
    def test_set_modules(self, execution_engine):
        """测试设置模块"""
        module1 = MockModule(id="m1")
        module2 = MockModule(id="m2")
        
        execution_engine.set_modules({"m1": module1, "m2": module2})
        assert execution_engine._modules["m1"] is module1
        assert execution_engine._modules["m2"] is module2
    
    def test_run_empty_modules(self, execution_engine):
        """测试运行空模块列表"""
        execution_engine.set_modules({})
        result = execution_engine.run()
        
        assert result == True
        assert execution_engine.state == ExecutionState.COMPLETED
    
    def test_run_single_module(self, execution_engine):
        """测试运行单个模块"""
        module = MockModule(id="m1")
        execution_engine.set_modules({"m1": module})
        
        result = execution_engine.run()
        
        assert result == True
        assert module.executed == True
        assert execution_engine.state == ExecutionState.COMPLETED
    
    def test_run_multiple_modules(self, execution_engine):
        """测试运行多个模块"""
        modules = {
            "m1": MockModule(id="m1"),
            "m2": MockModule(id="m2"),
            "m3": MockModule(id="m3"),
        }
        execution_engine.set_modules(modules)
        
        result = execution_engine.run()
        
        assert result == True
        for m in modules.values():
            assert m.executed == True
    
    def test_run_with_failing_module(self, execution_engine):
        """测试运行失败的模块"""
        modules = {
            "m1": MockModule(id="m1", should_succeed=True),
            "m2": MockModule(id="m2", should_succeed=False),
            "m3": MockModule(id="m3", should_succeed=True),
        }
        execution_engine.set_modules(modules)
        
        result = execution_engine.run()
        
        assert result == False
        assert execution_engine.state == ExecutionState.ERROR
        assert modules["m1"].executed == True
        assert modules["m2"].executed == True
        assert modules["m3"].executed == False  # 不应执行
    
    def test_stop_execution(self, execution_engine):
        """测试停止执行"""
        # 创建一个会延迟的模块
        class SlowModule(MockModule):
            def execute(self, context):
                time.sleep(0.1)
                return super().execute(context)
        
        modules = {f"m{i}": SlowModule(id=f"m{i}") for i in range(10)}
        execution_engine.set_modules(modules)
        
        # 在另一个线程中停止
        import threading
        def stop_after_delay():
            time.sleep(0.05)
            execution_engine.stop()
        
        threading.Thread(target=stop_after_delay).start()
        result = execution_engine.run()
        
        assert result == False
        assert execution_engine.state == ExecutionState.STOPPED
    
    def test_callbacks(self, execution_engine):
        """测试回调函数"""
        module_starts = []
        module_completes = []
        logs = []
        
        execution_engine.set_callbacks(
            on_module_start=lambda mid: module_starts.append(mid),
            on_module_complete=lambda mid, s: module_completes.append((mid, s)),
            on_log=lambda msg: logs.append(msg)
        )
        
        modules = {
            "m1": MockModule(id="m1"),
            "m2": MockModule(id="m2"),
        }
        execution_engine.set_modules(modules)
        execution_engine.run()
        
        assert "m1" in module_starts
        assert "m2" in module_starts
        assert ("m1", True) in module_completes
        assert ("m2", True) in module_completes
        assert len(logs) > 0
    
    def test_get_logs(self, execution_engine):
        """测试获取日志"""
        module = MockModule(id="m1")
        execution_engine.set_modules({"m1": module})
        execution_engine.run()
        
        logs = execution_engine.get_logs()
        assert isinstance(logs, list)
        assert len(logs) > 0
    
    def test_get_execution_summary(self, execution_engine):
        """测试获取执行摘要"""
        modules = {
            "m1": MockModule(id="m1"),
            "m2": MockModule(id="m2"),
        }
        execution_engine.set_modules(modules)
        execution_engine.run()
        
        summary = execution_engine.get_execution_summary()
        
        assert "execution_id" in summary
        assert "total_operations" in summary
        assert "success_count" in summary
        assert summary["success_count"] >= 2
    
    def test_context_preserved(self, execution_engine):
        """测试上下文保持"""
        class ContextModule(MockModule):
            def execute(self, context):
                context.variables["test_var"] = "test_value"
                return True
        
        class ContextReader(MockModule):
            def execute(self, context):
                self.read_value = context.variables.get("test_var")
                return True
        
        writer = ContextModule(id="writer")
        reader = ContextReader(id="reader")
        
        execution_engine.set_modules({"writer": writer, "reader": reader})
        execution_engine.run()
        
        assert reader.read_value == "test_value"


class TestLoopExecution:
    """循环执行测试"""
    
    @pytest.fixture
    def execution_engine(self):
        connection_engine = ConnectionEngine()
        return ExecutionEngine(connection_engine)
    
    def test_loop_execution(self, execution_engine):
        """测试循环执行"""
        loop_start = LoopStartModule(id="loop_start", parameters={"count": 3})
        inner_module = MockModule(id="inner")
        loop_end = LoopEndModule(id="loop_end")
        
        execution_engine.set_modules({
            "loop_start": loop_start,
            "inner": inner_module,
            "loop_end": loop_end,
        })
        
        result = execution_engine.run()
        
        assert result == True
        # 内部模块应该执行 3 次
        assert inner_module.execute_count == 3
    
    def test_loop_no_infinite_loop(self, execution_engine):
        """测试循环不会无限执行（修复后的关键测试）"""
        loop_start = LoopStartModule(id="loop_start", parameters={"count": 5})
        inner_module = MockModule(id="inner")
        loop_end = LoopEndModule(id="loop_end")
        
        execution_engine.set_modules({
            "loop_start": loop_start,
            "inner": inner_module,
            "loop_end": loop_end,
        })
        
        result = execution_engine.run()
        
        assert result == True
        # 确保只执行了指定次数，不会无限循环
        assert inner_module.execute_count == 5
        # 循环栈应该为空（循环正常结束）
        assert len(execution_engine.context.loop_stack) == 0
    
    def test_nested_loops(self, execution_engine):
        """测试嵌套循环"""
        outer_start = LoopStartModule(id="outer_start", parameters={"count": 2})
        inner_start = LoopStartModule(id="inner_start", parameters={"count": 3})
        inner_module = MockModule(id="inner")
        inner_end = LoopEndModule(id="inner_end")
        outer_end = LoopEndModule(id="outer_end")
        
        execution_engine.set_modules({
            "outer_start": outer_start,
            "inner_start": inner_start,
            "inner": inner_module,
            "inner_end": inner_end,
            "outer_end": outer_end,
        })
        
        result = execution_engine.run()
        
        assert result == True
        # 内部模块应该执行 2 * 3 = 6 次
        assert inner_module.execute_count == 6


class TestDelayModule:
    """延时模块测试"""
    
    @pytest.fixture
    def execution_engine(self):
        connection_engine = ConnectionEngine()
        return ExecutionEngine(connection_engine)
    
    @patch('time.sleep')
    def test_delay_execution(self, mock_sleep, execution_engine):
        """测试延时执行"""
        delay = DelayModule(id="delay", parameters={"duration": 2.0})
        execution_engine.set_modules({"delay": delay})
        
        result = execution_engine.run()
        
        assert result == True
        mock_sleep.assert_called_with(2.0)


class TestExceptionHandling:
    """异常处理测试"""
    
    @pytest.fixture
    def execution_engine(self):
        connection_engine = ConnectionEngine()
        return ExecutionEngine(connection_engine)
    
    def test_module_exception(self, execution_engine):
        """测试模块异常"""
        class ExceptionModule(MockModule):
            def execute(self, context):
                raise RuntimeError("测试异常")
        
        module = ExceptionModule(id="error")
        execution_engine.set_modules({"error": module})
        
        result = execution_engine.run()
        
        assert result == False
        assert execution_engine.state == ExecutionState.ERROR


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
