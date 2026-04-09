#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主窗口 - 现代化设计
"""

import logging
from typing import Optional
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QMenuBar, QMenu, QToolBar, QStatusBar, QFileDialog, QMessageBox,
    QTextEdit, QLabel, QPushButton, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QAction, QKeySequence

from core.module_engine import ModuleEngine
from core.connection_engine import ConnectionEngine
from core.execution_engine import ExecutionEngine, ExecutionState
from core.coa_handler import COAHandler
from .node_editor import NodeEditorWidget
from .module_panel import ModulePanel
from .property_panel import PropertyPanel
from .styles import GLOBAL_STYLESHEET, COLORS, FONTS, RADIUS

logger = logging.getLogger(__name__)


class ExecutionThread(QThread):
    """执行线程"""
    
    finished_signal = pyqtSignal(bool)
    module_start = pyqtSignal(str)
    module_complete = pyqtSignal(str, bool)
    log_signal = pyqtSignal(str)
    branch_start = pyqtSignal(str, str)
    branch_complete = pyqtSignal(str, str, bool)
    branch_status = pyqtSignal(str, str, str)
    
    def __init__(self, engine: ExecutionEngine):
        super().__init__()
        self.engine = engine
    
    def run(self):
        self.engine.set_callbacks(
            on_module_start=lambda mid: self.module_start.emit(mid),
            on_module_complete=lambda mid, s: self.module_complete.emit(mid, s),
            on_log=lambda msg: self.log_signal.emit(msg),
            on_branch_start=lambda pid, bid: self.branch_start.emit(pid, bid),
            on_branch_complete=lambda pid, bid, s: self.branch_complete.emit(pid, bid, s),
            on_branch_status=lambda pid, bid, st: self.branch_status.emit(pid, bid, st)
        )
        result = self.engine.run()
        self.finished_signal.emit(result)


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        
        # 初始化引擎
        self.module_engine = ModuleEngine()
        self.connection_engine = ConnectionEngine()
        self.execution_engine = ExecutionEngine(self.connection_engine)
        
        # 当前项目
        self.current_file: Optional[str] = None
        self.project_data = COAHandler.create_empty_project()
        self._modified = False  # 修改状态标记
        
        # 执行线程
        self.exec_thread: Optional[ExecutionThread] = None
        
        self._setup_ui()
        self._setup_menu()
        self._setup_toolbar()
        self._setup_statusbar()
        self._connect_signals()
        self._apply_style()
        
        self.setWindowTitle("ComputerAutomate")
        self.resize(1500, 950)
    
    def _setup_ui(self):
        """设置UI"""
        central = QWidget()
        self.setCentralWidget(central)
        
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # 左侧模块面板
        self.module_panel = ModulePanel()
        
        # 中间区域
        middle = QWidget()
        middle_layout = QVBoxLayout(middle)
        middle_layout.setContentsMargins(0, 0, 0, 0)
        middle_layout.setSpacing(0)
        
        # 节点编辑器
        self.node_editor = NodeEditorWidget()
        
        # 日志面板
        self.log_panel = QFrame()
        self.log_panel.setFixedHeight(180)
        self.log_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS["bg_elevated"]};
                border-top: 1px solid {COLORS["border"]};
            }}
        """)
        log_layout = QVBoxLayout(self.log_panel)
        log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.setSpacing(0)
        
        # 日志头部
        log_header = QFrame()
        log_header.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS["bg_surface"]};
                border-bottom: 1px solid {COLORS["border"]};
            }}
        """)
        log_header_layout = QHBoxLayout(log_header)
        log_header_layout.setContentsMargins(16, 10, 16, 10)
        
        log_title = QLabel("📋 执行日志")
        log_title.setStyleSheet(f"""
            QLabel {{
                color: {COLORS["text_primary"]};
                font-size: {FONTS["size_md"]};
                font-weight: {FONTS["weight_semibold"]};
            }}
        """)
        log_header_layout.addWidget(log_title)
        log_header_layout.addStretch()
        
        clear_log_btn = QPushButton("清除")
        clear_log_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                border: 1px solid {COLORS["border"]};
                border-radius: {RADIUS["sm"]};
                padding: 4px 12px;
                color: {COLORS["text_muted"]};
                font-size: {FONTS["size_sm"]};
            }}
            QPushButton:hover {{
                background-color: {COLORS["bg_overlay"]};
                color: {COLORS["text_secondary"]};
            }}
        """)
        clear_log_btn.clicked.connect(lambda: self.log_text.clear())
        log_header_layout.addWidget(clear_log_btn)
        
        log_layout.addWidget(log_header)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLORS["bg_elevated"]};
                color: {COLORS["text_secondary"]};
                border: none;
                font-family: {FONTS["mono"]};
                font-size: {FONTS["size_sm"]};
                padding: 12px 16px;
            }}
        """)
        log_layout.addWidget(self.log_text)
        
        middle_layout.addWidget(self.node_editor, 1)
        middle_layout.addWidget(self.log_panel)
        
        # 右侧属性面板
        self.property_panel = PropertyPanel()
        
        # 分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.module_panel)
        splitter.addWidget(middle)
        splitter.addWidget(self.property_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        
        layout.addWidget(splitter)
    
    def _setup_menu(self):
        """设置菜单"""
        menubar = self.menuBar()
        
        # 文件菜单
        file_menu = menubar.addMenu("文件(&F)")
        
        new_action = QAction("新建(&N)", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self._new_project)
        file_menu.addAction(new_action)
        
        open_action = QAction("打开(&O)...", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_project)
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        save_action = QAction("保存(&S)", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self._save_project)
        file_menu.addAction(save_action)
        
        save_as_action = QAction("另存为(&A)...", self)
        save_as_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        save_as_action.triggered.connect(self._save_project_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("退出(&X)", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # 编辑菜单
        edit_menu = menubar.addMenu("编辑(&E)")
        
        clear_action = QAction("清空画布(&C)", self)
        clear_action.triggered.connect(self._clear_canvas)
        edit_menu.addAction(clear_action)
        
        # 运行菜单
        run_menu = menubar.addMenu("运行(&R)")
        
        self.run_action = QAction("▶ 运行(&R)", self)
        self.run_action.setShortcut(QKeySequence("F5"))
        self.run_action.triggered.connect(self._run)
        run_menu.addAction(self.run_action)
        
        self.stop_action = QAction("⏹ 停止(&S)", self)
        self.stop_action.setShortcut(QKeySequence("Shift+F5"))
        self.stop_action.triggered.connect(self._stop)
        self.stop_action.setEnabled(False)
        run_menu.addAction(self.stop_action)
        
        # 帮助菜单
        help_menu = menubar.addMenu("帮助(&H)")
        
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)
    
    def _setup_toolbar(self):
        """设置工具栏"""
        toolbar = QToolBar()
        toolbar.setMovable(False)
        toolbar.setStyleSheet(f"""
            QToolBar {{
                background-color: {COLORS["bg_elevated"]};
                border-bottom: 1px solid {COLORS["border"]};
                padding: 8px 16px;
                spacing: 8px;
            }}
            QToolBar::separator {{
                width: 1px;
                background-color: {COLORS["border"]};
                margin: 8px 12px;
            }}
        """)
        self.addToolBar(toolbar)
        
        toolbar_btn_style = f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: {RADIUS["md"]};
                padding: 10px 16px;
                color: {COLORS["text_secondary"]};
                font-size: {FONTS["size_base"]};
                font-weight: {FONTS["weight_medium"]};
            }}
            QPushButton:hover {{
                background-color: {COLORS["bg_overlay"]};
                color: {COLORS["text_primary"]};
            }}
            QPushButton:pressed {{
                background-color: {COLORS["bg_muted"]};
            }}
        """
        
        new_btn = QPushButton("📄 新建")
        new_btn.clicked.connect(self._new_project)
        new_btn.setStyleSheet(toolbar_btn_style)
        toolbar.addWidget(new_btn)
        
        open_btn = QPushButton("📂 打开")
        open_btn.clicked.connect(self._open_project)
        open_btn.setStyleSheet(toolbar_btn_style)
        toolbar.addWidget(open_btn)
        
        save_btn = QPushButton("💾 保存")
        save_btn.clicked.connect(self._save_project)
        save_btn.setStyleSheet(toolbar_btn_style)
        toolbar.addWidget(save_btn)
        
        toolbar.addSeparator()
        
        self.run_btn = QPushButton("▶  运行")
        self.run_btn.clicked.connect(self._run)
        self.run_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS["success"]};
                border: none;
                border-radius: {RADIUS["md"]};
                padding: 10px 20px;
                color: {COLORS["text_primary"]};
                font-weight: {FONTS["weight_semibold"]};
                font-size: {FONTS["size_base"]};
            }}
            QPushButton:hover {{
                background-color: {COLORS["success_hover"]};
            }}
            QPushButton:disabled {{
                background-color: {COLORS["bg_muted"]};
                color: {COLORS["text_disabled"]};
            }}
        """)
        toolbar.addWidget(self.run_btn)
        
        self.stop_btn = QPushButton("⏹  停止")
        self.stop_btn.clicked.connect(self._stop)
        self.stop_btn.setEnabled(False)
        self.stop_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS["error"]};
                border: none;
                border-radius: {RADIUS["md"]};
                padding: 10px 20px;
                color: {COLORS["text_primary"]};
                font-weight: {FONTS["weight_semibold"]};
                font-size: {FONTS["size_base"]};
            }}
            QPushButton:hover {{
                background-color: {COLORS["error_hover"]};
            }}
            QPushButton:disabled {{
                background-color: {COLORS["bg_muted"]};
                color: {COLORS["text_disabled"]};
            }}
        """)
        toolbar.addWidget(self.stop_btn)
    
    def _setup_statusbar(self):
        """设置状态栏"""
        self.statusbar = QStatusBar()
        self.statusbar.setStyleSheet(f"""
            QStatusBar {{
                background-color: {COLORS["primary"]};
                color: {COLORS["text_primary"]};
                font-size: {FONTS["size_sm"]};
                padding: 2px 16px;
                font-weight: {FONTS["weight_medium"]};
            }}
        """)
        self.setStatusBar(self.statusbar)
        self.statusbar.showMessage("✨ 就绪")
    
    def _connect_signals(self):
        """连接信号"""
        # 节点编辑器信号
        self.node_editor.node_selected.connect(self._on_module_selected)
        self.node_editor.node_deleted.connect(self._on_module_deleted)
        self.node_editor.scene.node_created.connect(self._on_scene_modified)
        self.node_editor.scene.node_deleted.connect(self._on_scene_modified)
        self.node_editor.scene.connection_created.connect(self._on_scene_modified)
        self.node_editor.scene.connection_deleted.connect(self._on_scene_modified)
        
        # 属性面板信号
        self.property_panel.property_changed.connect(self._on_property_changed)
    
    def _apply_style(self):
        """应用全局样式"""
        self.setStyleSheet(GLOBAL_STYLESHEET)
    
    def _on_scene_modified(self, *args):
        """场景被修改"""
        self._modified = True
        self._update_title()
    
    def _update_title(self):
        """更新窗口标题"""
        name = self.project_data['metadata']['name']
        if self.current_file:
            title = f"ComputerAutomate - {name}"
        else:
            title = "ComputerAutomate - 未命名项目"
        if self._modified:
            title += " *"
        self.setWindowTitle(title)
    
    def _on_module_selected(self, module):
        """模块选中"""
        self.property_panel.set_module(module)
    
    def _on_module_deleted(self, module_id: str):
        """模块删除"""
        self.property_panel.set_module(None)
        self.statusbar.showMessage("🗑️ 已删除模块")
    
    def _on_property_changed(self, module_id: str, key: str, value):
        """属性变更"""
        self._modified = True
        self._update_title()
        logger.debug(f"属性变更: {module_id}.{key} = {value}")
    
    def _clear_canvas(self):
        """清空画布"""
        modules = self.node_editor.get_all_modules()
        if modules:
            reply = QMessageBox.question(
                self, "确认", "确定要清空画布吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.node_editor.clear()
                self.property_panel.set_module(None)
                self.statusbar.showMessage("🧹 画布已清空")
    
    def _new_project(self):
        """新建项目"""
        if self._modified:
            reply = QMessageBox.question(
                self, "确认", "当前项目未保存，是否继续？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        
        self.node_editor.clear()
        self.property_panel.set_module(None)
        self.current_file = None
        self.project_data = COAHandler.create_empty_project()
        self._modified = False
        self._update_title()
        self.statusbar.showMessage("📄 已创建新项目")
    
    def _open_project(self):
        """打开项目"""
        if self._modified:
            reply = QMessageBox.question(
                self, "确认", "当前项目未保存，是否继续？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开项目", "", "COA 文件 (*.coa);;所有文件 (*.*)"
        )
        if not file_path:
            return
        
        data = COAHandler.load(file_path)
        if not data:
            QMessageBox.critical(self, "错误", "无法打开文件")
            return
        
        self.node_editor.clear()
        
        # 加载场景数据 - 支持两种格式
        scene_data = data.get('scene')
        if scene_data:
            self.node_editor.load_from_dict(scene_data)
        elif 'modules' in data:
            self.node_editor.load_modules_and_connections(
                data.get('modules', []),
                data.get('connections', [])
            )
        
        self.current_file = file_path
        self.project_data = data
        self._modified = False
        self._update_title()
        self.statusbar.showMessage(f"📂 已打开: {file_path}")
    
    def _save_project(self):
        """保存项目"""
        if not self.current_file:
            self._save_project_as()
            return
        self._do_save(self.current_file)
    
    def _save_project_as(self):
        """另存为"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存项目", "", "COA 文件 (*.coa)"
        )
        if not file_path:
            return
        self._do_save(file_path)
    
    def _do_save(self, file_path: str):
        """执行保存"""
        self.project_data["scene"] = self.node_editor.save_to_dict()
        
        if COAHandler.save(file_path, self.project_data):
            self.current_file = file_path
            self._modified = False
            self._update_title()
            self.statusbar.showMessage(f"💾 已保存: {file_path}")
        else:
            QMessageBox.critical(self, "错误", "保存失败")
    
    def _run(self):
        """运行"""
        modules = self.node_editor.get_all_modules()
        if not modules:
            QMessageBox.warning(self, "提示", "画布上没有模块")
            return
        
        self.log_text.clear()
        self._log("🚀 开始执行...")
        
        # 获取执行顺序
        execution_order = self.node_editor.get_execution_order()
        
        # 设置模块到执行引擎
        modules_dict = {m.id: m for m in execution_order}
        self.execution_engine.set_modules(modules_dict)
        
        # 创建执行线程
        self.exec_thread = ExecutionThread(self.execution_engine)
        self.exec_thread.finished_signal.connect(self._on_execution_finished)
        self.exec_thread.module_start.connect(self._on_module_start)
        self.exec_thread.module_complete.connect(self._on_module_complete)
        self.exec_thread.log_signal.connect(self._log)
        self.exec_thread.branch_start.connect(self._on_branch_start)
        self.exec_thread.branch_complete.connect(self._on_branch_complete)
        self.exec_thread.branch_status.connect(self._on_branch_status)
        
        self.run_btn.setEnabled(False)
        self.run_action.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.stop_action.setEnabled(True)
        self.statusbar.showMessage("⏳ 正在执行...")
        
        self.exec_thread.start()
    
    def _on_branch_start(self, parallel_id: str, branch_id: str):
        """分支开始执行"""
        self._log(f"⚡ 分支开始: {branch_id[:8]}")
        # 更新节点编辑器中的分支状态
        self.node_editor.set_branch_status(parallel_id, branch_id, 'running')
    
    def _on_branch_complete(self, parallel_id: str, branch_id: str, success: bool):
        """分支执行完成"""
        status = 'success' if success else 'error'
        self._log(f"{'✅' if success else '❌'} 分支完成: {branch_id[:8]} - {'成功' if success else '失败'}")
        self.node_editor.set_branch_status(parallel_id, branch_id, status)
    
    def _on_branch_status(self, parallel_id: str, branch_id: str, status: str):
        """分支状态更新"""
        status_texts = {
            'waiting': '等待中',
            'running': '执行中',
            'success': '成功',
            'error': '失败'
        }
        self._log(f"📊 分支状态: {branch_id[:8]} - {status_texts.get(status, status)}")
        self.node_editor.set_branch_status(parallel_id, branch_id, status)
    
    def _stop(self):
        """停止"""
        if self.execution_engine:
            self.execution_engine.stop()
            self._log("⏸️ 正在停止...")
    
    def _on_execution_finished(self, success: bool):
        """执行完成"""
        self.run_btn.setEnabled(True)
        self.run_action.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.stop_action.setEnabled(False)
        
        if success:
            self._log("✅ 执行完成")
            self.statusbar.showMessage("✅ 执行完成")
        else:
            state = self.execution_engine.state
            if state == ExecutionState.STOPPED:
                self._log("⏹️ 执行已停止")
                self.statusbar.showMessage("⏹️ 执行已停止")
            else:
                self._log("❌ 执行失败")
                self.statusbar.showMessage("❌ 执行失败")
    
    def _on_module_start(self, module_id: str):
        """模块开始执行"""
        # 高亮正在执行的节点
        self.node_editor.set_node_status(module_id, 'running')
    
    def _on_module_complete(self, module_id: str, success: bool):
        """模块执行完成"""
        # 更新节点状态
        status = 'success' if success else 'error'
        self.node_editor.set_node_status(module_id, status)
        
        # 延迟清除高亮
        QTimer.singleShot(500, lambda: self.node_editor.set_node_status(module_id, 'idle'))
    
    def _log(self, message: str):
        """添加日志"""
        self.log_text.append(message)
    
    def _show_about(self):
        """显示关于"""
        QMessageBox.about(
            self,
            "关于 ComputerAutomate",
            f"""
            <div style="text-align: center;">
                <h2 style="color: {COLORS["primary"]}; margin-bottom: 8px;">ComputerAutomate</h2>
                <p style="color: {COLORS["text_muted"]}; font-size: 12px;">版本 1.0.0</p>
                <hr style="border: none; border-top: 1px solid {COLORS["border"]}; margin: 16px 0;">
                <p style="color: {COLORS["text_secondary"]};">可视化自动化编程工具</p>
                <p style="color: {COLORS["text_muted"]}; font-size: 11px; margin-top: 12px;">
                    通过拖拽模块、连接节点的方式<br>快速构建自动化脚本
                </p>
                <hr style="border: none; border-top: 1px solid {COLORS["border"]}; margin: 16px 0;">
                <p style="color: {COLORS["text_muted"]}; font-size: 10px;">
                    Python + PyQt6 + qtpynodeeditor
                </p>
            </div>
            """
        )
