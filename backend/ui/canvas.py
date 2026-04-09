#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
画布组件 - 现代化设计
用于放置和连接模块节点
"""

import logging
from typing import Dict, Optional
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QPointF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QPainterPath, QLinearGradient,
    QRadialGradient, QBrush
)

from modules.base_module import BaseModule
from core.connection_engine import ConnectionEngine
from .node_widget import NodeWidget
from .styles import COLORS

logger = logging.getLogger(__name__)


class Canvas(QWidget):
    """画布组件"""
    
    GRID_SIZE = 24
    GRID_SIZE_LARGE = 120
    
    module_selected = pyqtSignal(str)
    module_moved = pyqtSignal(str, float, float)
    connection_created = pyqtSignal(str, str)
    module_deleted = pyqtSignal(str)
    
    def __init__(self, connection_engine: ConnectionEngine, parent=None):
        super().__init__(parent)
        self.connection_engine = connection_engine
        self.nodes: Dict[str, NodeWidget] = {}
        self.modules: Dict[str, BaseModule] = {}
        
        # 连线状态
        self._connecting = False
        self._connect_start_id: Optional[str] = None
        self._connect_start_type: Optional[str] = None
        self._connect_end_pos: Optional[QPoint] = None
        
        # 选中状态
        self._selected_id: Optional[str] = None
        
        self.setObjectName("canvas")
        self.setMinimumSize(800, 600)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        
        self._apply_style()
    
    def _apply_style(self):
        """应用样式"""
        self.setStyleSheet(f"""
            QWidget#canvas {{
                background-color: {COLORS["bg_base"]};
            }}
        """)
    
    def add_module(self, module: BaseModule, x: float = None, y: float = None):
        """添加模块到画布"""
        if module.id in self.nodes:
            logger.warning(f"模块已存在: {module.id}")
            return
        
        if x is not None:
            module.x = x
        if y is not None:
            module.y = y
        
        node = NodeWidget(module, self)
        node.move(int(module.x), int(module.y))
        node.show()
        
        node.selected_signal.connect(self._on_node_selected)
        node.moved_signal.connect(self._on_node_moved)
        node.port_clicked.connect(self._on_port_clicked)
        node.delete_requested.connect(self._on_delete_requested)
        
        self.nodes[module.id] = node
        self.modules[module.id] = module
        
        logger.info(f"添加模块: {module.name} at ({module.x}, {module.y})")
    
    def remove_module(self, module_id: str):
        """移除模块"""
        if module_id not in self.nodes:
            return
        
        self.connection_engine.remove_module_connections(module_id)
        
        node = self.nodes.pop(module_id)
        node.deleteLater()
        
        self.modules.pop(module_id, None)
        
        if self._selected_id == module_id:
            self._selected_id = None
        
        self.update()
        logger.info(f"移除模块: {module_id}")
    
    def clear(self):
        """清空画布"""
        for node in list(self.nodes.values()):
            node.deleteLater()
        self.nodes.clear()
        self.modules.clear()
        self.connection_engine.clear()
        self._selected_id = None
        self.update()
        logger.info("画布已清空")
    
    def get_selected_module(self) -> Optional[BaseModule]:
        """获取选中的模块"""
        if self._selected_id and self._selected_id in self.modules:
            return self.modules[self._selected_id]
        return None
    
    def _on_node_selected(self, module_id: str):
        """节点选中"""
        if self._selected_id and self._selected_id in self.nodes:
            self.nodes[self._selected_id].selected = False
        
        self._selected_id = module_id
        if module_id in self.nodes:
            self.nodes[module_id].selected = True
        
        self.module_selected.emit(module_id)
    
    def _on_node_moved(self, module_id: str, x: float, y: float):
        """节点移动"""
        self.module_moved.emit(module_id, x, y)
        self.update()
    
    def _on_port_clicked(self, module_id: str, port_type: str):
        """端口点击 - 智能连接"""
        logger.debug(f"端口点击: {module_id}:{port_type}, 当前连接状态: {self._connecting}")
        
        if not self._connecting:
            # 开始连线
            self._connecting = True
            self._connect_start_id = module_id
            self._connect_start_type = port_type
            logger.debug(f"开始连线: {module_id}:{port_type}")
        else:
            # 尝试完成连线
            if module_id == self._connect_start_id:
                # 点击同一个节点，取消连线
                logger.debug("点击同一节点，取消连线")
                self._reset_connecting()
                return
            
            # 确定源和目标
            source_id = None
            target_id = None
            
            if self._connect_start_type == "output" and port_type == "input":
                # 从输出到输入
                source_id = self._connect_start_id
                target_id = module_id
            elif self._connect_start_type == "input" and port_type == "output":
                # 从输入到输出（反向）
                source_id = module_id
                target_id = self._connect_start_id
            elif self._connect_start_type == "output" and port_type == "output":
                # 两个都是输出，尝试智能连接：用第二个的输入
                source_id = self._connect_start_id
                target_id = module_id
                logger.debug("智能连接：output -> output，使用目标的input")
            elif self._connect_start_type == "input" and port_type == "input":
                # 两个都是输入，尝试智能连接：用第一个的输出
                source_id = module_id
                target_id = self._connect_start_id
                logger.debug("智能连接：input -> input，使用源的output")
            
            if source_id and target_id:
                conn = self.connection_engine.add_connection(source_id, target_id)
                if conn:
                    self.connection_created.emit(source_id, target_id)
                    if source_id in self.nodes:
                        self.nodes[source_id].output_port.is_connected = True
                        self.nodes[source_id].output_port.update()
                    if target_id in self.nodes:
                        self.nodes[target_id].input_port.is_connected = True
                        self.nodes[target_id].input_port.update()
                    logger.info(f"创建连接: {source_id} -> {target_id}")
            
            self._reset_connecting()
            self.update()
    
    def _on_delete_requested(self, module_id: str):
        """删除请求"""
        self.module_deleted.emit(module_id)
    
    def _reset_connecting(self):
        """重置连线状态"""
        self._connecting = False
        self._connect_start_id = None
        self._connect_start_type = None
        self._connect_end_pos = None
        self.update()
    
    def mouseMoveEvent(self, event):
        """鼠标移动"""
        if self._connecting:
            self._connect_end_pos = event.pos()
            self.update()
    
    def mousePressEvent(self, event):
        """鼠标按下"""
        if event.button() == Qt.MouseButton.RightButton:
            if self._connecting:
                self._reset_connecting()
        elif event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.pos())
            if child is None:
                if self._selected_id and self._selected_id in self.nodes:
                    self.nodes[self._selected_id].selected = False
                self._selected_id = None
                self.module_selected.emit("")
    
    def keyPressEvent(self, event):
        """键盘按下"""
        if event.key() == Qt.Key.Key_Delete:
            if self._selected_id:
                self.module_deleted.emit(self._selected_id)
        elif event.key() == Qt.Key.Key_Escape:
            if self._connecting:
                self._reset_connecting()
    
    def paintEvent(self, event):
        """绘制"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 绘制背景渐变
        self._draw_background(painter)
        
        # 绘制网格
        self._draw_grid(painter)
        
        # 绘制连接线
        self._draw_connections(painter)
        
        # 绘制正在创建的连线
        if self._connecting and self._connect_end_pos:
            self._draw_temp_connection(painter)
    
    def _draw_background(self, painter: QPainter):
        """绘制背景"""
        # 创建微妙的径向渐变背景
        gradient = QRadialGradient(
            self.width() / 2, self.height() / 2,
            max(self.width(), self.height()) * 0.8
        )
        gradient.setColorAt(0, QColor("#12121A"))
        gradient.setColorAt(1, QColor(COLORS["bg_base"]))
        painter.fillRect(self.rect(), gradient)
    
    def _draw_grid(self, painter: QPainter):
        """绘制网格 - 现代点阵风格"""
        # 小网格点
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor("#1E1E28")))
        
        x = 0
        while x < self.width():
            y = 0
            while y < self.height():
                painter.drawEllipse(QPointF(x, y), 1, 1)
                y += self.GRID_SIZE
            x += self.GRID_SIZE
        
        # 大网格点 - 更明显
        painter.setBrush(QBrush(QColor("#2A2A38")))
        x = 0
        while x < self.width():
            y = 0
            while y < self.height():
                painter.drawEllipse(QPointF(x, y), 1.5, 1.5)
                y += self.GRID_SIZE_LARGE
            x += self.GRID_SIZE_LARGE
    
    def _draw_connections(self, painter: QPainter):
        """绘制所有连接"""
        for conn in self.connection_engine.get_connections():
            source_node = self.nodes.get(conn.source_id)
            target_node = self.nodes.get(conn.target_id)
            
            if source_node and target_node:
                start = source_node.get_output_port_pos()
                end = target_node.get_input_port_pos()
                
                # 获取源节点的颜色
                source_module = self.modules.get(conn.source_id)
                if source_module:
                    color = QColor(source_module.COLOR)
                else:
                    color = QColor(COLORS["primary"])
                
                self._draw_bezier_line(painter, start, end, color, is_temp=False)
    
    def _draw_temp_connection(self, painter: QPainter):
        """绘制临时连线"""
        if not self._connect_start_id or not self._connect_end_pos:
            return
        
        node = self.nodes.get(self._connect_start_id)
        if not node:
            return
        
        if self._connect_start_type == "output":
            start = node.get_output_port_pos()
        else:
            start = node.get_input_port_pos()
        
        end = self._connect_end_pos
        self._draw_bezier_line(painter, start, end, QColor(COLORS["text_muted"]), is_temp=True)
    
    def _draw_bezier_line(self, painter: QPainter, start: QPoint, end: QPoint, 
                          color: QColor, is_temp: bool = False):
        """绘制贝塞尔曲线"""
        
        # 计算控制点
        dx = abs(end.x() - start.x())
        dy = abs(end.y() - start.y())
        ctrl_offset = max(60, min(dx * 0.4, 150))
        
        path = QPainterPath()
        path.moveTo(QPointF(start))
        path.cubicTo(
            QPointF(start.x() + ctrl_offset, start.y()),
            QPointF(end.x() - ctrl_offset, end.y()),
            QPointF(end)
        )
        
        if is_temp:
            # 临时连线：虚线样式
            pen = QPen(color, 2)
            pen.setStyle(Qt.PenStyle.DashLine)
            pen.setDashPattern([6, 4])
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawPath(path)
        else:
            # 正式连线：实线 + 轻微发光
            # 发光层
            glow_color = QColor(color)
            glow_color.setAlpha(40)
            glow_pen = QPen(glow_color, 8)
            glow_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(glow_pen)
            painter.drawPath(path)
            
            # 主线条
            pen = QPen(color, 2.5)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            painter.drawPath(path)
    
    def set_module_executing(self, module_id: str, executing: bool):
        """设置模块执行状态"""
        if module_id in self.nodes:
            self.nodes[module_id].set_executing(executing)
    
    def update_port_states(self):
        """更新所有端口状态"""
        for node in self.nodes.values():
            node.input_port.is_connected = False
            node.output_port.is_connected = False
        
        for conn in self.connection_engine.get_connections():
            if conn.source_id in self.nodes:
                self.nodes[conn.source_id].output_port.is_connected = True
            if conn.target_id in self.nodes:
                self.nodes[conn.target_id].input_port.is_connected = True
        
        for node in self.nodes.values():
            node.input_port.update()
            node.output_port.update()
