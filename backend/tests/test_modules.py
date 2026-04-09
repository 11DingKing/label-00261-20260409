#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块系统测试用例
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from modules.base_module import BaseModule, ModulePort
from modules.mouse_modules import MouseClickModule, MouseMoveModule, MouseDragModule
from modules.keyboard_modules import KeyboardTypeModule, KeyboardHotkeyModule, KeyboardPressModule
from modules.flow_modules import DelayModule, LoopStartModule, LoopEndModule, ConditionModule
from modules.screen_modules import ScreenshotModule, ImageFindModule
from modules.window_modules import WindowFocusModule, WindowResizeModule
from modules.misc_modules import MessageBoxModule, VariableSetModule, VariableGetModule
from core.module_engine import ModuleEngine


class TestModulePort:
    """模块端口测试"""
    
    def test_create_input_port(self):
        """测试创建输入端口"""
        port = ModulePort(name="input", port_type="input", data_type="flow")
        assert port.name == "input"
        assert port.port_type == "input"
        assert port.data_type == "flow"
    
    def test_create_output_port(self):
        """测试创建输出端口"""
        port = ModulePort(name="output", port_type="output")
        assert port.port_type == "output"
        assert port.data_type == "flow"  # 默认值


class TestBaseModule:
    """基础模块测试"""
    
    def test_module_has_unique_id(self):
        """测试模块有唯一 ID"""
        module1 = DelayModule()
        module2 = DelayModule()
        assert module1.id != module2.id
    
    def test_module_with_custom_id(self):
        """测试使用自定义 ID"""
        module = DelayModule(id="custom-id-123")
        assert module.id == "custom-id-123"
    
    def test_module_default_parameters(self):
        """测试模块默认参数"""
        module = DelayModule()
        assert "seconds" in module.parameters
        assert module.parameters["seconds"] == 1.0
    
    def test_module_custom_parameters(self):
        """测试自定义参数"""
        module = DelayModule(parameters={"seconds": 5.0})
        assert module.parameters["seconds"] == 5.0
    
    def test_get_parameter(self):
        """测试获取参数"""
        module = DelayModule(parameters={"seconds": 3.0})
        assert module.get_parameter("seconds") == 3.0
        assert module.get_parameter("nonexistent", "default") == "default"
    
    def test_set_parameter(self):
        """测试设置参数"""
        module = DelayModule()
        module.set_parameter("seconds", 10.0)
        assert module.parameters["seconds"] == 10.0
    
    def test_to_dict(self):
        """测试序列化为字典"""
        module = DelayModule(id="test-id", name="测试延时", x=100, y=200)
        data = module.to_dict()
        
        assert data["id"] == "test-id"
        assert data["type"] == "delay"
        assert data["name"] == "测试延时"
        assert data["position"]["x"] == 100
        assert data["position"]["y"] == 200
    
    def test_module_repr(self):
        """测试模块字符串表示"""
        module = DelayModule(id="12345678-abcd", name="测试")
        repr_str = repr(module)
        assert "DelayModule" in repr_str
        assert "12345678" in repr_str


class TestMouseModules:
    """鼠标模块测试"""
    
    def test_mouse_click_module_attributes(self):
        """测试鼠标点击模块属性"""
        module = MouseClickModule()
        assert module.MODULE_TYPE == "mouse_click"
        assert module.CATEGORY == "鼠标操作"
        assert "x" in module.parameters
        assert "y" in module.parameters
        assert "button" in module.parameters
        assert "clicks" in module.parameters
    
    def test_mouse_move_module_attributes(self):
        """测试鼠标移动模块属性"""
        module = MouseMoveModule()
        assert module.MODULE_TYPE == "mouse_move"
        assert "x" in module.parameters
        assert "y" in module.parameters
        assert "duration" in module.parameters
    
    def test_mouse_drag_module_attributes(self):
        """测试鼠标拖拽模块属性"""
        module = MouseDragModule()
        assert module.MODULE_TYPE == "mouse_drag"
        assert "start_x" in module.parameters
        assert "start_y" in module.parameters
        assert "end_x" in module.parameters
        assert "end_y" in module.parameters


class TestKeyboardModules:
    """键盘模块测试"""
    
    def test_keyboard_type_module(self):
        """测试键盘输入模块"""
        module = KeyboardTypeModule()
        assert module.MODULE_TYPE == "keyboard_type"
        assert "text" in module.parameters
        assert "interval" in module.parameters
    
    def test_keyboard_hotkey_module(self):
        """测试快捷键模块"""
        module = KeyboardHotkeyModule()
        assert module.MODULE_TYPE == "keyboard_hotkey"
        assert "keys" in module.parameters
    
    def test_keyboard_press_module(self):
        """测试按键模块"""
        module = KeyboardPressModule()
        assert module.MODULE_TYPE == "keyboard_press"
        assert "key" in module.parameters


class TestFlowModules:
    """流程控制模块测试"""
    
    def test_delay_module(self):
        """测试延时模块"""
        module = DelayModule()
        assert module.MODULE_TYPE == "delay"
        assert module.CATEGORY == "流程控制"
        assert module.parameters["seconds"] == 1.0
    
    @patch('time.sleep')
    def test_delay_module_execute(self, mock_sleep):
        """测试延时模块执行"""
        module = DelayModule(parameters={"seconds": 2.5})
        context = MagicMock()
        
        result = module.execute(context)
        
        assert result == True
        mock_sleep.assert_called_once_with(2.5)
    
    def test_loop_start_module(self):
        """测试循环开始模块"""
        module = LoopStartModule()
        assert module.MODULE_TYPE == "loop_start"
        assert "count" in module.parameters
    
    def test_loop_end_module(self):
        """测试循环结束模块"""
        module = LoopEndModule()
        assert module.MODULE_TYPE == "loop_end"
    
    def test_condition_module(self):
        """测试条件判断模块"""
        module = ConditionModule()
        assert module.MODULE_TYPE == "condition"
        assert "variable" in module.parameters
        assert "operator" in module.parameters
        assert "value" in module.parameters


