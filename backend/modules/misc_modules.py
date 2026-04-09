#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
其他模块
"""

import logging
import subprocess
import platform
from typing import Any
from PyQt6.QtWidgets import QMessageBox
from .base_module import BaseModule

logger = logging.getLogger(__name__)


class NotificationModule(BaseModule):
    """系统通知模块"""
    
    MODULE_TYPE = "notification"
    MODULE_NAME = "通知"
    CATEGORY = "其他"
    COLOR = "#F59E0B"
    ICON = "🔔"
    DESCRIPTION = "显示系统通知"
    DEFAULT_PARAMETERS = {
        "title": "通知",
        "message": ""
    }
    
    def execute(self, context: Any) -> bool:
        try:
            title = self.get_parameter("title", "通知")
            message = self.get_parameter("message", "")
            
            logger.info(f"显示通知: {title} - {message}")
            
            system = platform.system()
            
            if system == "Darwin":  # macOS
                script = f'display notification "{message}" with title "{title}"'
                subprocess.run(["osascript", "-e", script], check=True)
            elif system == "Linux":
                subprocess.run(["notify-send", title, message], check=True)
            elif system == "Windows":
                # Windows 使用 PowerShell
                ps_script = f'''
                [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
                $template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
                $textNodes = $template.GetElementsByTagName("text")
                $textNodes.Item(0).AppendChild($template.CreateTextNode("{title}")) | Out-Null
                $textNodes.Item(1).AppendChild($template.CreateTextNode("{message}")) | Out-Null
                $toast = [Windows.UI.Notifications.ToastNotification]::new($template)
                [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("ComputerAutomate").Show($toast)
                '''
                subprocess.run(["powershell", "-Command", ps_script], check=True)
            else:
                logger.warning(f"不支持的系统: {system}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"显示通知失败: {e}")
            return False


class MessageBoxModule(BaseModule):
    """消息框模块"""
    
    MODULE_TYPE = "message_box"
    MODULE_NAME = "消息框"
    CATEGORY = "其他"
    COLOR = "#9CA3AF"
    ICON = "💬"
    DESCRIPTION = "显示消息对话框"
    DEFAULT_PARAMETERS = {
        "title": "提示",
        "message": "",
        "type": "info"  # info, warning, error
    }
    
    def execute(self, context: Any) -> bool:
        try:
            title = self.get_parameter("title", "提示")
            message = self.get_parameter("message", "")
            msg_type = self.get_parameter("type", "info")
            
            logger.info(f"显示消息框: [{msg_type}] {title} - {message}")
            
            # 创建消息框
            msg_box = QMessageBox()
            msg_box.setWindowTitle(title)
            msg_box.setText(message)
            
            if msg_type == "warning":
                msg_box.setIcon(QMessageBox.Icon.Warning)
            elif msg_type == "error":
                msg_box.setIcon(QMessageBox.Icon.Critical)
            else:
                msg_box.setIcon(QMessageBox.Icon.Information)
            
            msg_box.exec()
            return True
            
        except Exception as e:
            logger.error(f"显示消息框失败: {e}")
            return False


class VariableSetModule(BaseModule):
    """设置变量模块"""
    
    MODULE_TYPE = "variable_set"
    MODULE_NAME = "设置变量"
    CATEGORY = "其他"
    COLOR = "#818CF8"
    ICON = "📝"
    DESCRIPTION = "设置变量值"
    DEFAULT_PARAMETERS = {
        "name": "",
        "value": ""
    }
    
    def execute(self, context: Any) -> bool:
        try:
            name = self.get_parameter("name", "")
            value = self.get_parameter("value", "")
            
            if not name:
                logger.warning("变量名为空")
                return False
            
            context.variables[name] = value
            logger.info(f"设置变量: {name} = {value}")
            return True
            
        except Exception as e:
            logger.error(f"设置变量失败: {e}")
            return False


class VariableGetModule(BaseModule):
    """获取变量模块"""
    
    MODULE_TYPE = "variable_get"
    MODULE_NAME = "获取变量"
    CATEGORY = "其他"
    COLOR = "#818CF8"
    ICON = "📖"
    DESCRIPTION = "获取变量值"
    DEFAULT_PARAMETERS = {
        "name": "",
        "default": ""
    }
    
    def execute(self, context: Any) -> bool:
        try:
            name = self.get_parameter("name", "")
            default = self.get_parameter("default", "")
            
            if not name:
                logger.warning("变量名为空")
                return False
            
            value = context.variables.get(name, default)
            logger.info(f"获取变量: {name} = {value}")
            
            # 将获取的值存入特殊变量供后续使用
            context.variables["_last_value"] = value
            return True
            
        except Exception as e:
            logger.error(f"获取变量失败: {e}")
            return False
