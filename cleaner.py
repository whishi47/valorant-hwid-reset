import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Tuple


class ValorantCleaner:
    """无畏契约(Valorant)机器码重置工具 - 清理模块"""
    
    def __init__(self, valorant_path: str = ""):
        self.valorant_path = valorant_path
        self.riot_path = os.path.join(valorant_path, "..", "..") if valorant_path else ""
        self.logs: List[str] = []
    
    def add_log(self, message: str) -> None:
        """添加日志"""
        self.logs.append(message)
    
    def get_riot_client_path(self) -> str:
        """获取 Riot Games 根路径"""
        if not self.valorant_path:
            # 尝试默认路径
            default_paths = [
                r"C:\Riot Games",
                r"C:\Program Files\Riot Games",
                r"C:\Program Files (x86)\Riot Games",
            ]
            for path in default_paths:
                if os.path.exists(path):
                    return path
            return ""
        return os.path.normpath(os.path.join(self.valorant_path, "..", ".."))
    
    def clean_riot_client_cache(self) -> Tuple[bool, str]:
        """
        清理 Riot Games 客户端缓存
        
        作用：清除客户端登录状态、更新缓存、配置缓存
        可能解决的问题：登录失败、客户端卡顿、更新错误
        """
        self.add_log("📁 正在清理 Riot Games 客户端缓存...")
        
        riot_path = self.get_riot_client_path()
        if not riot_path or not os.path.exists(riot_path):
            return False, "未找到 Riot Games 安装路径"
        
        cache_dirs = [
            ("Riot Games 数据目录", os.path.expandvars(r"%PROGRAMDATA%\Riot Games")),
            ("Riot Games 本地数据", os.path.expandvars(r"%LOCALAPPDATA%\Riot Games")),
            ("Riot 客户端数据", os.path.expandvars(r"%LOCALAPPDATA%\Riot Games\Riot Client")),
        ]
        
        success_count = 0
        for name, path in cache_dirs:
            if os.path.exists(path):
                try:
                    shutil.rmtree(path, ignore_errors=True)
                    self.add_log(f"   ✓ 已清理: {name}")
                    success_count += 1
                except Exception as e:
                    self.add_log(f"   ✗ 清理失败 {name}: {str(e)}")
            else:
                self.add_log(f"   - 跳过（不存在）: {name}")
        
        if success_count > 0:
            return True, f"成功清理 {success_count} 个缓存目录"
        return False, "未找到可清理的缓存"
    
    def clean_valorant_config(self) -> Tuple[bool, str]:
        """
        清理 Valorant 游戏配置
        
        作用：重置游戏内设置（分辨率、按键绑定、画质等）
        可能解决的问题：游戏设置异常、画面显示错误
        ⚠️ 注意：这将重置你的游戏设置到默认值
        """
        self.add_log("🎮 正在清理 Valorant 游戏配置...")
        
        config_paths = [
            ("Valorant 配置", os.path.expandvars(r"%LOCALAPPDATA%\VALORANT\Saved\Config")),
            ("Valorant 日志", os.path.expandvars(r"%LOCALAPPDATA%\VALORANT\Saved\Logs")),
            ("Valorant 崩溃转储", os.path.expandvars(r"%LOCALAPPDATA%\VALORANT\Saved\Crashes")),
        ]
        
        success_count = 0
        for name, path in config_paths:
            if os.path.exists(path):
                try:
                    shutil.rmtree(path, ignore_errors=True)
                    self.add_log(f"   ✓ 已清理: {name}")
                    success_count += 1
                except Exception as e:
                    self.add_log(f"   ✗ 清理失败 {name}: {str(e)}")
            else:
                self.add_log(f"   - 跳过（不存在）: {name}")
        
        if success_count > 0:
            return True, f"成功清理 {success_count} 个配置目录"
        return False, "未找到可清理的配置"
    
    def clean_windows_dns(self) -> Tuple[bool, str]:
        """
        清理 Windows DNS 缓存
        
        作用：清除 DNS 解析缓存
        可能解决的问题：游戏连接问题、无法连接服务器
        """
        self.add_log("🌐 正在清理 Windows DNS 缓存...")
        
        try:
            result = subprocess.run(
                ["ipconfig", "/flushdns"],
                capture_output=True,
                text=True,
                encoding='gbk',
                check=True
            )
            self.add_log("   ✓ DNS 缓存已刷新")
            return True, "DNS 缓存清理成功"
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr if e.stderr else e.stdout
            return False, f"DNS 清理失败: {error_msg}"
        except Exception as e:
            return False, f"DNS 清理出错: {str(e)}"
    
    def clean_windows_temp(self) -> Tuple[bool, str]:
        """
        清理 Windows 临时文件
        
        作用：释放磁盘空间，清除可能损坏的临时数据
        可能解决的问题：系统卡顿、程序异常
        """
        self.add_log("🗑️ 正在清理 Windows 临时文件...")
        
        temp_paths = [
            os.environ.get("TEMP", ""),
            os.environ.get("TMP", ""),
            os.path.expandvars(r"%WINDIR%\Temp"),
        ]
        
        cleaned_count = 0
        error_count = 0
        
        for path in temp_paths:
            if path and os.path.exists(path):
                try:
                    for item in os.listdir(path):
                        item_path = os.path.join(path, item)
                        try:
                            if os.path.isfile(item_path):
                                os.remove(item_path)
                                cleaned_count += 1
                            elif os.path.isdir(item_path):
                                shutil.rmtree(item_path, ignore_errors=True)
                                cleaned_count += 1
                        except Exception:
                            error_count += 1
                    self.add_log(f"   ✓ 已清理: {path}")
                except Exception as e:
                    self.add_log(f"   ✗ 清理失败 {path}: {str(e)}")
        
        if cleaned_count > 0:
            return True, f"清理了 {cleaned_count} 个临时文件"
        return False, "未找到可清理的临时文件"
    
    def clean_network_adapters(self) -> Tuple[bool, str]:
        """
        重置网络适配器设置（高级）
        
        作用：重置网络配置，包括 Winsock 和 TCP/IP 堆栈
        可能解决的问题：网络连接问题、高延迟
        ⚠️ 警告：这将重置所有网络适配器，可能导致网络短暂中断
        ⚠️ 需要重新启动计算机才能生效
        """
        self.add_log("🔌 正在重置网络适配器...")
        
        try:
            # 重置 Winsock
            result1 = subprocess.run(
                ["netsh", "winsock", "reset"],
                capture_output=True,
                text=True,
                encoding='gbk',
                check=True
            )
            self.add_log("   ✓ Winsock 已重置")
            
            # 重置 TCP/IP
            result2 = subprocess.run(
                ["netsh", "int", "ip", "reset"],
                capture_output=True,
                text=True,
                encoding='gbk',
                check=True
            )
            self.add_log("   ✓ TCP/IP 已重置")
            
            return True, "网络适配器重置成功（需要重启电脑）"
        except subprocess.CalledProcessError as e:
            return False, f"网络重置失败: {e.stderr or e.stdout}"
        except Exception as e:
            return False, f"网络重置出错: {str(e)}"
    
    def clean_all(self, options: Dict[str, bool]) -> List[Tuple[bool, str]]:
        """
        执行所有选中的清理任务
        
        Args:
            options: 清理选项字典，键为清理项名称，值为是否执行
        
        Returns:
            每个任务的 (success, message) 结果列表
        """
        results = []
        
        if options.get("riot_cache", False):
            results.append(("riot_cache", *self.clean_riot_client_cache()))
        
        if options.get("valorant_config", False):
            results.append(("valorant_config", *self.clean_valorant_config()))
        
        if options.get("dns_cache", False):
            results.append(("dns_cache", *self.clean_windows_dns()))
        
        if options.get("temp_files", False):
            results.append(("temp_files", *self.clean_windows_temp()))
        
        if options.get("network_reset", False):
            results.append(("network_reset", *self.clean_network_adapters()))
        
        return results
    
    def get_logs(self) -> str:
        """获取所有日志内容"""
        return "\n".join(self.logs)
    
    def clear_logs(self) -> None:
        """清空日志"""
        self.logs.clear()


