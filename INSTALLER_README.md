# 📦 制作安装包指南

本指南说明如何使用 **Inno Setup** 将 HWID 重置工具打包为专业的 `.exe` 安装向导。

## 🎯 效果预览

制作完成后，用户将看到：

1. **安装向导界面** - 现代化的安装步骤
2. **许可协议** - 必须同意的 MIT 许可证 + 风险提示
3. **安装前警告** - 详细的使用要求和风险说明
4. **自定义安装路径** - 用户可选择安装位置
5. **快捷方式** - 开始菜单 + 桌面（可选）
6. **管理员权限提示** - 自动请求 UAC 提升
7. **安装完成提示** - 使用指南和故障排除

## 📋 前置要求

### 1. 安装 Inno Setup

**下载地址：** https://jrsoftware.org/isdl.php

**安装步骤：**
1. 下载 `innosetup-x.x.x.exe`（选择最新稳定版）
2. 双击安装，按提示完成
3. 记住安装路径（默认：`C:\Program Files (x86)\Inno Setup 6`）

### 2. 准备程序文件

**第一步：使用 PyInstaller 打包主程序**

```bash
# 确保在项目目录
cd h:\CodeHome_2\analyze-and-remove-watermarks\jiqima

# 安装依赖（如果还没安装）
pip install pyinstaller

# 打包为单文件 EXE
pyinstaller --name="Valorant-HWID-重置工具" --windowed --onefile --noconfirm --clean --add-data "hwid_reset.py;." --hidden-import "PyQt6.sip" hwid_main.py
```

打包完成后，`dist` 目录下会生成：`Valorant-HWID-重置工具.exe`

### 3. 检查文件结构

确保以下文件都在 `jiqima` 目录中：

```
jiqima/
├── setup.iss              ← Inno Setup 脚本
├── dist/
│   └── Valorant-HWID-重置工具.exe  ← 主程序
├── LICENSE.txt            ← 许可协议
├── README_BEFORE.txt      ← 安装前必读
├── README_AFTER.txt       ← 安装完成提示
└── README.md              ← 使用说明
```

## 🔨 编译安装包

### 方法 1: 使用 Inno Setup 编译器（推荐）

1. **打开 Inno Setup 编译器**
   - 开始菜单 → Inno Setup 6 → Inno Setup Compiler

2. **打开脚本文件**
   - File → Open → 选择 `setup.iss`
   - 或直接双击 `setup.iss` 文件

3. **编译**
   - Build → Compile （或按 `F9`）
   - 或点击工具栏上的绿色编译按钮

4. **等待完成**
   - 编译过程约需 30-60 秒
   - 完成后会显示 "Compile successful"

5. **找到输出文件**
   - 输出位置：`jiqima\installer\Valorant-HWID-Reset-Setup.exe`

### 方法 2: 使用命令行（高级）

```bash
# 确保 Inno Setup 在环境变量中，或使用完整路径
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" setup.iss

# 或使用相对路径
ISCC setup.iss
```

## 🎨 自定义安装包（可选）

### 添加程序图标

1. 准备 `.ico` 图标文件（推荐 256x256）
2. 重命名为 `icon.ico` 放入项目目录
3. 修改 `setup.iss`：

```pascal
[Setup]
SetupIconFile=icon.ico
```

### 修改版本号

编辑 `setup.iss` 顶部：

```pascal
#define MyAppVersion "1.1.0"
```

### 添加数字签名（企业级）

需要代码签名证书，修改 `setup.iss`：

```pascal
[Setup]
SignTool=MySignTool
SignToolRetryCount=3
```

## 📁 输出文件说明

编译完成后，`installer` 目录包含：

```
installer/
└── Valorant-HWID-Reset-Setup.exe    ← 最终安装包（约 30-40 MB）
```

**安装包特性：**
- ✅ 单文件分发
- ✅ 自动请求管理员权限
- ✅ 现代化的安装界面
- ✅ 包含许可协议和风险提示
- ✅ 创建开始菜单和桌面快捷方式
- ✅ 支持卸载程序

## 🚀 分发安装包

### 给用户的使用说明

1. **下载** `Valorant-HWID-Reset-Setup.exe`
2. **双击运行**（会自动请求管理员权限）
3. **阅读警告**（安装前会显示详细风险提示）
4. **选择安装路径**（默认：`C:\Program Files\Valorant HWID 重置工具`）
5. **完成安装**
6. **启动程序**（从开始菜单或桌面快捷方式）

### 安全提示

由于是系统级工具，Windows 可能会显示：
- **Windows 已保护你的电脑**（SmartScreen）
  - 点击"更多信息" → "仍要运行"
  
- **用户账户控制**（UAC）
  - 点击"是"允许程序运行

**解决方案：**
- 建议购买代码签名证书进行数字签名
- 或在 GitHub Release 中提供校验和（SHA256）供用户验证

## 🆘 故障排除

### 编译失败

**错误："Source file dist\Valorant-HWID-重置工具.exe does not exist"**

→ 先用 PyInstaller 打包主程序，确保 `dist` 目录存在

**错误："ChineseSimplified.isl not found"**

→ 安装 Inno Setup 时选择安装语言包，或从官网下载中文语言文件放入 `Languages` 目录

**错误："Unknown identifier 'PrivilegesRequired'"**

→ Inno Setup 版本太旧，请升级到 6.0 或更高版本

### 安装包无法运行

**现象：双击无反应**

→ 检查杀毒软件是否拦截，添加信任

**现象：提示缺少 DLL**

→ PyInstaller 打包时添加 `--hidden-import` 参数，确保所有依赖都被包含

## 📝 更新日志

### v1.0.0 (2024)
- ✨ 初始版本
- 🔴 高风险警告系统
- 📦 完整安装向导
- 📝 详细使用说明

## 📄 开源协议

MIT License - 可自由使用和分发

**⚠️ 免责声明：** 本工具涉及系统级修改，使用风险极高。作者不对任何损失负责。

---

**制作完成后的文件结构：**

```
jiqima/
├── hwid_main.py              # 主程序源码
├── hwid_reset.py             # HWID 重置核心逻辑
├── setup.iss                 # Inno Setup 脚本
├── dist/
│   └── Valorant-HWID-重置工具.exe  # PyInstaller 打包的程序
├── installer/
│   └── Valorant-HWID-Reset-Setup.exe  # ← 最终安装包（发给用户）
├── LICENSE.txt               # 许可协议
├── README_BEFORE.txt         # 安装前警告
├── README_AFTER.txt          # 安装完成提示
├── README.md                 # 使用说明
├── INSTALLER_README.md       # 本文件
├── build.py                  # PyInstaller 打包脚本
└── requirements.txt          # Python 依赖
```

**用户最终看到的安装流程：**

1. 双击 `Valorant-HWID-Reset-Setup.exe`
2. 显示重要警告对话框
3. 显示许可协议（必须同意）
4. 显示安装前必读
5. 选择安装路径
6. 选择快捷方式选项
7. 安装进度
8. 安装完成 + 使用提示
9. 可选：立即运行程序

祝使用愉快！⚔️
