#!/usr/bin/env python3
"""
Valorant HWID (硬件标识) 重置工具 - 打包脚本
使用 PyInstaller 打包为独立的 EXE 文件
⚠️ 警告：此工具涉及系统级修改，请谨慎使用
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def clean_build_dirs():
    """清理构建目录"""
    dirs_to_remove = ['build', 'dist', '__pycache__', '*.spec']
    for pattern in dirs_to_remove:
        if '*' in pattern:
            import glob
            for path in glob.glob(pattern):
                if os.path.isfile(path):
                    os.remove(path)
                    print(f"🗑️  已删除: {path}")
        elif os.path.isdir(pattern):
            shutil.rmtree(pattern)
            print(f"🗑️  已删除目录: {pattern}")


def build_exe():
    """使用 PyInstaller 构建 EXE"""
    
    # 确保在当前目录
    script_dir = Path(__file__).parent.absolute()
    os.chdir(script_dir)
    
    print("🔧 Valorant HWID 重置工具 - 打包脚本")
    print("=" * 50)
    
    # 检查 hwid_main.py 是否存在
    if not os.path.exists("hwid_main.py"):
        print("❌ 错误: 找不到 hwid_main.py 文件")
        return False
    
    # 可选：先清理
    response = input("🗑️  是否清理之前的构建文件？(y/N): ").strip().lower()
    if response == 'y':
        clean_build_dirs()
    
    print("\n📦 开始打包...")
    print("-" * 50)
    
    # PyInstaller 参数
    pyinstaller_args = [
        'pyinstaller',
        '--name=Valorant-HWID-重置工具',
        '--windowed',  # 不显示控制台窗口
        '--onefile',   # 打包为单个文件
        '--noconfirm', # 不询问确认
        '--clean',     # 清理临时文件
        
        # 图标（如果有的话）
        # '--icon=icon.ico',
        
        # 数据文件 - 包含 HWID 重置核心模块
        '--add-data', 'hwid_reset.py;.',
        
        # 隐藏导入
        '--hidden-import', 'PyQt6.sip',
        
        # 排除不必要的模块以减小体积
        '--exclude-module', 'matplotlib',
        '--exclude-module', 'numpy',
        '--exclude-module', 'pandas',
        '--exclude-module', 'PIL',
        '--exclude-module', 'scipy',
        '--exclude-module', 'tkinter',
        
        # 主脚本
        'hwid_main.py'
    ]
    
    try:
        result = subprocess.run(
            pyinstaller_args,
            check=True,
            capture_output=False,
            text=True
        )
        
        print("\n" + "=" * 50)
        print("✅ 打包成功！")
        print("=" * 50)
        
        exe_path = Path("dist") / "Valorant-HWID-重置工具.exe"
        if exe_path.exists():
            size_mb = exe_path.stat().st_size / (1024 * 1024)
            print(f"📁 输出文件: {exe_path.absolute()}")
            print(f"📊 文件大小: {size_mb:.2f} MB")
            print("\n💡 提示:")
            print("   • 可以直接复制此 EXE 文件到其他电脑运行")
            print("   • 不需要安装 Python 环境")
            print("   • 建议在 Windows 10/11 系统上运行")
        
        return True
        
    except subprocess.CalledProcessError as e:
        print("\n" + "=" * 50)
        print("❌ 打包失败！")
        print("=" * 50)
        print(f"错误代码: {e.returncode}")
        if e.stderr:
            print(f"错误信息:\n{e.stderr}")
        return False
    except FileNotFoundError:
        print("\n❌ 错误: 找不到 pyinstaller 命令")
        print("请先安装 PyInstaller: pip install pyinstaller")
        return False


def main():
    """主入口"""
    # 检查依赖
    try:
        import PyQt6
    except ImportError:
        print("❌ 错误: 未安装 PyQt6")
        print("请先运行: pip install -r requirements.txt")
        sys.exit(1)
    
    success = build_exe()
    
    if not success:
        sys.exit(1)
    
    # 询问是否打开输出目录
    response = input("\n📂 是否打开输出目录？(y/N): ").strip().lower()
    if response == 'y':
        dist_path = Path("dist").absolute()
        if os.name == 'nt':  # Windows
            os.startfile(dist_path)


if __name__ == '__main__':
    main()
