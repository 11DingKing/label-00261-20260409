# ComputerAutomate

可视化自动化编程工具 - 通过拖拽模块、连接节点的方式快速构建自动化脚本。

## 特性

- 🎨 现代化深色主题 UI（灵感来自 Figma、Linear）
- 🔗 基于 qtpynodeeditor 的专业节点编辑器
- 📦 丰富的自动化模块（鼠标、键盘、屏幕、窗口、流程控制）
- 💾 .coa 文件格式（支持 v1 JSON 和 v2 二进制压缩格式）
- 🔒 参数校验与屏幕边界检查
- 📝 完善的日志系统

## 系统要求

| 平台 | 最低版本 | 架构 |
|------|----------|------|
| macOS | 10.14 (Mojave) | Intel / Apple Silicon (M1/M2/M3) |
| Windows | 10 | 64 位 |
| Linux | Ubuntu 20.04+ | 64 位 |

- Python 3.9 或更高版本

> **注意**: 这是一个桌面 GUI 应用，需要在有图形界面的环境中运行。

### 系统级依赖

#### macOS
```bash
# PyAutoGUI 需要辅助功能权限
# 请在 系统偏好设置 > 安全性与隐私 > 隐私 > 辅助功能 中添加终端应用
```

#### Linux (Ubuntu/Debian)
```bash
# PyAutoGUI 依赖
sudo apt-get install python3-tk python3-dev scrot

# PyQt6 依赖
sudo apt-get install libxcb-xinerama0 libxcb-cursor0
```

#### Windows

如果安装遇到问题，请运行专用安装脚本：
```cmd
cd backend
setup_windows.bat
```

常见问题：
- 确保 Python 版本 >= 3.9
- 安装时勾选 "Add Python to PATH"
- 如果 pip 安装失败，尝试删除 `venv` 文件夹后重新运行

## 快速开始

### 方式一：一键安装启动（推荐）

**macOS / Linux:**
```bash
cd backend
./setup.sh   # 安装依赖
./run.sh     # 启动应用
```

**Windows:**
```cmd
双击 start.bat
```

如果 Windows 安装失败，运行：
```cmd
cd backend
setup_windows.bat
```

### 方式二：手动安装

```bash
cd backend

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 启动应用
python main.py
```

## 使用方法

### 基本操作

1. **添加模块**: 从左侧模块面板拖拽模块到画布
2. **连接模块**: 从输出端口拖拽到输入端口创建连接
3. **编辑属性**: 点击模块，在右侧属性面板修改参数
4. **删除模块**: 选中模块后按 Delete 或 Backspace 键
5. **运行流程**: 点击工具栏的运行按钮执行自动化流程

### 快速测试

项目包含一个 MVP 测试文件 `test_mvp.coa`：

```bash
# 在应用中打开 test_mvp.coa 文件并运行
# 流程: 延时1秒 → 显示系统通知
```

### 保存/加载项目

- **保存**: Ctrl+S 或点击保存按钮
- **打开**: Ctrl+O 或点击打开按钮
- 文件格式: `.coa` (Computer Operation Automation)

## 运行测试

```bash
# 使用脚本
./run_tests.sh

# 或手动运行
source venv/bin/activate
python tests/run_tests.py
```

测试覆盖：
- 日志系统测试
- 模块功能测试
- 执行引擎测试（包括循环逻辑）
- COA 文件格式测试

## 项目结构

```
backend/
├── main.py              # 程序入口
├── requirements.txt     # Python 依赖
├── test_mvp.coa        # MVP 测试流程文件
├── setup.sh            # 安装脚本
├── run.sh              # 启动脚本
├── run_tests.sh        # 测试脚本
├── core/               # 核心引擎
│   ├── coa_handler.py       # .coa 文件处理
│   ├── module_engine.py     # 模块管理
│   ├── connection_engine.py # 连接管理
│   └── execution_engine.py  # 执行引擎
├── modules/            # 功能模块
│   ├── base_module.py       # 基础模块类
│   ├── mouse_modules.py     # 鼠标操作（含坐标校验）
│   ├── keyboard_modules.py  # 键盘操作
│   ├── flow_modules.py      # 流程控制
│   ├── screen_modules.py    # 屏幕操作
│   ├── window_modules.py    # 窗口操作
│   └── misc_modules.py      # 其他模块
├── ui/                 # 用户界面
│   ├── main_window.py       # 主窗口
│   ├── node_editor.py       # 节点编辑器
│   ├── module_panel.py      # 模块面板
│   ├── property_panel.py    # 属性面板
│   └── styles.py            # 样式定义
├── utils/              # 工具模块
│   └── logger.py            # 日志系统
└── tests/              # 测试用例
    ├── run_tests.py         # 测试运行器
    ├── test_logger.py       # 日志测试
    ├── test_modules.py      # 模块测试
    └── test_execution_engine.py  # 引擎测试
```

## 功能模块

| 分类 | 模块 | 说明 |
|------|------|------|
| 🖱️ 鼠标操作 | 鼠标点击 | 在指定位置点击（支持左/右/中键） |
| | 鼠标移动 | 移动到指定位置 |
| | 鼠标拖拽 | 从起点拖拽到终点 |
| ⌨️ 键盘操作 | 键盘输入 | 输入文本内容 |
| | 快捷键 | 执行组合键 |
| | 按键 | 按下单个键 |
| 🔄 流程控制 | 延时 | 等待指定秒数 |
| | 循环开始/结束 | 重复执行指定次数 |
| | 条件判断 | 条件分支 |
| 🖥️ 屏幕操作 | 截图 | 保存屏幕截图 |
| | 图像查找 | 在屏幕上查找图像 |
| 🪟 窗口操作 | 窗口聚焦 | 激活指定窗口 |
| | 窗口调整 | 调整窗口大小 |
| 📢 其他 | 通知 | 显示系统通知 |

## .coa 文件格式

支持两种格式：

- **v1.x (JSON)**: 纯文本，便于调试和手动编辑
- **v2.x (二进制)**: gzip 压缩 + SHA-256 校验，更安全高效

文件自动检测格式，向后兼容。

## 命令行参数

```bash
python main.py [选项]

选项:
  --debug           启用调试模式
  --log-level       日志级别 (DEBUG/INFO/WARNING/ERROR)
  --no-console-log  禁用控制台日志
  --project FILE    启动时打开项目文件
```

## 许可证

MIT License
