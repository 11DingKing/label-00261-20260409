#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
现代化样式定义
灵感来源: Figma, Linear, Notion, VS Code
"""

# ============================================================================
# 颜色系统 - 现代深色主题
# ============================================================================

COLORS = {
    # 主色调 - 渐变蓝紫色系
    "primary": "#6366F1",           # Indigo
    "primary_hover": "#4F46E5",
    "primary_light": "#818CF8",
    "primary_dark": "#4338CA",
    
    # 强调色
    "accent": "#8B5CF6",            # Violet
    "accent_hover": "#7C3AED",
    
    # 语义色
    "success": "#10B981",           # Emerald
    "success_hover": "#059669",
    "warning": "#F59E0B",           # Amber
    "warning_hover": "#D97706",
    "error": "#EF4444",             # Red
    "error_hover": "#DC2626",
    "info": "#3B82F6",              # Blue
    
    # 背景层级 - 更深邃的层次感
    "bg_base": "#0F0F12",           # 最深背景
    "bg_elevated": "#16161A",       # 提升层
    "bg_surface": "#1C1C21",        # 表面层
    "bg_overlay": "#232329",        # 覆盖层
    "bg_muted": "#2A2A32",          # 静音层
    
    # 边框
    "border": "#2E2E38",
    "border_hover": "#3D3D4A",
    "border_focus": "#6366F1",
    
    # 文字
    "text_primary": "#FAFAFA",
    "text_secondary": "#A1A1AA",
    "text_muted": "#71717A",
    "text_disabled": "#52525B",
    
    # 特殊效果
    "glow": "rgba(99, 102, 241, 0.4)",
    "shadow": "rgba(0, 0, 0, 0.5)",
    
    # 节点颜色
    "node_mouse": "#F472B6",        # Pink
    "node_keyboard": "#34D399",     # Emerald
    "node_flow": "#60A5FA",         # Blue
    "node_screen": "#FBBF24",       # Amber
    "node_window": "#A78BFA",       # Violet
    "node_misc": "#9CA3AF",         # Gray
}

# ============================================================================
# 字体系统
# ============================================================================

FONTS = {
    "family": '"Inter", "SF Pro Display", "Segoe UI", "Microsoft YaHei", system-ui, sans-serif',
    "mono": '"JetBrains Mono", "Fira Code", "Consolas", "Source Code Pro", monospace',
    "size_xs": "10px",
    "size_sm": "11px",
    "size_base": "12px",
    "size_md": "13px",
    "size_lg": "14px",
    "size_xl": "16px",
    "size_2xl": "18px",
    "weight_normal": "400",
    "weight_medium": "500",
    "weight_semibold": "600",
    "weight_bold": "700",
}

# ============================================================================
# 间距系统
# ============================================================================

SPACING = {
    "xs": "4px",
    "sm": "8px",
    "md": "12px",
    "lg": "16px",
    "xl": "20px",
    "2xl": "24px",
    "3xl": "32px",
}

# ============================================================================
# 圆角系统
# ============================================================================

RADIUS = {
    "sm": "4px",
    "md": "6px",
    "lg": "8px",
    "xl": "12px",
    "2xl": "16px",
    "full": "9999px",
}

# ============================================================================
# 全局样式表
# ============================================================================

GLOBAL_STYLESHEET = f"""
/* ========== 基础重置 ========== */
QMainWindow {{
    background-color: {COLORS["bg_base"]};
}}

QWidget {{
    color: {COLORS["text_primary"]};
    font-family: {FONTS["family"]};
    font-size: {FONTS["size_base"]};
}}

/* ========== 菜单栏 ========== */
QMenuBar {{
    background-color: {COLORS["bg_elevated"]};
    border-bottom: 1px solid {COLORS["border"]};
    padding: 2px 8px;
    spacing: 2px;
}}

QMenuBar::item {{
    padding: 8px 12px;
    border-radius: {RADIUS["md"]};
    color: {COLORS["text_secondary"]};
}}

QMenuBar::item:selected {{
    background-color: {COLORS["bg_overlay"]};
    color: {COLORS["text_primary"]};
}}

QMenuBar::item:pressed {{
    background-color: {COLORS["bg_muted"]};
}}

/* ========== 下拉菜单 ========== */
QMenu {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: {RADIUS["lg"]};
    padding: 6px;
}}

QMenu::item {{
    padding: 10px 16px 10px 12px;
    border-radius: {RADIUS["md"]};
    color: {COLORS["text_secondary"]};
}}

QMenu::item:selected {{
    background-color: {COLORS["primary"]};
    color: {COLORS["text_primary"]};
}}

QMenu::separator {{
    height: 1px;
    background-color: {COLORS["border"]};
    margin: 6px 8px;
}}

/* ========== 工具栏 ========== */
QToolBar {{
    background-color: {COLORS["bg_elevated"]};
    border: none;
    border-bottom: 1px solid {COLORS["border"]};
    padding: 8px 12px;
    spacing: 8px;
}}

QToolBar::separator {{
    width: 1px;
    background-color: {COLORS["border"]};
    margin: 4px 8px;
}}

/* ========== 按钮 ========== */
QPushButton {{
    background-color: {COLORS["primary"]};
    border: none;
    border-radius: {RADIUS["md"]};
    padding: 10px 18px;
    color: {COLORS["text_primary"]};
    font-weight: {FONTS["weight_medium"]};
    font-size: {FONTS["size_base"]};
}}

QPushButton:hover {{
    background-color: {COLORS["primary_hover"]};
}}

QPushButton:pressed {{
    background-color: {COLORS["primary_dark"]};
}}

