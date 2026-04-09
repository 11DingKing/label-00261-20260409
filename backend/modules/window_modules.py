#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
窗口操作模块
"""

import logging
import subprocess
import sys
from typing import Any, Optional, List
from .base_module import BaseModule

logger = logging.getLogger(__name__)


def _check_accessibility_permission() -> bool:
    """检查 macOS 辅助功能权限"""
    if sys.platform != "darwin":
        return True
    try:
        # 尝试执行一个简单的 AppleScript 来检测权限
        result = subprocess.run(
            ["osascript", "-e", 'tell application "System Events" to return name of first process'],
            capture_output=True, timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


def _check_wmctrl_available() -> bool:
    """检查 Linux wmctrl 是否可用"""
    if sys.platform not in ("linux", "linux2"):
        return True
    try:
        result = subprocess.run(["which", "wmctrl"], capture_output=True)
        return result.returncode == 0
    except Exception:
        return False


def _get_windows_by_title(title: str) -> List:
    """跨平台获取窗口列表"""
    if sys.platform == "win32":
        try:
            import pygetwindow as gw
            return gw.getWindowsWithTitle(title)
        except ImportError:
            import pyautogui
            return pyautogui.getWindowsWithTitle(title)
    return []


class WindowFocusModule(BaseModule):
    """窗口聚焦模块"""
    
    MODULE_TYPE = "window_focus"
    MODULE_NAME = "窗口聚焦"
    CATEGORY = "窗口操作"
    COLOR = "#C4B5FD"
    ICON = "🪟"
    DESCRIPTION = "激活指定窗口"
    DEFAULT_PARAMETERS = {
        "window_title": ""
    }
    
    def execute(self, context: Any) -> bool:
        try:
            title = self.get_parameter("window_title", "")
            if not title:
                logger.warning("未指定窗口标题")
                return False
            
            logger.info(f"聚焦窗口: {title}")
            
            # 跨平台窗口聚焦
            if sys.platform == "darwin":  # macOS
                if not _check_accessibility_permission():
                    logger.error("macOS 需要辅助功能权限，请在 系统偏好设置 > 安全性与隐私 > 隐私 > 辅助功能 中添加此应用")
                    return False
                script = f'''
                tell application "System Events"
                    set frontmost of (first process whose name contains "{title}") to true
                end tell
                '''
                result = subprocess.run(["osascript", "-e", script], capture_output=True)
                if result.returncode != 0:
                    logger.warning(f"未找到窗口或无法聚焦: {title}")
                    return False
            elif sys.platform == "win32":  # Windows
                windows = _get_windows_by_title(title)
                if windows:
                    windows[0].activate()
                else:
                    logger.warning(f"未找到窗口: {title}")
                    return False
            else:  # Linux
                if not _check_wmctrl_available():
                    logger.error("Linux 需要安装 wmctrl: sudo apt install wmctrl")
                    return False
                # 检测是否为 Wayland
                session_type = subprocess.run(
                    ["echo", "$XDG_SESSION_TYPE"], 
                    capture_output=True, shell=True, text=True
                ).stdout.strip()
                if "wayland" in session_type.lower():
                    logger.warning("Wayland 环境下窗口操作可能受限，建议使用 X11")
                result = subprocess.run(["wmctrl", "-a", title], capture_output=True)
                if result.returncode != 0:
                    logger.warning(f"未找到窗口: {title}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"窗口聚焦失败: {e}")
            return False


class WindowResizeModule(BaseModule):
    """窗口调整模块"""
    
    MODULE_TYPE = "window_resize"
    MODULE_NAME = "窗口调整"
    CATEGORY = "窗口操作"
    COLOR = "#C4B5FD"
    ICON = "📐"
    DESCRIPTION = "调整窗口大小和位置"
    DEFAULT_PARAMETERS = {
        "window_title": "",
        "x": 0,
        "y": 0,
        "width": 800,
        "height": 600
    }
    
    def execute(self, context: Any) -> bool:
        try:
            title = self.get_parameter("window_title", "")
            x = int(self.get_parameter("x", 0))
            y = int(self.get_parameter("y", 0))
            width = int(self.get_parameter("width", 800))
            height = int(self.get_parameter("height", 600))
            
            if not title:
                logger.warning("未指定窗口标题")
                return False
            
            logger.info(f"调整窗口: {title} -> ({x}, {y}, {width}x{height})")
            
            if sys.platform == "darwin":  # macOS
                if not _check_accessibility_permission():
                    logger.error("macOS 需要辅助功能权限，请在 系统偏好设置 > 安全性与隐私 > 隐私 > 辅助功能 中添加此应用")
                    return False
                script = f'''
                tell application "System Events"
                    tell (first process whose name contains "{title}")
                        set position of window 1 to {{{x}, {y}}}
                        set size of window 1 to {{{width}, {height}}}
                    end tell
                end tell
                '''
                result = subprocess.run(["osascript", "-e", script], capture_output=True)
                if result.returncode != 0:
                    logger.warning(f"未找到窗口或无法调整: {title}")
                    return False
            elif sys.platform == "win32":  # Windows
                windows = _get_windows_by_title(title)
                if windows:
                    win = windows[0]
                    win.moveTo(x, y)
                    win.resizeTo(width, height)
                else:
                    logger.warning(f"未找到窗口: {title}")
                    return False
            else:  # Linux
                if not _check_wmctrl_available():
                    logger.error("Linux 需要安装 wmctrl: sudo apt install wmctrl")
                    return False
                result = subprocess.run(
                    ["wmctrl", "-r", title, "-e", f"0,{x},{y},{width},{height}"],
                    capture_output=True
                )
                if result.returncode != 0:
                    logger.warning(f"未找到窗口: {title}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"窗口调整失败: {e}")
            return False