# 清理项配置
CLEAN_ITEMS = {
    "riot_cache": {
        "name": "Riot Games 客户端缓存",
        "description": "清除客户端登录状态、更新缓存、配置缓存",
        "benefits": "可能解决：登录失败、客户端卡顿、更新错误",
        "risk": "低",
        "details": """
清理内容包括：
• ProgramData\\Riot Games - 全局配置数据
• AppData\\Local\\Riot Games - 本地缓存
• Riot Client 数据 - 客户端特定缓存

⚠️ 注意：清理后首次启动可能需要重新登录
"""
    },
    "valorant_config": {
        "name": "Valorant 游戏配置",
        "description": "重置游戏内设置（分辨率、按键绑定、画质等）",
        "benefits": "可能解决：游戏设置异常、画面显示错误",
        "risk": "中",
        "details": """
清理内容包括：
• Valorant\\Saved\\Config - 游戏配置文件
• Valorant\\Saved\\Logs - 游戏日志文件
• Valorant\\Saved\\Crashes - 崩溃转储文件

⚠️ 警告：这将重置你的游戏设置到默认值！
你需要重新设置分辨率、灵敏度、按键绑定等。
"""
    },
    "dns_cache": {
        "name": "Windows DNS 缓存",
        "description": "清除 DNS 解析缓存",
        "benefits": "可能解决：游戏连接问题、无法连接服务器",
        "risk": "低",
        "details": """
执行命令：ipconfig /flushdns

DNS 缓存可能包含过时或损坏的解析记录，
清除后可以强制重新查询最新的服务器地址。

✓ 安全，无任何副作用
"""
    },
    "temp_files": {
        "name": "Windows 临时文件",
        "description": "释放磁盘空间，清除可能损坏的临时数据",
        "benefits": "可能解决：系统卡顿、程序异常",
        "risk": "低",
        "details": """
清理内容包括：
• %TEMP% 目录
• %TMP% 目录  
• Windows\\Temp 目录

这些文件都是临时生成的，清理后不会影响系统运行。
注意：某些正在使用的文件可能无法删除（这是正常的）。
"""
    },
    "network_reset": {
        "name": "网络适配器重置（高级）",
        "description": "重置网络配置，包括 Winsock 和 TCP/IP 堆栈",
        "benefits": "可能解决：网络连接问题、高延迟、丢包",
        "risk": "高",
        "details": """
执行命令：
• netsh winsock reset
• netsh int ip reset

⚠️ 重要警告：
1. 这将重置所有网络适配器设置
2. 可能导致网络短暂中断（几秒）
3. 需要重新启动计算机才能生效
4. 某些 VPN 或特殊网络配置可能需要重新设置

建议仅在确实遇到网络问题时使用。
"""
    }
}
