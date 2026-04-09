#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
鼠标操作模块
"""

import logging
import pyautogui
from typing import Any, Tuple
from .base_module import BaseModule

logger = logging.getLogger(__name__)

# 禁用 pyautogui 的安全暂停
pyautogui.PAUSE = 0.1
pyautogui.FAILSAFE = True


def get_screen_size() -> Tuple[int, int]:
    """获取屏幕尺寸"""
    try:
        return pyautogui.size()
    except Exception:
        return (1920, 1080)  # 默认值


def validate_coordinates(x: Any, y: Any, param_name: str = "坐标") -> Tuple[bool, str]:
    """
    验证坐标参数
    
    Args:
        x: X 坐标
        y: Y 坐标
        param_name: 参数名称（用于错误消息）
    
    Returns:
        (是否有效, 错误消息)
    """
    # 类型检查
    if not isinstance(x, (int, float)):
        return False, f"{param_name} X 必须是数字，当前类型: {type(x).__name__}"
    if not isinstance(y, (int, float)):
        return False, f"{param_name} Y 必须是数字，当前类型: {type(y).__name__}"
    
    x, y = int(x), int(y)
    
    # 负数检查
    if x < 0 or y < 0:
        return False, f"{param_name}不能为负数: ({x}, {y})"
    
    # 屏幕边界检查
    screen_w, screen_h = get_screen_size()
    if x > screen_w:
        return False, f"{param_name} X ({x}) 超出屏幕宽度 ({screen_w})"
    if y > screen_h:
        return False, f"{param_name} Y ({y}) 超出屏幕高度 ({screen_h})"
    
    return True, ""


def validate_positive_number(value: Any, param_name: str, allow_zero: bool = True) -> Tuple[bool, str]:
    """验证正数参数"""
    if not isinstance(value, (int, float)):
        return False, f"{param_name}必须是数字"
    if allow_zero:
        if value < 0:
            return False, f"{param_name}不能为负数"
    else:
        if value <= 0:
            return False, f"{param_name}必须大于0"
    return True, ""


class MouseClickModule(BaseModule):
    """鼠标点击模块"""
    
    MODULE_TYPE = "mouse_click"
    MODULE_NAME = "鼠标点击"
    CATEGORY = "鼠标操作"
    COLOR = "#F472B6"
    ICON = "🖱️"
    DESCRIPTION = "在指定位置点击鼠标"
    DEFAULT_PARAMETERS = {
        "x": 0,
        "y": 0,
        "button": "left",  # left, right, middle
        "clicks": 1
    }
    
    VALID_BUTTONS = ("left", "right", "middle")
    
    def execute(self, context: Any) -> bool:
        # 先验证参数
        valid, msg = self.validate_parameters()
        if not valid:
            logger.error(f"参数验证失败: {msg}")
            return False
        
        try:
            x = int(self.get_parameter("x", 0))
            y = int(self.get_parameter("y", 0))
            button = self.get_parameter("button", "left")
            clicks = int(self.get_parameter("clicks", 1))
            
            logger.info(f"鼠标点击: ({x}, {y}), 按钮={button}, 次数={clicks}")
            pyautogui.click(x=x, y=y, button=button, clicks=clicks)
            return True
        except Exception as e:
            logger.error(f"鼠标点击失败: {e}")
            return False
    
    def validate_parameters(self) -> tuple[bool, str]:
        x = self.get_parameter("x")
        y = self.get_parameter("y")
        
        # 坐标验证
        valid, msg = validate_coordinates(x, y)
        if not valid:
            return False, msg
        
        # 按钮验证
        button = self.get_parameter("button", "left")
        if button not in self.VALID_BUTTONS:
            return False, f"无效的鼠标按钮: {button}，有效值: {self.VALID_BUTTONS}"
        
        # 点击次数验证
        clicks = self.get_parameter("clicks", 1)
        if not isinstance(clicks, (int, float)) or int(clicks) < 1:
            return False, f"点击次数必须是正整数，当前值: {clicks}"
        if int(clicks) > 10:
            return False, f"点击次数过多 ({clicks})，最大允许 10 次"
        
        return True, ""


class MouseMoveModule(BaseModule):
    """鼠标移动模块"""
    
    MODULE_TYPE = "mouse_move"
    MODULE_NAME = "鼠标移动"
    CATEGORY = "鼠标操作"
    COLOR = "#F472B6"
    ICON = "↗️"
    DESCRIPTION = "移动鼠标到指定位置"
    DEFAULT_PARAMETERS = {
        "x": 0,
        "y": 0,
        "duration": 0.5
    }
    
    def execute(self, context: Any) -> bool:
        # 先验证参数
        valid, msg = self.validate_parameters()
        if not valid:
            logger.error(f"参数验证失败: {msg}")
            return False
        
        try:
            x = int(self.get_parameter("x", 0))
            y = int(self.get_parameter("y", 0))
            duration = float(self.get_parameter("duration", 0.5))
            
            logger.info(f"鼠标移动: ({x}, {y}), 时长={duration}s")
            pyautogui.moveTo(x=x, y=y, duration=duration)
            return True
        except Exception as e:
            logger.error(f"鼠标移动失败: {e}")
            return False
    
    def validate_parameters(self) -> tuple[bool, str]:
        x = self.get_parameter("x")
        y = self.get_parameter("y")
        
        # 坐标验证
        valid, msg = validate_coordinates(x, y)
        if not valid:
            return False, msg
        
        # 持续时间验证
        duration = self.get_parameter("duration", 0.5)
        valid, msg = validate_positive_number(duration, "移动时长")
        if not valid:
            return False, msg
        if duration > 60:
            return False, f"移动时长过长 ({duration}s)，最大允许 60 秒"
        
        return True, ""


class MouseDragModule(BaseModule):
    """鼠标拖拽模块"""
    
    MODULE_TYPE = "mouse_drag"
    MODULE_NAME = "鼠标拖拽"
    CATEGORY = "鼠标操作"
    COLOR = "#F472B6"
    ICON = "✋"
    DESCRIPTION = "从起点拖拽到终点"
    DEFAULT_PARAMETERS = {
        "start_x": 0,
        "start_y": 0,
        "end_x": 100,
        "end_y": 100,
        "duration": 0.5,
        "button": "left"
    }
    
    VALID_BUTTONS = ("left", "right", "middle")
    
    def execute(self, context: Any) -> bool:
        # 先验证参数
        valid, msg = self.validate_parameters()
        if not valid:
            logger.error(f"参数验证失败: {msg}")
            return False
        
        try:
            start_x = int(self.get_parameter("start_x", 0))
            start_y = int(self.get_parameter("start_y", 0))
            end_x = int(self.get_parameter("end_x", 100))
            end_y = int(self.get_parameter("end_y", 100))
            duration = float(self.get_parameter("duration", 0.5))
            button = self.get_parameter("button", "left")
            
            logger.info(f"鼠标拖拽: ({start_x}, {start_y}) -> ({end_x}, {end_y})")
            pyautogui.moveTo(start_x, start_y)
            pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration, button=button)
            return True
        except Exception as e:
            logger.error(f"鼠标拖拽失败: {e}")
            return False
    
    def validate_parameters(self) -> tuple[bool, str]:
        # 起点坐标验证
        start_x = self.get_parameter("start_x")
        start_y = self.get_parameter("start_y")
        valid, msg = validate_coordinates(start_x, start_y, "起点坐标")
        if not valid:
            return False, msg
        
        # 终点坐标验证
        end_x = self.get_parameter("end_x")
        end_y = self.get_parameter("end_y")
        valid, msg = validate_coordinates(end_x, end_y, "终点坐标")
        if not valid:
            return False, msg
        
        # 持续时间验证
        duration = self.get_parameter("duration", 0.5)
        valid, msg = validate_positive_number(duration, "拖拽时长")
        if not valid:
            return False, msg
        
        # 按钮验证
        button = self.get_parameter("button", "left")
        if button not in self.VALID_BUTTONS:
            return False, f"无效的鼠标按钮: {button}"
        
        return True, ""
