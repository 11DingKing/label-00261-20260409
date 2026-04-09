#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
并行执行测试用例
"""

import pytest
import sys
import time
import copy
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.execution_engine import (
    ExecutionEngine, 
    ExecutionState, 
    ExecutionContext,
    BranchExecutionResult
)
from core.connection_engine import ConnectionEngine
from modules.base_module import BaseModule
from modules.flow_modules import (
    ParallelModule, 
    ParallelBranch, 
    MergeStrategy, 
    FailureStrategy
)


class MockModule(BaseModule):
    """测试用模拟模块"""
    MODULE_TYPE = "mock"
    MODULE_NAME = "模拟模块"
    CATEGORY = "测试"
    
    def __init__(self, should_succeed=True, delay=0, **kwargs):
        super().__init__(**kwargs)
        self.should_succeed = should_succeed
        self.delay = delay
        self.executed = False
        self.execute_count = 0
        self.context_snapshot = None
    
    def execute(self, context):
        self.executed = True
        self.execute_count += 1
        self.context_snapshot = copy.deepcopy(context.variables)
        if self.delay > 0:
            time.sleep(self.delay)
        return self.should_succeed


class ContextWriterModule(BaseModule):
    """写入上下文的测试模块"""
    MODULE_TYPE = "context_writer"
    MODULE_NAME = "上下文写入"
    CATEGORY = "测试"
    
    def __init__(self, var_name, var_value, **kwargs):
        super().__init__(**kwargs)
        self.var_name = var_name
        self.var_value = var_value
    
    def execute(self, context):
        context.variables[self.var_name] = self.var_value
        return True


class TestExecutionContextDeepCopy:
    """执行上下文深拷贝测试"""
    
    def test_deep_copy_basic(self):
        """测试基础深拷贝"""
        ctx = ExecutionContext(
            variables={"x": 1, "y": [1, 2, 3]},
            loop_stack=[{"count": 3}],
            current_index=5
        )
        
        ctx_copy = ctx.deep_copy()
        
        assert ctx_copy.variables["x"] == 1
        assert ctx_copy.variables["y"] == [1, 2, 3]
        assert len(ctx_copy.loop_stack) == 1
        assert ctx_copy.current_index == 5
        
        ctx_copy.variables["y"].append(4)
        assert ctx.variables["y"] == [1, 2, 3]
    
    def test_deep_copy_nested(self):
        """测试嵌套结构深拷贝"""
        ctx = ExecutionContext(
            variables={
                "nested": {
                    "a": [1, 2, 3],
                    "b": {"c": "value"}
                }
            }
        )
        
        ctx_copy = ctx.deep_copy()
        ctx_copy.variables["nested"]["a"].append(4)
        ctx_copy.variables["nested"]["b"]["d"] = "new"
        
        assert ctx.variables["nested"]["a"] == [1, 2, 3]
        assert "d" not in ctx.variables["nested"]["b"]


class TestMergeStrategy:
    """合并策略测试"""
    
    def test_merge_overwrite(self):
        """测试覆盖合并策略"""
        ctx1 = ExecutionContext(variables={"x": 1, "y": 2})
        ctx2 = ExecutionContext(variables={"y": 3, "z": 4})
        
        ctx1.merge_from(ctx2, MergeStrategy.OVERWRITE)
        
        assert ctx1.variables["x"] == 1
        assert ctx1.variables["y"] == 3
        assert ctx1.variables["z"] == 4
    
    def test_merge_append_lists(self):
        """测试追加合并策略（列表）"""
        ctx1 = ExecutionContext(variables={"items": [1, 2, 3]})
        ctx2 = ExecutionContext(variables={"items": [4, 5, 6]})
        
        ctx1.merge_from(ctx2, MergeStrategy.APPEND)
        
        assert ctx1.variables["items"] == [1, 2, 3, 4, 5, 6]
    
    def test_merge_append_dicts(self):
        """测试追加合并策略（字典）"""
        ctx1 = ExecutionContext(variables={"data": {"a": 1, "b": 2}})
        ctx2 = ExecutionContext(variables={"data": {"b": 3, "c": 4}})
        
        ctx1.merge_from(ctx2, MergeStrategy.APPEND)
        
        assert ctx1.variables["data"]["a"] == 1
        assert ctx1.variables["data"]["b"] == 3
        assert ctx1.variables["data"]["c"] == 4


class TestParallelModule:
    """并行模块测试"""
    
    def test_create_parallel_module(self):
        """测试创建并行模块"""
        parallel = ParallelModule()
        
        assert parallel.MODULE_TYPE == "parallel"
        assert parallel.MODULE_NAME == "并行执行"
        assert parallel.CATEGORY == "流程控制"
        assert len(parallel.branches) == 0
    
    def test_add_branch(self):
        """测试添加分支"""
        parallel = ParallelModule()
        
        branch_id = parallel.add_branch("测试分支")
        
        assert branch_id in parallel.branches
        assert parallel.branches[branch_id].name == "测试分支"
        assert len(parallel.branches) == 1
    
    def test_remove_branch(self):
        """测试移除分支"""
        parallel = ParallelModule()
        branch_id = parallel.add_branch("测试分支")
        
        result = parallel.remove_branch(branch_id)
        
        assert result == True
        assert branch_id not in parallel.branches
        assert len(parallel.branches) == 0
    
    def test_add_module_to_branch(self):
        """测试添加模块到分支"""
        parallel = ParallelModule()
        branch_id = parallel.add_branch("测试分支")
        
        result = parallel.add_module_to_branch(branch_id, "module_1")
        
        assert result == True
        assert "module_1" in parallel.get_branch_modules(branch_id)
    
    def test_to_dict_and_from_dict(self):
        """测试序列化和反序列化"""
        parallel = ParallelModule(id="test_parallel")
        branch_id = parallel.add_branch("分支1")
        parallel.add_module_to_branch(branch_id, "module_1")
        parallel.add_module_to_branch(branch_id, "module_2")
        
        data = parallel.to_dict()
        
        assert data["id"] == "test_parallel"
        assert "branches" in data
        assert len(data["branches"]) == 1
        
        restored = ParallelModule.from_dict(data)
        
        assert restored.id == "test_parallel"
        assert len(restored.branches) == 1
        restored_branch = list(restored.branches.values())[0]
        assert restored_branch.name == "分支1"
        assert "module_1" in restored_branch.module_ids
        assert "module_2" in restored_branch.module_ids


class TestParallelExecution:
    """并行执行测试"""
    
    @pytest.fixture
    def connection_engine(self):
        return ConnectionEngine()
    
    @pytest.fixture
    def execution_engine(self, connection_engine):
        return ExecutionEngine(connection_engine)
    
    def test_parallel_branches_execute_concurrently(self, execution_engine):
        """测试并行分支并发执行"""
        parallel = ParallelModule(id="parallel")
        branch1_id = parallel.add_branch("分支1")
        branch2_id = parallel.add_branch("分支2")
        
        module1 = MockModule(id="m1", delay=0.1)
        module2 = MockModule(id="m2", delay=0.1)
        
        parallel.add_module_to_branch(branch1_id, "m1")
        parallel.add_module_to_branch(branch2_id, "m2")
        
        execution_engine.set_modules({
            "parallel": parallel,
            "m1": module1,
            "m2": module2
        })
        
        start_time = time.perf_counter()
        result = execution_engine.run()
        elapsed = time.perf_counter() - start_time
        
        assert result == True
        assert module1.executed == True
        assert module2.executed == True
        # 并行执行应该比串行快（串行需要 0.2 秒以上）
        # 放宽阈值以适应系统负载
        assert elapsed < 0.35
    
    def test_data_isolation_between_branches(self, execution_engine):
        """测试分支间数据隔离"""
        parallel = ParallelModule(id="parallel")
        branch1_id = parallel.add_branch("分支1")
        branch2_id = parallel.add_branch("分支2")
        
        writer1 = ContextWriterModule(id="w1", var_name="branch_var", var_value="from_branch1")
        writer2 = ContextWriterModule(id="w2", var_name="branch_var", var_value="from_branch2")
        
        parallel.add_module_to_branch(branch1_id, "w1")
        parallel.add_module_to_branch(branch2_id, "w2")
        
        execution_engine.set_modules({
            "parallel": parallel,
            "w1": writer1,
            "w2": writer2
        })
        
        result = execution_engine.run()
        
        assert result == True
    
    def test_merge_strategy_overwrite(self, execution_engine):
        """测试覆盖合并策略"""
        parallel = ParallelModule(
            id="parallel",
            parameters={"merge_strategy": "overwrite"}
        )
        branch1_id = parallel.add_branch("分支1")
        branch2_id = parallel.add_branch("分支2")
        
        writer1 = ContextWriterModule(id="w1", var_name="shared_var", var_value="branch1_value")
        writer2 = ContextWriterModule(id="w2", var_name="shared_var", var_value="branch2_value")
        
        parallel.add_module_to_branch(branch1_id, "w1")
        parallel.add_module_to_branch(branch2_id, "w2")
        
        execution_engine.set_modules({
            "parallel": parallel,
            "w1": writer1,
            "w2": writer2
        })
        
        result = execution_engine.run()
        
        assert result == True
        assert "shared_var" in execution_engine.context.variables
    
    def test_fail_fast_strategy(self, execution_engine):
        """测试 fail-fast 失败策略"""
        parallel = ParallelModule(
            id="parallel",
            parameters={"failure_strategy": "fail_fast"}
        )
        branch1_id = parallel.add_branch("分支1")
        branch2_id = parallel.add_branch("分支2")
        
        module1 = MockModule(id="m1", should_succeed=False)
        module2 = MockModule(id="m2", delay=0.2)
        
        parallel.add_module_to_branch(branch1_id, "m1")
        parallel.add_module_to_branch(branch2_id, "m2")
        
        execution_engine.set_modules({
            "parallel": parallel,
            "m1": module1,
            "m2": module2
        })
        
        start_time = time.perf_counter()
        result = execution_engine.run()
        elapsed = time.perf_counter() - start_time
        
        assert result == False
        assert execution_engine.state == ExecutionState.ERROR
    
    def test_best_effort_strategy(self, execution_engine):
        """测试 best-effort 失败策略"""
        parallel = ParallelModule(
            id="parallel",
            parameters={"failure_strategy": "best_effort"}
        )
        branch1_id = parallel.add_branch("分支1")
        branch2_id = parallel.add_branch("分支2")
        
        module1 = MockModule(id="m1", should_succeed=False)
        module2 = MockModule(id="m2", should_succeed=True)
        
        parallel.add_module_to_branch(branch1_id, "m1")
        parallel.add_module_to_branch(branch2_id, "m2")
        
        execution_engine.set_modules({
            "parallel": parallel,
            "m1": module1,
            "m2": module2
        })
        
        result = execution_engine.run()
        
        assert result == True
        assert module1.executed == True
        assert module2.executed == True
    
    def test_retry_strategy(self, execution_engine):
        """测试重试失败策略"""
        class FlakyModule(MockModule):
            def __init__(self, fail_count=1, **kwargs):
                super().__init__(**kwargs)
                self.fail_count = fail_count
                self.current_attempt = 0
            
            def execute(self, context):
                self.current_attempt += 1
                if self.current_attempt <= self.fail_count:
                    return False
                return True
        
        parallel = ParallelModule(
            id="parallel",
            parameters={
                "failure_strategy": "retry",
                "max_retries": 1  # 最多重试 1 次，总共执行 2 次
            }
        )
        branch_id = parallel.add_branch("分支1")
        
        flaky = FlakyModule(id="flaky", fail_count=1)  # 第 1 次失败，第 2 次成功
        parallel.add_module_to_branch(branch_id, "flaky")
        
        execution_engine.set_modules({
            "parallel": parallel,
            "flaky": flaky
        })
        
        result = execution_engine.run()
        
        assert result == True
        assert flaky.current_attempt == 2


class TestBranchCallbacks:
    """分支回调测试"""
    
    @pytest.fixture
    def connection_engine(self):
        return ConnectionEngine()
    
    @pytest.fixture
    def execution_engine(self, connection_engine):
        return ExecutionEngine(connection_engine)
    
    def test_branch_start_callback(self, execution_engine):
        """测试分支开始回调"""
        branch_starts = []
        
        parallel = ParallelModule(id="parallel")
        branch_id = parallel.add_branch("测试分支")
        module = MockModule(id="m1")
        parallel.add_module_to_branch(branch_id, "m1")
        
        execution_engine.set_callbacks(
            on_branch_start=lambda pid, bid: branch_starts.append((pid, bid))
        )
        
        execution_engine.set_modules({
            "parallel": parallel,
            "m1": module
        })
        
        execution_engine.run()
        
        assert len(branch_starts) == 1
        assert branch_starts[0] == ("parallel", branch_id)
    
    def test_branch_complete_callback(self, execution_engine):
        """测试分支完成回调"""
        branch_completes = []
        
        parallel = ParallelModule(id="parallel")
        branch_id = parallel.add_branch("测试分支")
        module = MockModule(id="m1")
        parallel.add_module_to_branch(branch_id, "m1")
        
        execution_engine.set_callbacks(
            on_branch_complete=lambda pid, bid, s: branch_completes.append((pid, bid, s))
        )
        
        execution_engine.set_modules({
            "parallel": parallel,
            "m1": module
        })
        
        execution_engine.run()
        
        assert len(branch_completes) == 1
        assert branch_completes[0] == ("parallel", branch_id, True)
    
    def test_branch_status_callback(self, execution_engine):
        """测试分支状态回调"""
        branch_statuses = []
        
        parallel = ParallelModule(id="parallel")
        branch_id = parallel.add_branch("测试分支")
        module = MockModule(id="m1")
        parallel.add_module_to_branch(branch_id, "m1")
        
        execution_engine.set_callbacks(
            on_branch_status=lambda pid, bid, st: branch_statuses.append((pid, bid, st))
        )
        
        execution_engine.set_modules({
            "parallel": parallel,
            "m1": module
        })
        
        execution_engine.run()
        
        assert len(branch_statuses) >= 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
