# ComputerAutomate - 可视化自动化编程工具

## 1. 系统架构

```mermaid
flowchart TD
    subgraph UI["用户界面层"]
        MW[主窗口 MainWindow]
        CV[画布 Canvas]
        TB[工具栏 Toolbar]
        MP[模块面板 ModulePanel]
        PP[属性面板 PropertyPanel]
    end
    
    subgraph Core["核心引擎层"]
        ME[模块引擎 ModuleEngine]
        CE[连接引擎 ConnectionEngine]
        EE[执行引擎 ExecutionEngine]
    end
    
    subgraph Modules["模块层"]
        MM[鼠标模块 MouseModule]
        KM[键盘模块 KeyboardModule]
        DM[延时模块 DelayModule]
        LM[循环模块 LoopModule]
        CM[条件模块 ConditionModule]
        SM[截图模块 ScreenshotModule]
        IM[图像识别模块 ImageModule]
        WM[窗口模块 WindowModule]
    end
    
    subgraph IO["文件IO层"]
        COA[.coa 文件处理]
        JSON[JSON 序列化]
    end
    
    MW --> CV
    MW --> TB
    MW --> MP
    MW --> PP
    
    CV --> ME
    CV --> CE
    
    ME --> Modules
    CE --> EE
    EE --> Modules
    
    COA --> JSON
```

## 2. 模块设计

```mermaid
erDiagram
    PROJECT ||--o{ MODULE : contains
    MODULE ||--o{ CONNECTION : has
    MODULE ||--o{ PARAMETER : has
    
    PROJECT {
        string name
        string version
        datetime created_at
        datetime updated_at
    }
    
    MODULE {
        string id
        string type
        float x
        float y
        string name
    }
    
    CONNECTION {
        string id
        string source_id
        string target_id
        string source_port
        string target_port
    }
    
    PARAMETER {
        string key
        string value
        string type
    }
```

## 3. 模块清单

| 模块类型 | 名称 | 功能描述 | 参数 |
|---------|------|---------|------|
| mouse_click | 鼠标点击 | 模拟鼠标点击 | x, y, button, clicks |
| mouse_move | 鼠标移动 | 移动鼠标到指定位置 | x, y, duration |
| mouse_drag | 鼠标拖拽 | 拖拽操作 | start_x, start_y, end_x, end_y |
| keyboard_type | 键盘输入 | 输入文本 | text, interval |
| keyboard_hotkey | 快捷键 | 按下组合键 | keys |
| keyboard_press | 按键 | 按下单个键 | key, presses |
| delay | 延时 | 等待指定时间 | seconds |
| loop_start | 循环开始 | 开始循环 | count |
| loop_end | 循环结束 | 结束循环 | - |
| condition | 条件判断 | 条件分支 | condition |
| screenshot | 截图 | 屏幕截图 | region, save_path |
| image_find | 图像查找 | 在屏幕上查找图像 | image_path, confidence |
| window_focus | 窗口聚焦 | 激活指定窗口 | window_title |
| window_resize | 窗口调整 | 调整窗口大小 | width, height |
| message_box | 消息框 | 显示消息 | title, message |
| variable_set | 设置变量 | 设置变量值 | name, value |
| variable_get | 获取变量 | 获取变量值 | name |

## 4. .coa 文件格式规范

```json
{
    "format": "COA",
    "version": "1.0.0",
    "metadata": {
        "name": "项目名称",
        "author": "作者",
        "created_at": "2026-01-26T00:00:00",
        "description": "项目描述"
    },
    "modules": [
        {
            "id": "uuid",
            "type": "module_type",
            "name": "显示名称",
            "position": {"x": 100, "y": 200},
            "parameters": {
                "key": "value"
            }
        }
    ],
    "connections": [
        {
            "id": "uuid",
            "source": {"module_id": "uuid", "port": "output"},
            "target": {"module_id": "uuid", "port": "input"}
        }
    ],
    "variables": {
        "var_name": "value"
    }
}
```

## 5. UI/UX 规范

### 色彩系统
- 主色调: `#2196F3` (蓝色)
- 次要色: `#4CAF50` (绿色)
- 警告色: `#FF9800` (橙色)
- 错误色: `#F44336` (红色)
- 背景色: `#1E1E1E` (深色主题)
- 面板背景: `#252526`
- 卡片背景: `#2D2D30`
- 文字主色: `#FFFFFF`
- 文字次色: `#CCCCCC`

### 字体
- 主字体: "Segoe UI", "Microsoft YaHei", sans-serif
- 代码字体: "Consolas", "Source Code Pro", monospace
- 标题字号: 16px
- 正文字号: 13px
- 小字号: 11px

### 间距
- 基础单位: 4px
- 小间距: 8px
- 中间距: 16px
- 大间距: 24px

### 圆角
- 小圆角: 4px
- 中圆角: 8px
- 大圆角: 12px

### 模块节点样式
- 宽度: 180px
- 高度: 自适应 (最小 60px)
- 圆角: 8px
- 阴影: 0 2px 8px rgba(0,0,0,0.3)
- 端口直径: 12px
