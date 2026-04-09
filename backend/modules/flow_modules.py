#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
流程控制模块
"""

import logging
import time
import copy
import asyncio
from typing import Any, Dict, List, Optional
from enum import Enum
from dataclasses import dataclass, field
from .base_module import BaseModule

logger = logging.getLogger(__name__)


class MergeStrategy(Enum):
    """合并策略"""
    OVERWRITE = "overwrite"
    APPEND = "append"


class FailureStrategy(Enum):
    """失败处理策略"""
    FAIL_FAST = "fail_fast"
    BEST_EFFORT = "best_effort"
    RETRY = "retry"


@dataclass
class ParallelBranch:
    """并行分支"""
    branch_id: str
    name: str = "分支"
    module_ids: List[str] = field(default_factory=list)
    status: str = "idle"
    error: Optional[str] = None
    retry_count: int = 0
    result_context: Optional[Dict[str, Any]] = None


class ParallelModule(BaseModule):
    """并行执行模块"""
    
    MODULE_TYPE = "parallel"
    MODULE_NAME = "并行执行"
    CATEGORY = "流程控制"
    COLOR = "#F59E0B"
    ICON = "⚡"
    DESCRIPTION = "并行执行多个分支"
    DEFAULT_PARAMETERS = {
        "merge_strategy": "overwrite",
        "failure_strategy": "fail_fast",
        "max_retries": 2,
        "branches": []
    }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._branches: Dict[str, ParallelBranch] = {}
        self._container_position = {"x": 0, "y": 0}
        self._container_size = {"width": 600, "height": 400}
    
    @property
    def branches(self) -> Dict[str, ParallelBranch]:
        return self._branches
    
    def add_branch(self, name: str = "分支") -> str:
        """添加新分支"""
        import uuid
        branch_id = str(uuid.uuid4())
        branch = ParallelBranch(
            branch_id=branch_id,
            name=name,
            module_ids=[],
            status="idle"
        )
        self._branches[branch_id] = branch
        self._update_parameters()
        return branch_id
    
    def remove_branch(self, branch_id: str) -> bool:
        """移除分支"""
        if branch_id in self._branches:
            del self._branches[branch_id]
            self._update_parameters()
            return True
        return False
    
    def add_module_to_branch(self, branch_id: str, module_id: str) -> bool:
        """添加模块到分支"""
        if branch_id in self._branches:
            if module_id not in self._branches[branch_id].module_ids:
                self._branches[branch_id].module_ids.append(module_id)
                self._update_parameters()
                return True
        return False
    
    def remove_module_from_branch(self, branch_id: str, module_id: str) -> bool:
        """从分支移除模块"""
        if branch_id in self._branches:
            if module_id in self._branches[branch_id].module_ids:
                self._branches[branch_id].module_ids.remove(module_id)
                self._update_parameters()
                return True
        return False
    
    def get_branch_modules(self, branch_id: str) -> List[str]:
        """获取分支中的模块ID列表"""
        if branch_id in self._branches:
            return self._branches[branch_id].module_ids
        return []
    
    def set_branch_status(self, branch_id: str, status: str, error: str = None):
        """设置分支状态"""
        if branch_id in self._branches:
            self._branches[branch_id].status = status
            if error:
                self._branches[branch_id].error = error
    
    def set_container_position(self, x: float, y: float):
        """设置容器位置"""
        self._container_position = {"x": x, "y": y}
    
    def set_container_size(self, width: float, height: float):
        """设置容器大小"""
        self._container_size = {"width": width, "height": height}
    
    def _update_parameters(self):
        """更新参数中的分支信息"""
        branches_data = []
        for branch_id, branch in self._branches.items():
            branches_data.append({
                "branch_id": branch.branch_id,
                "name": branch.name,
                "module_ids": branch.module_ids.copy()
            })
        self.parameters["branches"] = branches_data
    
    def execute(self, context: Any) -> bool:
        """
        执行并行模块
        注意：实际的并行执行逻辑在 ExecutionEngine 中处理
        这里只做参数验证
        """
        merge_strategy = self.get_parameter("merge_strategy", "overwrite")
        failure_strategy = self.get_parameter("failure_strategy", "fail_fast")
        
        if merge_strategy not in ["overwrite", "append"]:
            logger.error(f"无效的合并策略: {merge_strategy}")
            return False
        
        if failure_strategy not in ["fail_fast", "best_effort", "retry"]:
            logger.error(f"无效的失败策略: {failure_strategy}")
            return False
        
        logger.info(f"并行模块准备执行: 合并策略={merge_strategy}, 失败策略={failure_strategy}")
        return True
    
    def to_dict(self) -> dict:
        """序列化为字典"""
        data = super().to_dict()
        data["container_position"] = self._container_position
        data["container_size"] = self._container_size
        data["branches"] = [
            {
                "branch_id": b.branch_id,
                "name": b.name,
                "module_ids": b.module_ids.copy(),
                "status": b.status,
                "error": b.error,
                "retry_count": b.retry_count
            }
            for b in self._branches.values()
        ]
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'ParallelModule':
        """从字典反序列化"""
        instance = cls(
            id=data.get("id"),
            name=data.get("name"),
            x=data.get("position", {}).get("x", 0),
            y=data.get("position", {}).get("y", 0),
            parameters=data.get("parameters", {})
        )
        
        if "container_position" in data:
            instance._container_position = data["container_position"]
        if "container_size" in data:
            instance._container_size = data["container_size"]
        
        if "branches" in data:
            for branch_data in data["branches"]:
                branch = ParallelBranch(
                    branch_id=branch_data.get("branch_id"),
                    name=branch_data.get("name", "分支"),
                    module_ids=branch_data.get("module_ids", []),
                    status=branch_data.get("status", "idle"),
                    error=branch_data.get("error"),
                    retry_count=branch_data.get("retry_count", 0)
                )
                instance._branches[branch.branch_id] = branch
        
        return instance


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
