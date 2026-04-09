#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块面板 - 现代化设计
显示可用模块列表，支持拖拽到画布
"""

import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QLabel, QFrame,
    QHBoxLayout, QLineEdit
)
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData
from PyQt6.QtGui import QDrag

from core.module_engine import ModuleEngine
from .styles import COLORS, FONTS, RADIUS

logger = logging.getLogger(__name__)


class ModuleButton(QFrame):
    """模块按钮 - 仅支持拖拽到画布生成控件"""
    
    def __init__(self, module_info: dict, parent=None):
        super().__init__(parent)
        self.module_info = module_info
        
        color = module_info.get("color", "#607D8B")
        self._color = color
        
        # 布局
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)
        
        # 图标
        icon = module_info.get("icon", "⚙️")
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 14px; background: transparent;")
        layout.addWidget(icon_label)
        
        # 名称
        name = module_info.get("name", "模块")
        name_label = QLabel(name)
        name_label.setStyleSheet(f"""
            color: {COLORS["text_secondary"]};
            font-size: {FONTS["size_base"]};
            font-weight: {FONTS["weight_medium"]};
            background: transparent;
        """)
        self._name_label = name_label
        layout.addWidget(name_label)
        layout.addStretch()
        
        self.setStyleSheet(f"""
            ModuleButton {{
                background-color: transparent;
                border: none;
                border-left: 3px solid transparent;
                border-radius: 6px;
                margin: 2px 8px;
            }}
            ModuleButton:hover {{
                background-color: {COLORS["bg_overlay"]};
                border-left-color: {color};
            }}
        """)
        
        self.setCursor(Qt.CursorShape.OpenHandCursor)
    
    def enterEvent(self, event):
        self._name_label.setStyleSheet(f"""
            color: {COLORS["text_primary"]};
            font-size: {FONTS["size_base"]};
            font-weight: {FONTS["weight_medium"]};
            background: transparent;
        """)
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        self._name_label.setStyleSheet(f"""
            color: {COLORS["text_secondary"]};
            font-size: {FONTS["size_base"]};
            font-weight: {FONTS["weight_medium"]};
            background: transparent;
        """)
        super().leaveEvent(event)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)
    
    def mouseReleaseEvent(self, event):
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)
    
    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            drag = QDrag(self)
            mime_data = QMimeData()
            mime_data.setText(self.module_info["type"])
            drag.setMimeData(mime_data)
            drag.exec(Qt.DropAction.CopyAction)
            self.setCursor(Qt.CursorShape.OpenHandCursor)


class ModulePanel(QWidget):
    """模块面板"""
    
    module_dragged = pyqtSignal(str)  # 拖拽信号
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.module_engine = ModuleEngine()
        
        self.setObjectName("modulePanel")
        self.setFixedWidth(260)
        
        self._setup_ui()
        self._apply_style()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 头部区域
        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS["bg_surface"]};
                border-bottom: 1px solid {COLORS["border"]};
            }}
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(16, 16, 16, 12)
        header_layout.setSpacing(12)
        
        # 标题
        title = QLabel("📦 模块库")
        title.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_primary"]};
                font-size: {FONTS["size_lg"]};
                font-weight: {FONTS["weight_semibold"]};
            }}
        """)
        header_layout.addWidget(title)
        
        # 提示文字
        hint = QLabel("拖拽模块到画布")
        hint.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_muted"]};
                font-size: {FONTS["size_xs"]};
            }}
        """)
        header_layout.addWidget(hint)
        
        # 搜索框
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 搜索模块...")
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS["bg_overlay"]};
                border: 1px solid {COLORS["border"]};
                border-radius: {RADIUS["md"]};
                padding: 10px 14px;
                color: {COLORS["text_primary"]};
                font-size: {FONTS["size_base"]};
            }}
            QLineEdit:focus {{
                border-color: {COLORS["primary"]};
                background-color: {COLORS["bg_muted"]};
            }}
            QLineEdit::placeholder {{
                color: {COLORS["text_muted"]};
            }}
        """)
        self.search_input.textChanged.connect(self._on_search)
        header_layout.addWidget(self.search_input)
        
        layout.addWidget(header)
        
        # 滚动区域
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: {COLORS["bg_elevated"]};
            }}
        """)
        
        # 内容容器
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 8, 0, 8)
        self.content_layout.setSpacing(0)
        
        self._populate_modules()
        
        scroll.setWidget(self.content)
        layout.addWidget(scroll)
    
    def _populate_modules(self, filter_text: str = ""):
        # 清除现有内容
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        categories = self.module_engine.get_modules_by_category()
        category_order = ["鼠标操作", "键盘操作", "流程控制", "屏幕操作", "窗口操作", "其他"]
        category_icons = {
            "鼠标操作": "🖱️",
            "键盘操作": "⌨️",
            "流程控制": "🔀",
            "屏幕操作": "🖥️",
            "窗口操作": "🪟",
            "其他": "📎"
        }
        
        filter_lower = filter_text.lower()
        
        for category in category_order:
            if category not in categories:
                continue
            
            modules = categories[category]
            
            # 过滤模块
            if filter_text:
                modules = [m for m in modules if filter_lower in m.get("name", "").lower()]
                if not modules:
                    continue
            
            # 分类标签
            cat_icon = category_icons.get(category, "📁")
            cat_label = QLabel(f"  {cat_icon}  {category}")
            cat_label.setStyleSheet(f"""
                QLabel {{
                    color: {COLORS["text_muted"]};
                    font-size: {FONTS["size_xs"]};
                    font-weight: {FONTS["weight_semibold"]};
                    padding: 16px 16px 8px 16px;
                    text-transform: uppercase;
                    letter-spacing: 0.5px;
                }}
            """)
            self.content_layout.addWidget(cat_label)
            
            # 模块按钮
            for module_info in modules:
                btn = ModuleButton(module_info)
                self.content_layout.addWidget(btn)
        
        self.content_layout.addStretch()
    
    def _on_search(self, text: str):
        self._populate_modules(text)
    
    def _apply_style(self):
        self.setStyleSheet(f"""
            QWidget#modulePanel {{
                background-color: {COLORS["bg_elevated"]};
                border-right: 1px solid {COLORS["border"]};
            }}
        """)