QPushButton:disabled {{
    background-color: {COLORS["bg_muted"]};
    color: {COLORS["text_disabled"]};
}}

/* ========== 输入框 ========== */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background-color: {COLORS["bg_overlay"]};
    border: 1px solid {COLORS["border"]};
    border-radius: {RADIUS["md"]};
    padding: 10px 12px;
    color: {COLORS["text_primary"]};
    selection-background-color: {COLORS["primary"]};
}}

QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover, QComboBox:hover {{
    border-color: {COLORS["border_hover"]};
}}

QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border-color: {COLORS["primary"]};
    background-color: {COLORS["bg_muted"]};
}}

QComboBox::drop-down {{
    border: none;
    width: 28px;
    padding-right: 8px;
}}

QComboBox::down-arrow {{
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 6px solid {COLORS["text_muted"]};
}}

QComboBox QAbstractItemView {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: {RADIUS["md"]};
    padding: 4px;
    selection-background-color: {COLORS["primary"]};
}}

/* ========== 滚动条 ========== */
QScrollBar:vertical {{
    background-color: transparent;
    width: 10px;
    margin: 4px 2px;
}}

QScrollBar::handle:vertical {{
    background-color: {COLORS["bg_muted"]};
    border-radius: 4px;
    min-height: 40px;
}}

QScrollBar::handle:vertical:hover {{
    background-color: {COLORS["border_hover"]};
}}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent;
}}

QScrollBar:horizontal {{
    background-color: transparent;
    height: 10px;
    margin: 2px 4px;
}}

QScrollBar::handle:horizontal {{
    background-color: {COLORS["bg_muted"]};
    border-radius: 4px;
    min-width: 40px;
}}

QScrollBar::handle:horizontal:hover {{
    background-color: {COLORS["border_hover"]};
}}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: transparent;
}}

/* ========== 分割器 ========== */
QSplitter::handle {{
    background-color: {COLORS["border"]};
}}

QSplitter::handle:horizontal {{
    width: 1px;
}}

QSplitter::handle:vertical {{
    height: 1px;
}}

QSplitter::handle:hover {{
    background-color: {COLORS["primary"]};
}}

/* ========== 标签 ========== */
QLabel {{
    color: {COLORS["text_secondary"]};
}}

/* ========== 分组框 ========== */
QGroupBox {{
    border: 1px solid {COLORS["border"]};
    border-radius: {RADIUS["lg"]};
    margin-top: 16px;
    padding-top: 12px;
    font-weight: {FONTS["weight_medium"]};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 12px;
    color: {COLORS["text_secondary"]};
}}

/* ========== 文本编辑器 ========== */
QTextEdit {{
    background-color: {COLORS["bg_base"]};
    border: 1px solid {COLORS["border"]};
    border-radius: {RADIUS["md"]};
    color: {COLORS["text_secondary"]};
    font-family: {FONTS["mono"]};
    selection-background-color: {COLORS["primary"]};
}}

/* ========== 状态栏 ========== */
QStatusBar {{
    background-color: {COLORS["primary"]};
    color: {COLORS["text_primary"]};
    font-size: {FONTS["size_sm"]};
    padding: 4px 12px;
}}

QStatusBar::item {{
    border: none;
}}

/* ========== 树形视图 ========== */
QTreeWidget {{
    background-color: {COLORS["bg_elevated"]};
    border: none;
    outline: none;
}}

QTreeWidget::item {{
    padding: 8px;
    border-radius: {RADIUS["md"]};
}}

QTreeWidget::item:hover {{
    background-color: {COLORS["bg_overlay"]};
}}

QTreeWidget::item:selected {{
    background-color: {COLORS["primary"]};
}}

/* ========== 表头 ========== */
QHeaderView::section {{
    background-color: {COLORS["bg_surface"]};
    border: none;
    padding: 10px;
    color: {COLORS["text_secondary"]};
    font-weight: {FONTS["weight_medium"]};
}}

/* ========== 工具提示 ========== */
QToolTip {{
    background-color: {COLORS["bg_surface"]};
    border: 1px solid {COLORS["border"]};
    border-radius: {RADIUS["md"]};
    padding: 8px 12px;
    color: {COLORS["text_primary"]};
    font-size: {FONTS["size_sm"]};
}}

/* ========== 消息框 ========== */
QMessageBox {{
    background-color: {COLORS["bg_surface"]};
}}

QMessageBox QLabel {{
    color: {COLORS["text_primary"]};
}}
"""

# ============================================================================
# 模块面板样式
# ============================================================================

MODULE_PANEL_STYLE = f"""
QWidget#modulePanel {{
    background-color: {COLORS["bg_elevated"]};
    border-right: 1px solid {COLORS["border"]};
}}
"""

# ============================================================================
# 属性面板样式
# ============================================================================

PROPERTY_PANEL_STYLE = f"""
QWidget#propertyPanel {{
    background-color: {COLORS["bg_elevated"]};
    border-left: 1px solid {COLORS["border"]};
}}
"""

# ============================================================================
# 画布样式
# ============================================================================

CANVAS_STYLE = f"""
QWidget#canvas {{
    background-color: {COLORS["bg_base"]};
}}
"""

# ============================================================================
# 节点样式
# ============================================================================

NODE_STYLE = f"""
QFrame#nodeFrame {{
    background-color: {COLORS["bg_surface"]};
    border: 2px solid {COLORS["border"]};
    border-radius: {RADIUS["xl"]};
}}

QFrame#nodeFrame:hover {{
    border-color: {COLORS["border_hover"]};
}}
"""
