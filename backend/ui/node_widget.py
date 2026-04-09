#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
节点组件 - 现代化设计
可视化模块节点
"""

import logging
from PyQt6.QtWidgets import (
    QFrame, QVBoxLayout, QHBoxLayout, QLabel, QWidget,
    QGraphicsDropShadowEffect
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush

from modules.base_module import BaseModule
from .styles import COLORS, FONTS, RADIUS

logger = logging.getLogger(__name__)


class PortWidget(QWidget):
    """端口组件 - 现代化设计"""
    
    PORT_SIZE = 12
    
    clicked = pyqtSignal(str, str)
    
    def __init__(self, port_type: str, module_id: str, color: str, parent=None):
        super().__init__(parent)
        self.port_type = port_type
        self.module_id = module_id
        self.color = color
        self.is_connected = False
        self.hover = False
        
        self.setFixedSize(self.PORT_SIZE, self.PORT_SIZE)
        self.setCursor(Qt.CursorShape.CrossCursor)
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 端口颜色
        if self.hover:
            color = QColor(COLORS["primary"])
            bg_color = QColor(COLORS["primary"])
        elif self.is_connected:
            color = QColor(self.color)
            bg_color = QColor(self.color)
        else:
            color = QColor(COLORS["text_muted"])
            bg_color = QColor(COLORS["bg_overlay"])
        
        # 绘制端口圆形
        painter.setPen(QPen(color, 2))
        painter.setBrush(QBrush(bg_color if self.is_connected or self.hover else QColor(COLORS["bg_surface"])))
        painter.drawEllipse(1, 1, self.PORT_SIZE - 2, self.PORT_SIZE - 2)
    
    def enterEvent(self, event):
        self.hover = True
        self.update()
    
    def leaveEvent(self, event):
        self.hover = False
        self.update()
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.module_id, self.port_type)
    
    def get_center_pos(self) -> QPoint:
        return self.mapToGlobal(QPoint(self.PORT_SIZE // 2, self.PORT_SIZE // 2))


class NodeWidget(QFrame):
    """节点组件 - 现代化设计"""
    
    MIN_WIDTH = 180
    MIN_HEIGHT = 72
    
    selected_signal = pyqtSignal(str)
    moved_signal = pyqtSignal(str, float, float)
    port_clicked = pyqtSignal(str, str)
    delete_requested = pyqtSignal(str)
    
    def __init__(self, module: BaseModule, parent=None):
        super().__init__(parent)
        self.module = module
        self._selected = False
        self._dragging = False
        self._drag_start = QPoint()
        self._executing = False
        
        self.setObjectName("nodeFrame")
        self.setMinimumSize(self.MIN_WIDTH, self.MIN_HEIGHT)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.SizeAllCursor)
        
        self._setup_ui()
        self._apply_style()
        self._setup_shadow()
    
    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        self.input_port = PortWidget("input", self.module.id, self.module.COLOR, self)
        self.input_port.clicked.connect(self._on_port_clicked)
        
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(14, 12, 14, 12)
        content_layout.setSpacing(6)
        
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        
        icon_container = QFrame()
        icon_container.setFixedSize(28, 28)
        icon_container.setStyleSheet(f"""
            QFrame {{
                background-color: {self.module.COLOR}20;
                border-radius: 6px;
            }}
        """)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        
        icon_label = QLabel(self.module.ICON)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("font-size: 14px;")
        icon_layout.addWidget(icon_label)
        
        title_row.addWidget(icon_container)
        
        text_container = QWidget()
        text_layout = QVBoxLayout(text_container)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)
        
        name_label = QLabel(self.module.name)
        name_label.setStyleSheet(f"""
            color: {COLORS["text_primary"]};
            font-size: {FONTS["size_md"]};
            font-weight: {FONTS["weight_semibold"]};
        """)
        text_layout.addWidget(name_label)
        
        type_label = QLabel(self.module.MODULE_NAME)
        type_label.setStyleSheet(f"""
            color: {COLORS["text_muted"]};
            font-size: {FONTS["size_xs"]};
        """)
        text_layout.addWidget(type_label)
        
        title_row.addWidget(text_container, 1)
        content_layout.addLayout(title_row)
        
        self.output_port = PortWidget("output", self.module.id, self.module.COLOR, self)
        self.output_port.clicked.connect(self._on_port_clicked)
        
        layout.addWidget(self.input_port, 0, Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(content, 1)
        layout.addWidget(self.output_port, 0, Qt.AlignmentFlag.AlignVCenter)
    
    def _setup_shadow(self):
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setXOffset(0)
        shadow.setYOffset(4)
        shadow.setColor(QColor(0, 0, 0, 80))
        self.setGraphicsEffect(shadow)
    
    def _apply_style(self):
        color = self.module.COLOR
        self.setStyleSheet(f"""
            QFrame#nodeFrame {{
                background-color: {COLORS["bg_surface"]};
                border: 1px solid {COLORS["border"]};
                border-left: 3px solid {color};
                border-radius: {RADIUS["lg"]};
            }}
            QFrame#nodeFrame:hover {{
                border-color: {COLORS["border_hover"]};
                background-color: {COLORS["bg_overlay"]};
            }}
        """)
    
    def _on_port_clicked(self, module_id: str, port_type: str):
        self.port_clicked.emit(module_id, port_type)
    
    @property
    def selected(self) -> bool:
        return self._selected
    
    @selected.setter
    def selected(self, value: bool):
        self._selected = value
        color = self.module.COLOR
        if value:
            self.setStyleSheet(f"""
                QFrame#nodeFrame {{
                    background-color: {COLORS["bg_overlay"]};
                    border: 1px solid {COLORS["primary"]};
                    border-left: 3px solid {color};
                    border-radius: {RADIUS["lg"]};
                }}
            """)
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(30)
            shadow.setXOffset(0)
            shadow.setYOffset(6)
            shadow.setColor(QColor(COLORS["primary"]))
            self.setGraphicsEffect(shadow)
        else:
            self._apply_style()
            self._setup_shadow()
    
    def set_executing(self, executing: bool):
        self._executing = executing
        if executing:
            self.setStyleSheet(f"""
                QFrame#nodeFrame {{
                    background-color: {COLORS["bg_overlay"]};
                    border: 1px solid {COLORS["success"]};
                    border-left: 3px solid {COLORS["success"]};
                    border-radius: {RADIUS["lg"]};
                }}
            """)
            shadow = QGraphicsDropShadowEffect()
            shadow.setBlurRadius(35)
            shadow.setXOffset(0)
            shadow.setYOffset(4)
            shadow.setColor(QColor(COLORS["success"]))
            self.setGraphicsEffect(shadow)
        else:
            if self._selected:
                self.selected = True
            else:
                self._apply_style()
                self._setup_shadow()
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_start = event.pos()
            self.selected_signal.emit(self.module.id)
            self.raise_()
    
    def mouseMoveEvent(self, event):
        if self._dragging:
            delta = event.pos() - self._drag_start
            new_pos = self.pos() + delta
            self.move(new_pos)
            self.module.x = new_pos.x()
            self.module.y = new_pos.y()
            self.moved_signal.emit(self.module.id, new_pos.x(), new_pos.y())
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Delete:
            self.delete_requested.emit(self.module.id)
    
    def get_input_port_pos(self) -> QPoint:
        return self.mapToParent(self.input_port.pos() + QPoint(6, 6))
    
    def get_output_port_pos(self) -> QPoint:
        return self.mapToParent(self.output_port.pos() + QPoint(6, 6))
