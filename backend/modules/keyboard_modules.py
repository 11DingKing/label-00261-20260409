#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
键盘操作模块
"""

import logging
import sys
import pyautogui
import pyperclip
from typing import Any
from .base_module import BaseModule

logger = logging.getLogger(__name__)


def _get_paste_hotkey() -> tuple:
    """获取当前平台的粘贴快捷键"""
    if sys.platform == "darwin":
        return ("command", "v")
    return ("ctrl", "v")


class KeyboardTypeModule(BaseModule):
    """键盘输入模块"""
    
    MODULE_TYPE = "keyboard_type"
    MODULE_NAME = "键盘输入"
    CATEGORY = "键盘操作"
    COLOR = "#34D399"
    ICON = "⌨️"
    DESCRIPTION = "输入指定文本（支持中文）"
    DEFAULT_PARAMETERS = {
        "text": "",
        "interval": 0.05,
        "use_clipboard": True  # 是否使用剪贴板方式（支持中文）
    }
    
    def execute(self, context: Any) -> bool:
        try:
            text = str(self.get_parameter("text", ""))
            interval = float(self.get_parameter("interval", 0.05))
            use_clipboard = self.get_parameter("use_clipboard", True)
            
            if not text:
                logger.warning("输入文本为空")
                return True
            
            logger.info(f"键盘输入: {text[:20]}...")
            
            # 检测是否包含非 ASCII 字符（如中文）
            has_non_ascii = not text.isascii()
            
            if use_clipboard or has_non_ascii:
                # 使用剪贴板方式，支持中文等非 ASCII 字符
                old_clipboard = None
                try:
                    old_clipboard = pyperclip.paste()
                except Exception:
                    pass
                
                pyperclip.copy(text)
                pyautogui.hotkey(*_get_paste_hotkey())
                
                # 恢复原剪贴板内容
                if old_clipboard is not None:
                    try:
                        import time
                        time.sleep(0.1)
                        pyperclip.copy(old_clipboard)
                    except Exception:
                        pass
            else:
                # 纯 ASCII 使用 typewrite
                pyautogui.typewrite(text, interval=interval)
            
            return True
        except Exception as e:
            logger.error(f"键盘输入失败: {e}")
            return False


class KeyboardHotkeyModule(BaseModule):
    """快捷键模块"""
    
    MODULE_TYPE = "keyboard_hotkey"
    MODULE_NAME = "快捷键"
    CATEGORY = "键盘操作"
    COLOR = "#34D399"
    ICON = "⚡"
    DESCRIPTION = "按下组合快捷键"
    DEFAULT_PARAMETERS = {
        "keys": "ctrl,c"  # 逗号分隔的按键
    }
    
    def execute(self, context: Any) -> bool:
        try:
            keys_str = self.get_parameter("keys", "")
            if not keys_str:
                logger.warning("快捷键为空")
                return True
            
            keys = [k.strip() for k in keys_str.split(",")]
            logger.info(f"快捷键: {'+'.join(keys)}")
            pyautogui.hotkey(*keys)
            return True
        except Exception as e:
            logger.error(f"快捷键执行失败: {e}")
            return False


class KeyboardPressModule(BaseModule):
    """按键模块"""
    
    MODULE_TYPE = "keyboard_press"
    MODULE_NAME = "按键"
    CATEGORY = "键盘操作"
    COLOR = "#34D399"
    ICON = "🔘"
    DESCRIPTION = "按下单个按键"
    DEFAULT_PARAMETERS = {
        "key": "enter",
        "presses": 1,
        "interval": 0.1
    }
    
    def execute(self, context: Any) -> bool:
        try:
            key = self.get_parameter("key", "enter")
            presses = int(self.get_parameter("presses", 1))
            interval = float(self.get_parameter("interval", 0.1))
            
            logger.info(f"按键: {key}, 次数={presses}")
            pyautogui.press(key, presses=presses, interval=interval)
            return True
        except Exception as e:
            logger.error(f"按键执行失败: {e}")
            return False