class TestScreenModules:
    """屏幕操作模块测试"""
    
    def test_screenshot_module(self):
        """测试截图模块"""
        module = ScreenshotModule()
        assert module.MODULE_TYPE == "screenshot"
        assert module.CATEGORY == "屏幕操作"
        assert "save_path" in module.parameters
    
    def test_image_find_module(self):
        """测试图像查找模块"""
        module = ImageFindModule()
        assert module.MODULE_TYPE == "image_find"
        assert "image_path" in module.parameters
        assert "confidence" in module.parameters


class TestWindowModules:
    """窗口操作模块测试"""
    
    def test_window_focus_module(self):
        """测试窗口聚焦模块"""
        module = WindowFocusModule()
        assert module.MODULE_TYPE == "window_focus"
        assert module.CATEGORY == "窗口操作"
        assert "window_title" in module.parameters
    
    def test_window_resize_module(self):
        """测试窗口调整模块"""
        module = WindowResizeModule()
        assert module.MODULE_TYPE == "window_resize"
        assert "width" in module.parameters
        assert "height" in module.parameters


class TestMiscModules:
    """其他模块测试"""
    
    def test_message_box_module(self):
        """测试消息框模块"""
        module = MessageBoxModule()
        assert module.MODULE_TYPE == "message_box"
        assert "title" in module.parameters
        assert "message" in module.parameters
    
    def test_variable_set_module(self):
        """测试变量设置模块"""
        module = VariableSetModule()
        assert module.MODULE_TYPE == "variable_set"
        assert "name" in module.parameters
        assert "value" in module.parameters
    
    def test_variable_get_module(self):
        """测试变量获取模块"""
        module = VariableGetModule()
        assert module.MODULE_TYPE == "variable_get"
        assert "name" in module.parameters


class TestModuleEngine:
    """模块引擎测试"""
    
    def test_singleton_pattern(self):
        """测试单例模式"""
        engine1 = ModuleEngine()
        engine2 = ModuleEngine()
        assert engine1 is engine2
    
    def test_get_all_types(self):
        """测试获取所有模块类型"""
        engine = ModuleEngine()
        types = engine.get_all_types()
        
        assert "mouse_click" in types
        assert "keyboard_type" in types
        assert "delay" in types
        assert len(types) >= 17  # 至少 17 个内置模块
    
    def test_create_module(self):
        """测试创建模块"""
        engine = ModuleEngine()
        module = engine.create("delay", parameters={"seconds": 3.0})
        
        assert module is not None
        assert isinstance(module, DelayModule)
        assert module.parameters["seconds"] == 3.0
    
    def test_create_unknown_module(self):
        """测试创建未知模块"""
        engine = ModuleEngine()
        module = engine.create("unknown_type")
        assert module is None
    
    def test_get_module_info(self):
        """测试获取模块信息"""
        engine = ModuleEngine()
        info = engine.get_module_info("mouse_click")
        
        assert info is not None
        assert info["type"] == "mouse_click"
        assert info["name"] == "鼠标点击"
        assert info["category"] == "鼠标操作"
        assert "icon" in info
        assert "color" in info
    
    def test_get_unknown_module_info(self):
        """测试获取未知模块信息"""
        engine = ModuleEngine()
        info = engine.get_module_info("unknown")
        assert info is None
    
    def test_get_modules_by_category(self):
        """测试按分类获取模块"""
        engine = ModuleEngine()
        categories = engine.get_modules_by_category()
        
        assert "鼠标操作" in categories
        assert "键盘操作" in categories
        assert "流程控制" in categories
        assert "屏幕操作" in categories
        assert "窗口操作" in categories
        
        # 验证鼠标操作分类
        mouse_modules = categories["鼠标操作"]
        mouse_types = [m["type"] for m in mouse_modules]
        assert "mouse_click" in mouse_types
        assert "mouse_move" in mouse_types
    
    def test_get_module_class(self):
        """测试获取模块类"""
        engine = ModuleEngine()
        cls = engine.get_module_class("delay")
        
        assert cls is DelayModule
        assert issubclass(cls, BaseModule)
    
    def test_get_unknown_module_class(self):
        """测试获取未知模块类"""
        engine = ModuleEngine()
        cls = engine.get_module_class("unknown")
        assert cls is None


class TestModuleValidation:
    """模块验证测试"""
    
    def test_validate_parameters_default(self):
        """测试默认参数验证"""
        module = DelayModule()
        valid, msg = module.validate_parameters()
        assert valid == True
        assert msg == ""


class TestModuleSerialization:
    """模块序列化测试"""
    
    def test_round_trip_serialization(self):
        """测试序列化往返"""
        original = MouseClickModule(
            id="test-123",
            name="测试点击",
            x=100,
            y=200,
            parameters={"x": 500, "y": 300, "button": "right", "clicks": 2}
        )
        
        data = original.to_dict()
        restored = MouseClickModule.from_dict(data)
        
        assert restored.id == original.id
        assert restored.name == original.name
        assert restored.x == original.x
        assert restored.y == original.y
        assert restored.parameters == original.parameters


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
