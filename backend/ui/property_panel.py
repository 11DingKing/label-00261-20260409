#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
属性面板 - 现代化设计
显示和编辑选中模块的属性
"""

import logging
from typing import Optional, Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QSpinBox, QDoubleSpinBox, QComboBox, QScrollArea, QFrame,
    QPushButton, QFileDialog, QStyledItemDelegate
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPalette, QColor

from modules.base_module import BaseModule
from .styles import COLORS, FONTS, RADIUS

logger = logging.getLogger(__name__)


def _setup_combobox_style(combo: QComboBox, input_style: str, input_focus: str):
    """设置 QComboBox 的完整样式，包括下拉列表"""
    # 解析背景色
    bg_color = QColor(COLORS["bg_surface"])
    text_color = QColor(COLORS["text_secondary"])
    
    combo.setStyleSheet(f"""
        QComboBox {{
            {input_style}
        }}
        QComboBox:focus {{
            {input_focus}
        }}
        QComboBox::drop-down {{
            border: none;
            width: 30px;
        }}
        QComboBox::down-arrow {{
            image: none;
            border: none;
        }}
        QComboBox QAbstractItemView {{
            background-color: {COLORS["bg_surface"]};
            border: 1px solid {COLORS["border"]};
            selection-background-color: {COLORS["primary"]};
            outline: none;
        }}
    """)
    
    # 限制可见项数为实际项数，避免底部空白
    combo.setMaxVisibleItems(combo.count())
    
    # 使用 QPalette 设置下拉列表的背景色
    view = combo.view()
    palette = view.palette()
    palette.setColor(QPalette.ColorRole.Base, bg_color)
    palette.setColor(QPalette.ColorRole.Window, bg_color)
    palette.setColor(QPalette.ColorRole.Text, text_color)
    view.setPalette(palette)
    
    # 设置 viewport 的背景
    view.viewport().setAutoFillBackground(True)
    viewport_palette = view.viewport().palette()
    viewport_palette.setColor(QPalette.ColorRole.Base, bg_color)
    viewport_palette.setColor(QPalette.ColorRole.Window, bg_color)
    view.viewport().setPalette(viewport_palette)
    
    view.setStyleSheet(f"""
        QListView {{
            background-color: {COLORS["bg_surface"]};
            border: none;
            outline: none;
        }}
        QListView::item {{
            padding: 6px 12px;
            color: {COLORS["text_secondary"]};
            background-color: {COLORS["bg_surface"]};
        }}
        QListView::item:hover {{
            background-color: {COLORS["bg_overlay"]};
            color: {COLORS["text_primary"]};
        }}
        QListView::item:selected {{
            background-color: {COLORS["primary"]};
            color: {COLORS["text_primary"]};
        }}
    """)


class PropertyPanel(QWidget):
    """属性面板 - 现代化设计"""
    
    property_changed = pyqtSignal(str, str, object)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_module: Optional[BaseModule] = None
        self._editors: Dict[str, QWidget] = {}
        
        self.setObjectName("propertyPanel")
        self.setFixedWidth(300)
        
        self._setup_ui()
        self._apply_style()
    
    def _setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        # 头部
        header = QFrame()
        header.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS["bg_surface"]};
                border-bottom: 1px solid {COLORS["border"]};
            }}
        """)
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(16, 16, 16, 16)
        
        self.title_label = QLabel("⚙️ 属性")
        self.title_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_primary"]};
                font-size: {FONTS["size_lg"]};
                font-weight: {FONTS["weight_semibold"]};
            }}
        """)
        header_layout.addWidget(self.title_label)
        
        self.main_layout.addWidget(header)
        
        # 滚动区域
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(f"""
            QScrollArea {{
                border: none;
                background-color: {COLORS["bg_elevated"]};
            }}
        """)
        
        # 内容容器
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(12, 12, 12, 12)
        self.content_layout.setSpacing(12)
        
        # 空状态提示
        self.empty_widget = QWidget()
        empty_layout = QVBoxLayout(self.empty_widget)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(8)
        
        empty_icon = QLabel("🎯")
        empty_icon.setStyleSheet("font-size: 32px;")
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_icon)
        
        empty_text = QLabel("选择一个模块\n查看其属性")
        empty_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_text.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_muted"]};
                font-size: {FONTS["size_base"]};
                line-height: 1.6;
            }}
        """)
        empty_layout.addWidget(empty_text)
        
        self.content_layout.addWidget(self.empty_widget)
        self.content_layout.addStretch()
        
        self.scroll.setWidget(self.content)
        self.main_layout.addWidget(self.scroll)
    
    def _apply_style(self):
        self.setStyleSheet(f"""
            QWidget#propertyPanel {{
                background-color: {COLORS["bg_elevated"]};
                border-left: 1px solid {COLORS["border"]};
            }}
        """)
    
    def set_module(self, module: Optional[BaseModule]):
        self.current_module = module
        self._clear_editors()
        
        if module is None:
            self.empty_widget.show()
            self.title_label.setText("⚙️ 属性")
            return
        
        self.empty_widget.hide()
        self.title_label.setText(f"{module.ICON} {module.name}")
        
        # 模块信息卡片
        info_frame = QFrame()
        info_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS["bg_surface"]};
                border: 1px solid {COLORS["border"]};
                border-radius: {RADIUS["lg"]};
            }}
        """)
        info_layout = QVBoxLayout(info_frame)
        info_layout.setContentsMargins(14, 12, 14, 12)
        info_layout.setSpacing(10)
        
        # 类型行
        type_row = QHBoxLayout()
        type_row.setSpacing(8)
        
        # 彩色指示条
        color_bar = QFrame()
        color_bar.setFixedSize(4, 20)
        color_bar.setStyleSheet(f"""
            QFrame {{
                background-color: {module.COLOR};
                border-radius: 2px;
            }}
        """)
        type_row.addWidget(color_bar)
        
        type_name = QLabel(module.MODULE_NAME)
        type_name.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_primary"]};
                font-size: {FONTS["size_base"]};
                font-weight: {FONTS["weight_semibold"]};
            }}
        """)
        type_row.addWidget(type_name)
        type_row.addStretch()
        info_layout.addLayout(type_row)
        
        # 描述
        desc_label = QLabel(module.DESCRIPTION)
        desc_label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_muted"]};
                font-size: {FONTS["size_sm"]};
                line-height: 1.4;
            }}
        """)
        desc_label.setWordWrap(True)
        info_layout.addWidget(desc_label)
        
        self.content_layout.insertWidget(0, info_frame)
        
        # 参数编辑器
        if module.parameters:
            params_frame = QFrame()
            params_frame.setStyleSheet(f"""
                QFrame {{
                    background-color: {COLORS["bg_surface"]};
                    border: 1px solid {COLORS["border"]};
                    border-radius: {RADIUS["lg"]};
                }}
            """)
            params_layout = QVBoxLayout(params_frame)
            params_layout.setContentsMargins(14, 12, 14, 14)
            params_layout.setSpacing(14)
            
            # 参数标题
            params_header = QHBoxLayout()
            params_title = QLabel("参数配置")
            params_title.setStyleSheet(f"""
                QLabel {{
                    color: {COLORS["text_primary"]};
                    font-size: {FONTS["size_base"]};
                    font-weight: {FONTS["weight_semibold"]};
                }}
            """)
            params_header.addWidget(params_title)
            params_header.addStretch()
            params_layout.addLayout(params_header)
            
            for key, value in module.parameters.items():
                editor = self._create_editor(key, value)
                params_layout.addWidget(editor)
            
            self.content_layout.insertWidget(1, params_frame)
    
    def _clear_editors(self):
        self._editors.clear()
        while self.content_layout.count() > 2:
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
    
    def _create_editor(self, key: str, value: Any) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        
        # 标签
        label = QLabel(self._format_key(key))
        label.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_secondary"]};
                font-size: {FONTS["size_sm"]};
            }}
        """)
        layout.addWidget(label)
        
        # 通用输入框样式
        input_style = f"""
            background-color: {COLORS["bg_base"]};
            border: 1px solid {COLORS["border"]};
            border-radius: {RADIUS["md"]};
            padding: 8px 12px;
            color: {COLORS["text_primary"]};
            font-size: {FONTS["size_base"]};
        """
        input_focus = f"""
            border-color: {COLORS["primary"]};
        """
        
        editor = None
        
        if isinstance(value, bool):
            editor = QComboBox()
            editor.addItems(["False", "True"])
            editor.setCurrentText(str(value))
            editor.currentTextChanged.connect(
                lambda v, k=key: self._on_value_changed(k, v == "True")
            )
            _setup_combobox_style(editor, input_style, input_focus)
        elif isinstance(value, int):
            editor = QSpinBox()
            editor.setRange(-999999, 999999)
            editor.setValue(value)
            editor.valueChanged.connect(
                lambda v, k=key: self._on_value_changed(k, v)
            )
            editor.setStyleSheet(f"""
                QSpinBox {{ {input_style} }}
                QSpinBox:focus {{ {input_focus} }}
                QSpinBox::up-button, QSpinBox::down-button {{
                    width: 0;
                    border: none;
                }}
            """)
        elif isinstance(value, float):
            editor = QDoubleSpinBox()
            editor.setRange(-999999.0, 999999.0)
            editor.setDecimals(2)
            editor.setValue(value)
            editor.valueChanged.connect(
                lambda v, k=key: self._on_value_changed(k, v)
            )
            editor.setStyleSheet(f"""
                QDoubleSpinBox {{ {input_style} }}
                QDoubleSpinBox:focus {{ {input_focus} }}
                QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
                    width: 0;
                    border: none;
                }}
            """)
        elif key in ["button", "type", "operator", "key"]:
            editor = QComboBox()
            if key == "button":
                editor.addItems(["left", "right", "middle"])
            elif key == "type":
                editor.addItems(["info", "warning", "error"])
            elif key == "operator":
                editor.addItems(["==", "!=", ">", "<", ">=", "<="])
            elif key == "key":
                # 常用按键列表
                common_keys = [
                    "enter", "tab", "space", "backspace", "delete", "escape",
                    "up", "down", "left", "right",
                    "home", "end", "pageup", "pagedown",
                    "f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12",
                    "ctrl", "alt", "shift", "command",
                ]
                editor.addItems(common_keys)
            
            editor.setCurrentText(str(value))
            editor.currentTextChanged.connect(
                lambda v, k=key: self._on_value_changed(k, v)
            )
            _setup_combobox_style(editor, input_style, input_focus)
        elif key.endswith("_path"):
            path_container = QWidget()
            path_layout = QHBoxLayout(path_container)
            path_layout.setContentsMargins(0, 0, 0, 0)
            path_layout.setSpacing(8)
            
            path_edit = QLineEdit(str(value))
            path_edit.textChanged.connect(
                lambda v, k=key: self._on_value_changed(k, v)
            )
            path_edit.setStyleSheet(f"""
                QLineEdit {{ {input_style} }}
                QLineEdit:focus {{ {input_focus} }}
            """)
            path_layout.addWidget(path_edit)
            
            browse_btn = QPushButton("📁")
            browse_btn.setFixedSize(36, 36)
            browse_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS["bg_overlay"]};
                    border: 1px solid {COLORS["border"]};
                    border-radius: {RADIUS["md"]};
                    font-size: 14px;
                }}
                QPushButton:hover {{
                    background-color: {COLORS["bg_muted"]};
                    border-color: {COLORS["primary"]};
                }}
            """)
            browse_btn.clicked.connect(
                lambda checked, e=path_edit: self._browse_file(e)
            )
            path_layout.addWidget(browse_btn)
            
            editor = path_container
            self._editors[key] = path_edit
        else:
            editor = QLineEdit(str(value))
            editor.textChanged.connect(
                lambda v, k=key: self._on_value_changed(k, v)
            )
            editor.setStyleSheet(f"""
                QLineEdit {{ {input_style} }}
                QLineEdit:focus {{ {input_focus} }}
            """)
        
        if editor and key not in self._editors:
            self._editors[key] = editor
        
        layout.addWidget(editor if editor else QLabel("不支持的类型"))
        
        return container
    
    def _format_key(self, key: str) -> str:
        return key.replace("_", " ").title()
    
    def _on_value_changed(self, key: str, value: Any):
        if self.current_module:
            self.current_module.set_parameter(key, value)
            self.property_changed.emit(self.current_module.id, key, value)
            logger.debug(f"参数变更: {key} = {value}")
    
    def _browse_file(self, line_edit: QLineEdit):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "", "所有文件 (*.*)"
        )
        if file_path:
            line_edit.setText(file_path)
