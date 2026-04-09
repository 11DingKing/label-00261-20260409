#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单测试运行器 - 使用 unittest
"""

import unittest
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent))


class TestLogger(unittest.TestCase):
    """日志系统测试"""
    
    def test_trace_id(self):
        """测试追踪 ID"""
        from utils.logger import set_trace_id, get_trace_id
        set_trace_id("test123")
        self.assertEqual(get_trace_id(), "test123")
    
    def test_execution_logger(self):
        """测试执行日志器"""
        from utils.logger import ExecutionLogger
        logger = ExecutionLogger(execution_id="test01")
        logger.log("TestModule", "action", "success", "测试消息", duration_ms=100)
        
        logs = logger.get_logs()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0]["module"], "TestModule")
    
    def test_execution_summary(self):
        """测试执行摘要"""
        from utils.logger import ExecutionLogger
        logger = ExecutionLogger()
        logger.log("M1", "exec", "success", "", duration_ms=100)
        logger.log("M2", "exec", "error", "失败", duration_ms=50)
        
        summary = logger.get_summary()
        self.assertEqual(summary["total_operations"], 2)
        self.assertEqual(summary["success_count"], 1)
        self.assertEqual(summary["error_count"], 1)
    
    def test_performance_monitor(self):
        """测试性能监控"""
        from utils.logger import PerformanceMonitor
        monitor = PerformanceMonitor()
        monitor.record("test", 100)
        monitor.record("test", 200)
        
        stats = monitor.get_stats("test")
        self.assertEqual(stats["count"], 2)
        self.assertEqual(stats["avg"], 150)


class TestModules(unittest.TestCase):
    """模块系统测试"""
    
    def test_module_engine_singleton(self):
        """测试模块引擎单例"""
        from core.module_engine import ModuleEngine
        e1 = ModuleEngine()
        e2 = ModuleEngine()
        self.assertIs(e1, e2)
    
    def test_create_module(self):
        """测试创建模块"""
        from core.module_engine import ModuleEngine
        engine = ModuleEngine()
        module = engine.create("delay", parameters={"seconds": 2.0})
        
        self.assertIsNotNone(module)
        self.assertEqual(module.parameters["seconds"], 2.0)
    
    def test_get_modules_by_category(self):
        """测试按分类获取模块"""
        from core.module_engine import ModuleEngine
        engine = ModuleEngine()
        categories = engine.get_modules_by_category()
        
        self.assertIn("鼠标操作", categories)
        self.assertIn("键盘操作", categories)
        self.assertIn("流程控制", categories)
    
    def test_module_serialization(self):
        """测试模块序列化"""
        from modules.mouse_modules import MouseClickModule
        original = MouseClickModule(id="test-id", name="测试", x=100, y=200)
        
        data = original.to_dict()
        restored = MouseClickModule.from_dict(data)
        
        self.assertEqual(restored.id, original.id)
        self.assertEqual(restored.name, original.name)
    
    def test_mouse_click_validation_valid(self):
        """测试鼠标点击参数验证 - 有效参数"""
        from modules.mouse_modules import MouseClickModule
        module = MouseClickModule(parameters={"x": 100, "y": 200, "button": "left", "clicks": 1})
        valid, msg = module.validate_parameters()
        self.assertTrue(valid)
    
    def test_mouse_click_validation_invalid_button(self):
        """测试鼠标点击参数验证 - 无效按钮"""
        from modules.mouse_modules import MouseClickModule
        module = MouseClickModule(parameters={"x": 100, "y": 200, "button": "invalid", "clicks": 1})
        valid, msg = module.validate_parameters()
        self.assertFalse(valid)
        self.assertIn("无效的鼠标按钮", msg)
    
    def test_mouse_click_validation_negative_coords(self):
        """测试鼠标点击参数验证 - 负坐标"""
        from modules.mouse_modules import MouseClickModule
        module = MouseClickModule(parameters={"x": -10, "y": 200, "button": "left", "clicks": 1})
        valid, msg = module.validate_parameters()
        self.assertFalse(valid)
        self.assertIn("负数", msg)
    
    def test_mouse_move_validation_duration(self):
        """测试鼠标移动参数验证 - 时长"""
        from modules.mouse_modules import MouseMoveModule
        module = MouseMoveModule(parameters={"x": 100, "y": 200, "duration": -1})
        valid, msg = module.validate_parameters()
        self.assertFalse(valid)
    
    def test_mouse_drag_validation(self):
        """测试鼠标拖拽参数验证"""
        from modules.mouse_modules import MouseDragModule
        module = MouseDragModule(parameters={
            "start_x": 100, "start_y": 200,
            "end_x": 300, "end_y": 400,
            "duration": 0.5, "button": "left"
        })
        valid, msg = module.validate_parameters()
        self.assertTrue(valid)


class TestExecutionEngine(unittest.TestCase):
    """执行引擎测试"""
    
    def test_initial_state(self):
        """测试初始状态"""
        from core.execution_engine import ExecutionEngine, ExecutionState
        from core.connection_engine import ConnectionEngine
        
        engine = ExecutionEngine(ConnectionEngine())
        self.assertEqual(engine.state, ExecutionState.IDLE)
    
    def test_run_empty(self):
        """测试运行空模块"""
        from core.execution_engine import ExecutionEngine, ExecutionState
        from core.connection_engine import ConnectionEngine
        
        engine = ExecutionEngine(ConnectionEngine())
        engine.set_modules({})
        result = engine.run()
        
        self.assertTrue(result)
        self.assertEqual(engine.state, ExecutionState.COMPLETED)
    
    def test_context(self):
        """测试执行上下文"""
        from core.execution_engine import ExecutionContext
        ctx = ExecutionContext()
        
        self.assertEqual(ctx.variables, {})
        self.assertEqual(ctx.loop_stack, [])
    
    def test_loop_no_infinite(self):
        """测试循环不会无限执行（关键修复验证）"""
        from core.execution_engine import ExecutionEngine, ExecutionState
        from core.connection_engine import ConnectionEngine
        from modules.flow_modules import LoopStartModule, LoopEndModule, DelayModule
        
        engine = ExecutionEngine(ConnectionEngine())
        
        # 创建一个简单的循环：循环3次
        loop_start = LoopStartModule(id="ls", parameters={"count": 3})
        delay = DelayModule(id="d", parameters={"seconds": 0.001})  # 极短延时
        loop_end = LoopEndModule(id="le")
        
        engine.set_modules({
            "ls": loop_start,
            "d": delay,
            "le": loop_end,
        })
        
        result = engine.run()
        
        self.assertTrue(result)
        self.assertEqual(engine.state, ExecutionState.COMPLETED)
        # 循环栈应该为空（循环正常结束）
        self.assertEqual(len(engine.context.loop_stack), 0)
    
    def test_loop_execution_count(self):
        """测试循环执行次数正确"""
        from core.execution_engine import ExecutionEngine
        from core.connection_engine import ConnectionEngine
        from modules.flow_modules import LoopStartModule, LoopEndModule
        from modules.base_module import BaseModule
        
        # 创建计数模块
        class CounterModule(BaseModule):
            MODULE_TYPE = "counter"
            MODULE_NAME = "计数器"
            CATEGORY = "测试"
            count = 0
            
            def execute(self, context):
                CounterModule.count += 1
                return True
        
        CounterModule.count = 0  # 重置计数
        
        engine = ExecutionEngine(ConnectionEngine())
        
        loop_start = LoopStartModule(id="ls", parameters={"count": 5})
        counter = CounterModule(id="c")
        loop_end = LoopEndModule(id="le")
        
        engine.set_modules({
            "ls": loop_start,
            "c": counter,
            "le": loop_end,
        })
        
        result = engine.run()
        
        self.assertTrue(result)
        # 计数器应该执行5次
        self.assertEqual(CounterModule.count, 5)


class TestCOAHandler(unittest.TestCase):
    """COA 文件处理测试"""
    
    def test_create_empty_project(self):
        """测试创建空项目"""
        from core.coa_handler import COAHandler
        project = COAHandler.create_empty_project("测试项目")
        
        self.assertEqual(project["format"], "COA")
        self.assertEqual(project["metadata"]["name"], "测试项目")
        self.assertIn("version", project)
    
    def test_save_and_load_binary(self):
        """测试二进制格式保存和加载"""
        import tempfile
        import os
        from core.coa_handler import COAHandler
        
        project = COAHandler.create_empty_project("二进制测试")
        project["modules"] = [{"id": "test", "type": "delay"}]
        
        with tempfile.NamedTemporaryFile(suffix='.coa', delete=False) as f:
            filepath = f.name
        
        try:
            # 保存为二进制格式
            result = COAHandler.save(filepath, project, use_binary=True)
            self.assertTrue(result)
            
            # 验证文件是二进制格式
            with open(filepath, 'rb') as f:
                magic = f.read(4)
            self.assertEqual(magic, b"COA\x00")
            
            # 加载并验证
            loaded = COAHandler.load(filepath)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["metadata"]["name"], "二进制测试")
            self.assertEqual(len(loaded["modules"]), 1)
        finally:
            os.unlink(filepath)
    
    def test_save_and_load_json(self):
        """测试 JSON 格式保存和加载（向后兼容）"""
        import tempfile
        import os
        from core.coa_handler import COAHandler
        
        project = COAHandler.create_empty_project("JSON测试")
        
        with tempfile.NamedTemporaryFile(suffix='.coa', delete=False) as f:
            filepath = f.name
        
        try:
            # 保存为 JSON 格式
            result = COAHandler.save(filepath, project, use_binary=False)
            self.assertTrue(result)
            
            # 加载并验证
            loaded = COAHandler.load(filepath)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["metadata"]["name"], "JSON测试")
        finally:
            os.unlink(filepath)
    
    def test_checksum_validation(self):
        """测试校验和验证"""
        import tempfile
        import os
        from core.coa_handler import COAHandler
        
        project = COAHandler.create_empty_project("校验测试")
        
        with tempfile.NamedTemporaryFile(suffix='.coa', delete=False) as f:
            filepath = f.name
        
        try:
            COAHandler.save(filepath, project, use_binary=True)
            
            # 篡改文件数据
            with open(filepath, 'r+b') as f:
                f.seek(50)  # 跳过文件头
                f.write(b'\x00\x00\x00\x00')  # 写入垃圾数据
            
            # 加载应该失败（校验和不匹配）
            loaded = COAHandler.load(filepath)
            self.assertIsNone(loaded)
        finally:
            os.unlink(filepath)


def run_tests():
    """运行所有测试"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试类
    suite.addTests(loader.loadTestsFromTestCase(TestLogger))
    suite.addTests(loader.loadTestsFromTestCase(TestModules))
    suite.addTests(loader.loadTestsFromTestCase(TestExecutionEngine))
    suite.addTests(loader.loadTestsFromTestCase(TestCOAHandler))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 打印摘要
    print("\n" + "=" * 50)
    print(f"测试完成: {result.testsRun} 个测试")
    print(f"成功: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败: {len(result.failures)}")
    print(f"错误: {len(result.errors)}")
    print("=" * 50)
    
    return len(result.failures) == 0 and len(result.errors) == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
