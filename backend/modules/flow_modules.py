#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
流程控制模块
"""

import logging
import time
from typing import Any
from .base_module import BaseModule

logger = logging.getLogger(__name__)


class DelayModule(BaseModule):
    """延时模块"""
    
    MODULE_TYPE = "delay"
    MODULE_NAME = "延时"
    CATEGORY = "流程控制"
    COLOR = "#60A5FA"
    ICON = "⏱️"
    DESCRIPTION = "等待指定时间"
    DEFAULT_PARAMETERS = {
        "seconds": 1.0
    }
    
    def execute(self, context: Any) -> bool:
        try:
            seconds = float(self.get_parameter("seconds", 1.0))
            logger.info(f"延时: {seconds}秒")
            time.sleep(seconds)
            return True
        except Exception as e:
            logger.error(f"延时执行失败: {e}")
            return False
    
    def validate_parameters(self) -> tuple[bool, str]:
        seconds = self.get_parameter("seconds")
        if not isinstance(seconds, (int, float)) or seconds < 0:
            return False, "延时时间必须是非负数"
        return True, ""


class LoopStartModule(BaseModule):
    """循环开始模块"""
    
    MODULE_TYPE = "loop_start"
    MODULE_NAME = "循环开始"
    CATEGORY = "流程控制"
    COLOR = "#A78BFA"
    ICON = "🔄"
    DESCRIPTION = "开始一个循环"
    DEFAULT_PARAMETERS = {
        "count": 3
    }
    
    def execute(self, context: Any) -> bool:
        count = int(self.get_parameter("count", 3))
        logger.info(f"循环开始: 共 {count} 次")
        return True
    
    def validate_parameters(self) -> tuple[bool, str]:
        count = self.get_parameter("count")
        if not isinstance(count, int) or count < 1:
            return False, "循环次数必须是正整数"
        return True, ""


class LoopEndModule(BaseModule):
    """循环结束模块"""
    
    MODULE_TYPE = "loop_end"
    MODULE_NAME = "循环结束"
    CATEGORY = "流程控制"
    COLOR = "#A78BFA"
    ICON = "🔚"
    DESCRIPTION = "结束循环"
    DEFAULT_PARAMETERS = {}
    
    def execute(self, context: Any) -> bool:
        logger.info("循环结束")
        return True


class ConditionModule(BaseModule):
    """条件判断模块"""
    
    MODULE_TYPE = "condition"
    MODULE_NAME = "条件判断"
    CATEGORY = "流程控制"
    COLOR = "#FB7185"
    ICON = "❓"
    DESCRIPTION = "根据条件分支执行"
    DEFAULT_PARAMETERS = {
        "variable": "",
        "operator": "==",  # ==, !=, >, <, >=, <=
        "value": ""
    }
    
    def execute(self, context: Any) -> bool:
        try:
            var_name = self.get_parameter("variable", "")
            operator = self.get_parameter("operator", "==")
            compare_value = self.get_parameter("value", "")
            
            # 从上下文获取变量值
            var_value = context.variables.get(var_name, "")
            
            # 尝试转换为数字进行比较
            try:
                var_value = float(var_value)
                compare_value = float(compare_value)
            except (ValueError, TypeError):
                pass
            
            # 执行比较
            result = False
            if operator == "==":
                result = var_value == compare_value
            elif operator == "!=":
                result = var_value != compare_value
            elif operator == ">":
                result = var_value > compare_value
            elif operator == "<":
                result = var_value < compare_value
            elif operator == ">=":
                result = var_value >= compare_value
            elif operator == "<=":
                result = var_value <= compare_value
            
            logger.info(f"条件判断: {var_name} {operator} {compare_value} = {result}")
            
            # 将结果存入上下文
            context.variables["_condition_result"] = result
            return True
            
        except Exception as e:
            logger.error(f"条件判断失败: {e}")
            return False
