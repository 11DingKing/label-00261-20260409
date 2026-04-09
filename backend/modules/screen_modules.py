#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
屏幕操作模块
"""

import logging
import os
import sys
from datetime import datetime
from typing import Any, Optional
import pyautogui
from .base_module import BaseModule

logger = logging.getLogger(__name__)

# 检测 opencv 是否可用（用于 confidence 参数）
_OPENCV_AVAILABLE = False
try:
    import cv2
    _OPENCV_AVAILABLE = True
except ImportError:
    logger.warning("opencv-python 未安装，图像识别的 confidence 参数将不可用")


class ScreenshotModule(BaseModule):
    """截图模块"""
    
    MODULE_TYPE = "screenshot"
    MODULE_NAME = "截图"
    CATEGORY = "屏幕操作"
    COLOR = "#FBBF24"
    ICON = "📷"
    DESCRIPTION = "截取屏幕图像"
    DEFAULT_PARAMETERS = {
        "region_x": 0,
        "region_y": 0,
        "region_width": 0,  # 0 表示全屏
        "region_height": 0,
        "save_path": ""  # 空表示不保存
    }
    
    def execute(self, context: Any) -> bool:
        try:
            x = int(self.get_parameter("region_x", 0))
            y = int(self.get_parameter("region_y", 0))
            width = int(self.get_parameter("region_width", 0))
            height = int(self.get_parameter("region_height", 0))
            save_path = self.get_parameter("save_path", "")
            
            # 确定截图区域
            region = None
            if width > 0 and height > 0:
                region = (x, y, width, height)
            
            # 截图
            screenshot = pyautogui.screenshot(region=region)
            
            # 保存
            if save_path:
                # 确保目录存在
                os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
                screenshot.save(save_path)
                logger.info(f"截图已保存: {save_path}")
            else:
                # 生成默认文件名
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                default_path = f"screenshots/screenshot_{timestamp}.png"
                os.makedirs("screenshots", exist_ok=True)
                screenshot.save(default_path)
                logger.info(f"截图已保存: {default_path}")
            
            # 存入上下文供后续使用
            context.variables["_last_screenshot"] = screenshot
            return True
            
        except Exception as e:
            logger.error(f"截图失败: {e}")
            return False


class ImageFindModule(BaseModule):
    """图像查找模块"""
    
    MODULE_TYPE = "image_find"
    MODULE_NAME = "图像查找"
    CATEGORY = "屏幕操作"
    COLOR = "#FBBF24"
    ICON = "🔍"
    DESCRIPTION = "在屏幕上查找指定图像"
    DEFAULT_PARAMETERS = {
        "image_path": "",
        "confidence": 0.9,
        "click_if_found": False,
        "timeout": 0  # 超时时间（秒），0 表示只查找一次
    }
    
    def execute(self, context: Any) -> bool:
        try:
            image_path = self.get_parameter("image_path", "")
            confidence = float(self.get_parameter("confidence", 0.9))
            click_if_found = self.get_parameter("click_if_found", False)
            timeout = float(self.get_parameter("timeout", 0))
            
            if not image_path:
                logger.warning("未指定图像路径")
                return False
            
            if not os.path.exists(image_path):
                logger.error(f"图像文件不存在: {image_path}")
                return False
            
            # 查找图像
            logger.info(f"查找图像: {image_path}, 置信度={confidence}")
            
            # 检查是否可以使用 confidence 参数
            use_confidence = _OPENCV_AVAILABLE and confidence < 1.0
            if not _OPENCV_AVAILABLE and confidence < 1.0:
                logger.warning("opencv-python 未安装，将使用精确匹配（confidence=1.0）")
            
            location = None
            import time
            start_time = time.time()
            
            while True:
                try:
                    if use_confidence:
                        location = pyautogui.locateOnScreen(image_path, confidence=confidence)
                    else:
                        location = pyautogui.locateOnScreen(image_path)
                except pyautogui.ImageNotFoundException:
                    location = None
                except Exception as e:
                    # macOS 可能需要屏幕录制权限
                    if sys.platform == "darwin" and "screen" in str(e).lower():
                        logger.error("macOS 需要屏幕录制权限，请在 系统偏好设置 > 安全性与隐私 > 隐私 > 屏幕录制 中添加此应用")
                        return False
                    raise
                
                if location or timeout <= 0:
                    break
                    
                if time.time() - start_time >= timeout:
                    break
                    
                time.sleep(0.5)
            
            if location:
                center = pyautogui.center(location)
                logger.info(f"找到图像: 位置=({center.x}, {center.y})")
                
                # 存入上下文
                context.variables["_image_found"] = True
                context.variables["_image_x"] = center.x
                context.variables["_image_y"] = center.y
                
                # 点击
                if click_if_found:
                    pyautogui.click(center.x, center.y)
                    logger.info("已点击找到的图像")
                
                return True
            else:
                logger.info("未找到图像")
                context.variables["_image_found"] = False
                return True  # 未找到不算失败
                
        except Exception as e:
            logger.error(f"图像查找失败: {e}")
            return False
