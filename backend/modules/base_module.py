#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础模块类
所有模块的抽象基类
"""

import uuid
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class ModulePort:
    """模块端口"""
    name: str
    port_type: str  # "input" or "output"
    data_type: str = "flow"  # "flow", "data", "condition"


class BaseModule(ABC):
    """
    基础模块抽象类
    所有具体模块必须继承此类
    """
    
    # 子类必须覆盖的类属性
    MODULE_TYPE: str = "base"
    MODULE_NAME: str = "基础模块"
    CATEGORY: str = "其他"
    COLOR: str = "#607D8B"
    ICON: str = "⚙️"
    DESCRIPTION: str = "基础模块"
    DEFAULT_PARAMETERS: Dict[str, Any] = {}
    
    def __init__(self, 
                 id: str = None,
                 name: str = None,
                 x: float = 0,
                 y: float = 0,
                 parameters: Dict[str, Any] = None):
        """
        初始化模块
        
        Args:
            id: 模块唯一ID
            name: 模块显示名称
            x: X坐标
            y: Y坐标
            parameters: 模块参数
        """
        self.id = id or str(uuid.uuid4())
        self.name = name or self.MODULE_NAME
        self.x = x
        self.y = y
        self.parameters = {**self.DEFAULT_PARAMETERS, **(parameters or {})}
        
        # 端口定义
        self.input_ports: list[ModulePort] = [ModulePort("input", "input", "flow")]
        self.output_ports: list[ModulePort] = [ModulePort("output", "output", "flow")]
    
    @property
    def module_type(self) -> str:
        """获取模块类型"""
        return self.MODULE_TYPE
    
    @abstractmethod
    def execute(self, context: Any) -> bool:
        """
        执行模块逻辑
        
        Args:
            context: 执行上下文
            
        Returns:
            是否执行成功
        """
        pass
    
    def validate_parameters(self) -> tuple[bool, str]:
        """
        验证参数
        
        Returns:
            (是否有效, 错误信息)
        """
        return True, ""
    
    def get_parameter(self, key: str, default: Any = None) -> Any:
        """获取参数值"""
        return self.parameters.get(key, default)
    
    def set_parameter(self, key: str, value: Any):
        """设置参数值"""
        self.parameters[key] = value
    
    def to_dict(self) -> dict:
        """序列化为字典"""
        return {
            "id": self.id,
            "type": self.MODULE_TYPE,
            "name": self.name,
            "position": {"x": self.x, "y": self.y},
            "parameters": self.parameters.copy()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'BaseModule':
        """从字典反序列化"""
        return cls(
            id=data.get("id"),
            name=data.get("name"),
            x=data.get("position", {}).get("x", 0),
            y=data.get("position", {}).get("y", 0),
            parameters=data.get("parameters", {})
        )
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.id[:8]} name={self.name}>"
