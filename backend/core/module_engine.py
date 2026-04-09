#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块引擎
管理所有可用模块的注册和实例化
"""

import logging
from typing import Dict, Type, Optional
from modules.base_module import BaseModule

logger = logging.getLogger(__name__)


class ModuleEngine:
    """
    模块引擎
    负责模块的注册、查询和实例化
    """
    
    _instance: Optional['ModuleEngine'] = None
    _registry: Dict[str, Type[BaseModule]] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._load_builtin_modules()
        logger.info(f"模块引擎初始化完成，已注册 {len(self._registry)} 个模块")
    
    def _load_builtin_modules(self):
        """加载内置模块"""
        from modules.mouse_modules import MouseClickModule, MouseMoveModule
        from modules.keyboard_modules import KeyboardTypeModule, KeyboardPressModule
        from modules.flow_modules import DelayModule, LoopStartModule, LoopEndModule, ConditionModule, ParallelModule
        from modules.misc_modules import NotificationModule, MessageBoxModule, VariableSetModule, VariableGetModule
        
        builtin_modules = [
            MouseClickModule, MouseMoveModule,
            KeyboardTypeModule, KeyboardPressModule,
            DelayModule, LoopStartModule, LoopEndModule, ConditionModule, ParallelModule,
            NotificationModule, MessageBoxModule, VariableSetModule, VariableGetModule,
        ]
        
        for module_class in builtin_modules:
            self.register(module_class)
    
    def register(self, module_class: Type[BaseModule]) -> bool:
        """
        注册模块类
        
        Args:
            module_class: 模块类
            
        Returns:
            是否注册成功
        """
        module_type = module_class.MODULE_TYPE
        if module_type in self._registry:
            logger.warning(f"模块类型已存在，将被覆盖: {module_type}")
        
        self._registry[module_type] = module_class
        logger.debug(f"注册模块: {module_type}")
        return True
    
    def create(self, module_type: str, **kwargs) -> Optional[BaseModule]:
        """
        创建模块实例
        
        Args:
            module_type: 模块类型
            **kwargs: 模块参数
            
        Returns:
            模块实例
        """
        if module_type not in self._registry:
            logger.error(f"未知模块类型: {module_type}")
            return None
        
        module_class = self._registry[module_type]
        return module_class(**kwargs)
    
    def get_all_types(self) -> list[str]:
        """获取所有已注册的模块类型"""
        return list(self._registry.keys())
    
    def get_module_info(self, module_type: str) -> Optional[dict]:
        """
        获取模块信息
        
        Args:
            module_type: 模块类型
            
        Returns:
            模块信息字典
        """
        if module_type not in self._registry:
            return None
        
        module_class = self._registry[module_type]
        return {
            "type": module_class.MODULE_TYPE,
            "name": module_class.MODULE_NAME,
            "category": module_class.CATEGORY,
            "color": module_class.COLOR,
            "icon": module_class.ICON,
            "description": module_class.DESCRIPTION,
            "parameters": module_class.DEFAULT_PARAMETERS.copy()
        }
    
    def get_modules_by_category(self) -> Dict[str, list]:
        """
        按分类获取模块
        
        Returns:
            分类字典 {category: [module_info, ...]}
        """
        categories: Dict[str, list] = {}
        
        for module_type in self._registry:
            info = self.get_module_info(module_type)
            if info:
                category = info["category"]
                if category not in categories:
                    categories[category] = []
                categories[category].append(info)
        
        return categories
    
    def get_module_class(self, module_type: str) -> Optional[Type[BaseModule]]:
        """
        获取模块类
        
        Args:
            module_type: 模块类型
            
        Returns:
            模块类
        """
        return self._registry.get(module_type)
