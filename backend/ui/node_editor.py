#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
节点编辑器 - 基于 qtpynodeeditor
"""

import os
# 设置 Qt API 为 PyQt6（必须在导入 qtpy 之前）
os.environ.setdefault('QT_API', 'pyqt6')

import logging
from typing import Dict, Any, Optional
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QGraphicsDropShadowEffect
from PyQt6.QtCore import pyqtSignal, Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QColor, QKeyEvent

import qtpynodeeditor as nodeeditor
from qtpynodeeditor import (
    NodeData, NodeDataModel, NodeDataType, 
    NodeValidationState, Port, PortType,
    FlowScene, FlowView, DataModelRegistry
)
from qtpynodeeditor.style import StyleCollection, NodeStyle, ConnectionStyle, FlowViewStyle

from modules.base_module import BaseModule
from core.module_engine import ModuleEngine
from .styles import COLORS

logger = logging.getLogger(__name__)


# 定义流程数据类型
class FlowData(NodeData):
    """流程数据 - 用于连接节点"""
    data_type = NodeDataType("flow", "Flow")
    
    def __init__(self):
        pass


def create_dark_style() -> StyleCollection:
    """创建深色主题样式"""
    
    # 节点样式
    node_style = NodeStyle()
    node_style.normal_boundary_color = QColor(COLORS["border"])
    node_style.selected_boundary_color = QColor(COLORS["primary"])
    node_style.shadow_color = QColor(0, 0, 0, 80)
    node_style.font_color = QColor(COLORS["text_primary"])
    node_style.font_color_faded = QColor(COLORS["text_muted"])
    node_style.connection_point_color = QColor(COLORS["primary"])
    node_style.filled_connection_point_color = QColor(COLORS["primary"])
    node_style.warning_color = QColor(COLORS["warning"])
    node_style.error_color = QColor(COLORS["error"])
    node_style.pen_width = 1.5
    node_style.hovered_pen_width = 2.0
    node_style.connection_point_diameter = 8.0
    node_style.opacity = 1.0
    
    # 连接线样式
    connection_style = ConnectionStyle()
    connection_style.construction_color = QColor(COLORS["text_muted"])
    connection_style.normal_color = QColor(COLORS["primary"])
    connection_style.selected_color = QColor(COLORS["primary_light"])
    connection_style.hovered_color = QColor(COLORS["primary_light"])
    connection_style.line_width = 2.5
    connection_style.construction_line_width = 2.0
    connection_style.point_diameter = 8.0
    connection_style.use_data_defined_colors = False
    
    # 视图样式
    flow_view_style = FlowViewStyle()
    flow_view_style.background_color = QColor(COLORS["bg_base"])
    flow_view_style.fine_grid_color = QColor("#1E1E28")
    flow_view_style.coarse_grid_color = QColor("#2A2A38")
    
    return StyleCollection(
        node=node_style,
        connection=connection_style,
        flow_view=flow_view_style,
    )


def create_module_node_model(module_class: type) -> type:
    """为模块创建节点数据模型类"""
    
    class ModuleNodeModel(NodeDataModel):
        name = module_class.MODULE_NAME
        caption = module_class.MODULE_NAME
        caption_visible = True
        
        num_ports = {
            PortType.input: 1,
            PortType.output: 1,
        }
        
        data_type = FlowData.data_type
        
        # 隐藏端口标签
        port_caption_visible = False
        port_caption = ""
        
        def __init__(self, style=None, parent=None):
            super().__init__(style=style, parent=parent)
            self.module_class = module_class
            self.module_instance: Optional[BaseModule] = None
            self._validation_state = NodeValidationState.valid
            self._validation_message = ''
            self._create_module()
        
        def _create_module(self):
            """创建模块实例"""
            self.module_instance = self.module_class()
        
        @property
        def module(self) -> Optional[BaseModule]:
            return self.module_instance
        
        def out_data(self, port: int) -> NodeData:
            return FlowData()
        
        def set_in_data(self, data: NodeData, port: Port):
            pass
        
        def validation_state(self) -> NodeValidationState:
            return self._validation_state
        
        def validation_message(self) -> str:
            return self._validation_message
        
        def save(self) -> dict:
            """保存节点状态"""
            doc = super().save()
            if self.module_instance:
                doc['module_data'] = self.module_instance.to_dict()
            return doc
        
        def restore(self, state: dict):
            """恢复节点状态"""
            super().restore(state)
            if 'module_data' in state and self.module_instance:
                module_data = state['module_data']
                self.module_instance.parameters = module_data.get('parameters', {})
                self.module_instance.name = module_data.get('name', self.module_instance.name)
    
    # 设置类名
    ModuleNodeModel.__name__ = f"{module_class.MODULE_TYPE}Model"
    ModuleNodeModel.__qualname__ = f"{module_class.MODULE_TYPE}Model"
    
    return ModuleNodeModel


class NodeEditorWidget(QWidget):
    """节点编辑器组件"""
    
    node_selected = pyqtSignal(object)  # 发送选中的模块
    node_deleted = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.module_engine = ModuleEngine()
        self._node_models: Dict[str, type] = {}
        self._style = create_dark_style()
        self._node_id_map: Dict[str, Any] = {}  # module_id -> node 映射
        self._execution_highlight_timer: Optional[QTimer] = None
        
        self._setup_registry()
        self._setup_ui()
        self._connect_signals()
        
        # 启用拖放
        self.setAcceptDrops(True)
    
    def _setup_registry(self):
        """设置节点注册表"""
        self.registry = DataModelRegistry()
        
        # 为每个模块类型创建节点模型
        categories = self.module_engine.get_modules_by_category()
        
        for category, modules in categories.items():
            for module_info in modules:
                module_type = module_info['type']
                module_class = self.module_engine.get_module_class(module_type)
                
                if module_class:
                    # 创建节点模型类
                    model_class = create_module_node_model(module_class)
                    self._node_models[module_type] = model_class
                    
                    # 注册到注册表
                    self.registry.register_model(
                        model_class, 
                        category=category,
                        style=self._style
                    )
    
    def _setup_ui(self):
        """设置UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # 创建场景和视图
        self.scene = FlowScene(registry=self.registry, style=self._style)
        self.view = FlowView(self.scene)
        
        # 启用视图的拖放
        self.view.setAcceptDrops(True)
        self.view.dragEnterEvent = self._view_drag_enter
        self.view.dragMoveEvent = self._view_drag_move
        self.view.dropEvent = self._view_drop
        
        # 添加键盘事件处理
        self.view.keyPressEvent = self._view_key_press
        
        # 设置视图样式
        self.view.setStyleSheet(f"""
            QGraphicsView {{
                background-color: {COLORS["bg_base"]};
                border: none;
            }}
        """)
        
        layout.addWidget(self.view)
    
    def _view_key_press(self, event: QKeyEvent):
        """视图键盘事件 - 处理删除"""
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self._delete_selected()
        else:
            # 调用原始的键盘处理
            FlowView.keyPressEvent(self.view, event)
    
    def _delete_selected(self):
        """删除选中的节点和连接"""
        # 获取选中的项
        selected_items = self.scene.selectedItems()
        
        # 收集要删除的节点和连接
        nodes_to_delete = []
        connections_to_delete = []
        
        for item in selected_items:
            # 检查是否是连接线
            for conn in list(self.scene.connections):
                if hasattr(conn, 'graphics_object') and conn.graphics_object == item:
                    if conn not in connections_to_delete:
                        connections_to_delete.append(conn)
                    break
            else:
                # 查找节点
                for node in self.scene.nodes.values():
                    if node.graphics_object == item or node.graphics_object.isAncestorOf(item):
                        if node not in nodes_to_delete:
                            nodes_to_delete.append(node)
                        break
        
        # 删除连接
        for conn in connections_to_delete:
            self.scene.delete_connection(conn)
            logger.info(f"删除连接")
        
        # 删除节点
        for node in nodes_to_delete:
            self.scene.remove_node(node)
            logger.info(f"删除节点: {node.model.name}")
    
    def _view_drag_enter(self, event):
        """视图拖拽进入"""
        if event.mimeData().hasText():
            event.acceptProposedAction()
    
    def _view_drag_move(self, event):
        """视图拖拽移动"""
        if event.mimeData().hasText():
            event.acceptProposedAction()
    
    def _view_drop(self, event):
        """视图拖拽放下"""
        module_type = event.mimeData().text()
        pos = event.position().toPoint()
        
        # 转换为场景坐标
        scene_pos = self.view.mapToScene(pos)
        
        node = self.add_module(module_type, scene_pos.x(), scene_pos.y())
        if node:
            logger.info(f"拖拽添加模块: {module_type} at ({scene_pos.x()}, {scene_pos.y()})")
            event.acceptProposedAction()
    
    def _connect_signals(self):
        """连接信号"""
        self.scene.node_created.connect(self._on_node_created)
        self.scene.node_deleted.connect(self._on_node_deleted)
        self.scene.connection_created.connect(self._on_connection_created)
        self.scene.connection_deleted.connect(self._on_connection_deleted)
        
        # 连接场景选择变化信号
        self.scene.selectionChanged.connect(self._on_selection_changed)
    
    def _on_selection_changed(self):
        """选择变化"""
        selected_items = self.scene.selectedItems()
        
        # 查找选中的节点
        for item in selected_items:
            for node in self.scene.nodes.values():
                if node.graphics_object == item or node.graphics_object.isAncestorOf(item):
                    if hasattr(node.model, 'module') and node.model.module:
                        logger.info(f"选中节点: {node.model.name}")
                        self.node_selected.emit(node.model.module)
                        return
        
        # 没有选中节点
        self.node_selected.emit(None)
    
    def _on_node_created(self, node):
        """节点创建"""
        logger.info(f"节点创建: {node.model.name}")
    
    def _on_node_deleted(self, node):
        """节点删除"""
        logger.info(f"节点删除: {node.model.name}")
        if hasattr(node.model, 'module') and node.model.module:
            self.node_deleted.emit(node.model.module.id)
    
    def _on_connection_created(self, connection):
        """连接创建"""
        logger.info(f"连接创建")
    
    def _on_connection_deleted(self, connection):
        """连接删除"""
        logger.info(f"连接删除")
    
    def add_module(self, module_type: str, x: float = 0, y: float = 0):
        """添加模块到画布"""
        if module_type not in self._node_models:
            logger.warning(f"未知模块类型: {module_type}")
            return None
        
        model_class = self._node_models[module_type]
        node = self.scene.create_node(model_class)
        
        if node:
            # 设置位置
            from PyQt6.QtCore import QPointF
            node.graphics_object.setPos(QPointF(x, y))
            logger.info(f"添加模块: {module_type} at ({x}, {y})")
            return node
        
        return None
    
    def get_all_modules(self) -> Dict[str, BaseModule]:
        """获取所有模块"""
        modules = {}
        for node in self.scene.nodes.values():
            if hasattr(node.model, 'module') and node.model.module:
                modules[node.model.module.id] = node.model.module
        return modules
    
    def get_execution_order(self) -> list:
        """获取执行顺序（拓扑排序）"""
        order = []
        visited = set()
        
        # 获取连接列表
        connections = list(self.scene.connections)
        
        # 如果没有连接，返回空（不执行孤立节点）
        if not connections:
            # 如果只有一个节点，执行它
            nodes = list(self.scene.nodes.values())
            if len(nodes) == 1:
                node = nodes[0]
                if hasattr(node.model, 'module') and node.model.module:
                    return [node.model.module]
            return []
        
        # 构建连接图
        has_output = set()  # 有输出连接的节点
        has_input = set()   # 有输入连接的节点
        
        for conn in connections:
            out_node = conn.get_node(PortType.output)
            in_node = conn.get_node(PortType.input)
            if out_node:
                has_output.add(out_node.id)
            if in_node:
                has_input.add(in_node.id)
        
        # 找到真正的起点：有输出但没有输入的节点（在连接图中）
        start_nodes = []
        for node in self.scene.nodes.values():
            if node.id in has_output and node.id not in has_input:
                start_nodes.append(node)
        
        # 如果没有明确起点，找第一个有输出的节点
        if not start_nodes:
            for node in self.scene.nodes.values():
                if node.id in has_output:
                    start_nodes.append(node)
                    break
        
        # 从起点开始遍历
        for node in start_nodes:
            self._traverse_node(node, visited, order, connections)
        
        return order
    
    def _traverse_node(self, node, visited, order, connections):
        """遍历节点"""
        if node.id in visited:
            return
        
        visited.add(node.id)
        
        if hasattr(node.model, 'module') and node.model.module:
            order.append(node.model.module)
        
        # 找到输出连接的节点
        for conn in connections:
            if conn.get_node(PortType.output) == node:
                next_node = conn.get_node(PortType.input)
                if next_node:
                    self._traverse_node(next_node, visited, order, connections)
    
    def clear(self):
        """清空画布"""
        self.scene.clear_scene()
    
    def save_to_dict(self) -> dict:
        """保存场景到字典"""
        modules = []
        connections = []
        
        # 保存模块
        for node in self.scene.nodes.values():
            if hasattr(node.model, 'module') and node.model.module:
                module = node.model.module
                pos = node.graphics_object.pos()
                modules.append({
                    "id": module.id,
                    "type": module.module_type,
                    "name": module.name,
                    "position": {"x": pos.x(), "y": pos.y()},
                    "parameters": module.parameters.copy()
                })
        
        # 保存连接
        for conn in self.scene.connections:
            source_node = conn.get_node(PortType.output)
            target_node = conn.get_node(PortType.input)
            if source_node and target_node:
                source_module = getattr(source_node.model, 'module', None)
                target_module = getattr(target_node.model, 'module', None)
                if source_module and target_module:
                    connections.append({
                        "source": {"module_id": source_module.id, "port": "output"},
                        "target": {"module_id": target_module.id, "port": "input"}
                    })
        
        return {"modules": modules, "connections": connections}
    
    def load_from_dict(self, data: dict):
        """从字典加载场景"""
        if not data:
            return
        modules = data.get('modules', [])
        connections = data.get('connections', [])
        self.load_modules_and_connections(modules, connections)
    
    def load_modules_and_connections(self, modules: list, connections: list):
        """
        从自定义格式加载模块和连接
        
        Args:
            modules: 模块列表 [{"id", "type", "name", "position", "parameters"}, ...]
            connections: 连接列表 [{"source": {"module_id", "port"}, "target": {"module_id", "port"}}, ...]
        """
        node_map = {}  # module_id -> node
        
        # 创建模块节点
        for mod_data in modules:
            module_type = mod_data.get('type')
            pos = mod_data.get('position', {'x': 0, 'y': 0})
            
            node = self.add_module(module_type, pos.get('x', 0), pos.get('y', 0))
            if node and hasattr(node.model, 'module') and node.model.module:
                # 设置模块参数
                module = node.model.module
                module.name = mod_data.get('name', module.name)
                if 'parameters' in mod_data:
                    for key, value in mod_data['parameters'].items():
                        module.set_parameter(key, value)
                
                # 保存映射
                node_map[mod_data.get('id')] = node
                logger.info(f"加载模块: {module_type} - {module.name}")
        
        # 创建连接
        for conn_data in connections:
            source_id = conn_data.get('source', {}).get('module_id')
            target_id = conn_data.get('target', {}).get('module_id')
            
            source_node = node_map.get(source_id)
            target_node = node_map.get(target_id)
            
            if source_node and target_node:
                try:
                    # 获取端口
                    source_port = source_node[PortType.output][0]
                    target_port = target_node[PortType.input][0]
                    # 创建连接
                    self.scene.create_connection(source_port, target_port)
                    logger.info(f"加载连接: {source_id} -> {target_id}")
                except Exception as e:
                    logger.warning(f"创建连接失败: {e}")
    
    def dragEnterEvent(self, event):
        """拖拽进入"""
        if event.mimeData().hasText():
            event.acceptProposedAction()
    
    def dragMoveEvent(self, event):
        """拖拽移动"""
        if event.mimeData().hasText():
            event.acceptProposedAction()
    
    def dropEvent(self, event):
        """拖拽放下"""
        module_type = event.mimeData().text()
        pos = event.position().toPoint()
        
        # 转换为场景坐标
        view_pos = self.view.mapFromParent(pos)
        scene_pos = self.view.mapToScene(view_pos)
        
        node = self.add_module(module_type, scene_pos.x(), scene_pos.y())
        if node:
            logger.info(f"拖拽添加模块: {module_type} at ({scene_pos.x()}, {scene_pos.y()})")
            event.acceptProposedAction()
    
    def highlight_executing_node(self, module_id: str):
        """高亮正在执行的节点"""
        # 查找对应的节点
        for node in self.scene.nodes.values():
            if hasattr(node.model, 'module') and node.model.module:
                if node.model.module.id == module_id:
                    # 添加发光效果
                    glow = QGraphicsDropShadowEffect()
                    glow.setBlurRadius(20)
                    glow.setColor(QColor(COLORS["primary"]))
                    glow.setOffset(0, 0)
                    node.graphics_object.setGraphicsEffect(glow)
                    
                    # 保存当前高亮节点
                    self._current_highlight_node = node
                    return
    
    def clear_node_highlight(self, module_id: str = None):
        """清除节点高亮"""
        if module_id:
            # 清除指定节点的高亮
            for node in self.scene.nodes.values():
                if hasattr(node.model, 'module') and node.model.module:
                    if node.model.module.id == module_id:
                        node.graphics_object.setGraphicsEffect(None)
                        return
        else:
            # 清除所有高亮
            for node in self.scene.nodes.values():
                node.graphics_object.setGraphicsEffect(None)
    
    def set_node_status(self, module_id: str, status: str):
        """
        设置节点执行状态
        
        Args:
            module_id: 模块 ID
            status: 状态 ('running', 'success', 'error', 'idle')
        """
        for node in self.scene.nodes.values():
            if hasattr(node.model, 'module') and node.model.module:
                if node.model.module.id == module_id:
                    glow = QGraphicsDropShadowEffect()
                    glow.setBlurRadius(25)
                    glow.setOffset(0, 0)
                    
                    if status == 'running':
                        glow.setColor(QColor(COLORS["primary"]))
                    elif status == 'success':
                        glow.setColor(QColor(COLORS["success"]))
                    elif status == 'error':
                        glow.setColor(QColor(COLORS["error"]))
                    else:
                        node.graphics_object.setGraphicsEffect(None)
                        return
                    
                    node.graphics_object.setGraphicsEffect(glow)
                    return
    
    def set_branch_status(self, parallel_id: str, branch_id: str, status: str):
        """
        设置并行分支的执行状态
        
        Args:
            parallel_id: 并行模块 ID
            branch_id: 分支 ID
            status: 状态 ('waiting', 'running', 'success', 'error', 'idle')
        """
        from modules.flow_modules import ParallelModule
        
        # 查找并行模块
        parallel_module = None
        parallel_node = None
        
        for node in self.scene.nodes.values():
            if hasattr(node.model, 'module') and node.model.module:
                module = node.model.module
                if module.id == parallel_id and isinstance(module, ParallelModule):
                    parallel_module = module
                    parallel_node = node
                    break
        
        if not parallel_module:
            return
        
        # 获取分支中的模块
        branch_module_ids = parallel_module.get_branch_modules(branch_id)
        
        # 更新分支中所有模块的状态
        for module_id in branch_module_ids:
            self.set_node_status(module_id, status)
        
        # 记录分支状态（用于可视化）
        if not hasattr(self, '_branch_status_map'):
            self._branch_status_map = {}
        
        if parallel_id not in self._branch_status_map:
            self._branch_status_map[parallel_id] = {}
        
        self._branch_status_map[parallel_id][branch_id] = status
        
        # 更新并行节点的整体状态
        self._update_parallel_node_status(parallel_id, parallel_node)
    
    def _update_parallel_node_status(self, parallel_id: str, parallel_node):
        """
        更新并行节点的整体状态显示
        
        Args:
            parallel_id: 并行模块 ID
            parallel_node: 并行节点对象
        """
        if not hasattr(self, '_branch_status_map'):
            return
        
        branch_statuses = self._branch_status_map.get(parallel_id, {})
        if not branch_statuses:
            return
        
        # 计算整体状态
        all_success = True
        any_running = False
        any_error = False
        
        for branch_id, status in branch_statuses.items():
            if status == 'running':
                any_running = True
            elif status == 'error':
                any_error = True
                all_success = False
            elif status != 'success' and status != 'idle' and status != 'waiting':
                all_success = False
        
        # 设置并行节点的状态
        if parallel_node:
            glow = QGraphicsDropShadowEffect()
            glow.setBlurRadius(30)
            glow.setOffset(0, 0)
            
            if any_running:
                glow.setColor(QColor(COLORS["primary"]))
            elif any_error:
                glow.setColor(QColor(COLORS["error"]))
            elif all_success and branch_statuses:
                glow.setColor(QColor(COLORS["success"]))
            else:
                parallel_node.graphics_object.setGraphicsEffect(None)
                return
            
            parallel_node.graphics_object.setGraphicsEffect(glow)
