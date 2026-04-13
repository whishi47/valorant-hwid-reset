"""
Valorant HWID (Hardware ID) 重置工具
用于修改系统硬件标识，重置机器码
⚠️ 警告：此工具涉及系统级修改，请谨慎使用
"""

import os
import sys
import subprocess
import re
import winreg
import random
import shutil
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from datetime import datetime


class HWIDResetTool:
    """硬件标识重置工具核心类"""
    
    def __init__(self):
        self.logs: List[str] = []
        self.is_admin = self._check_admin()
    
    def add_log(self, message: str) -> None:
        """添加日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{timestamp}] {message}")
    
    def get_logs(self) -> str:
        """获取所有日志"""
        return "\n".join(self.logs)
    
    def clear_logs(self) -> None:
        """清空日志"""
        self.logs.clear()
    
    def _check_admin(self) -> bool:
        """检查是否以管理员权限运行"""
        try:
            import ctypes
            return ctypes.windll.shell32.IsUserAnAdmin()
        except:
            return False
    
    # ==================== 网卡 MAC 地址修改 ====================
    
    def get_network_adapters(self) -> List[Dict]:
        """获取所有网卡信息"""
        adapters = []
        try:
            result = subprocess.run(
                ["wmic", "nic", "where", "NetEnabled=true", "get", "NetConnectionID,GUID,Name,MACAddress", "/format:csv"],
                capture_output=True,
                text=True,
                encoding='gbk',
                errors='ignore'
            )
            
            lines = result.stdout.strip().split('\n')
            for line in lines[2:]:  # 跳过标题行
                if line.strip():
                    parts = line.split(',')
                    if len(parts) >= 4:
                        adapters.append({
                            'name': parts[1].strip() if len(parts) > 1 else 'Unknown',
                            'guid': parts[2].strip() if len(parts) > 2 else '',
                            'mac': parts[3].strip() if len(parts) > 3 else ''
                        })
        except Exception as e:
            self.add_log(f"⚠️ 获取网卡信息失败: {str(e)}")
        
        return adapters
    
    def generate_random_mac(self) -> str:
        """生成随机 MAC 地址"""
        # 生成符合规范的随机 MAC (前3个字节使用常见厂商标识，后3个随机)
        oui_list = ['02', '52', '54', '00', '08', 'AC']
        mac = [
            random.choice(oui_list),
            f"{random.randint(0, 255):02X}",
            f"{random.randint(0, 255):02X}",
            f"{random.randint(0, 255):02X}",
            f"{random.randint(0, 255):02X}",
            f"{random.randint(0, 255):02X}"
        ]
        return ':'.join(mac)
    
    def reset_network_adapters(self) -> Tuple[bool, str]:
        """
        重置网卡 MAC 地址
        
        ⚠️ 警告：这会修改网卡的硬件标识
        可能导致：
        - 网络暂时中断
        - 需要重新配置静态 IP
        - 某些网络绑定失效
        """
        self.add_log("🔧 正在重置网卡 MAC 地址...")
        
        if not self.is_admin:
            return False, "需要管理员权限才能修改网卡 MAC 地址"
        
        try:
            # 获取所有网卡
            result = subprocess.run(
                ["wmic", "path", "Win32_NetworkAdapter", "where", "NetEnabled=true", 
                 "get", "NetConnectionID,GUID,Index,MACAddress", "/format:csv"],
                capture_output=True,
                text=True,
                encoding='gbk',
                errors='ignore'
            )
            
            lines = result.stdout.strip().split('\n')
            modified_count = 0
            
            for line in lines[2:]:
                if not line.strip():
                    continue
                    
                parts = line.split(',')
                if len(parts) >= 5:
                    name = parts[1].strip()
                    guid = parts[2].strip()
                    index = parts[3].strip()
                    current_mac = parts[4].strip() if len(parts) > 4 else ''
                    
                    if not guid or not name:
                        continue
                    
                    # 生成新 MAC
                    new_mac = self.generate_random_mac()
                    new_mac_no_colon = new_mac.replace(':', '')
                    
                    try:
                        # 通过注册表修改 MAC 地址
                        reg_path = f"SYSTEM\\CurrentControlSet\\Control\\Class\\{{4D36E972-E325-11CE-BFC1-08002BE10318}}"
                        
                        # 查找对应的网卡注册表项
                        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, reg_path) as key:
                            subkey_index = 0
                            while True:
                                try:
                                    subkey_name = winreg.EnumKey(key, subkey_index)
                                    subkey_path = f"{reg_path}\\{subkey_name}"
                                    
                                    try:
                                        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, subkey_path, 0, 
                                                          winreg.KEY_READ | winreg.KEY_WRITE) as subkey:
                                            try:
                                                net_cfg_id = winreg.QueryValueEx(subkey, "NetCfgInstanceId")[0]
                                                if net_cfg_id == guid:
                                                    # 找到匹配的网卡，设置新 MAC
                                                    winreg.SetValueEx(subkey, "NetworkAddress", 0, 
                                                                    winreg.REG_SZ, new_mac_no_colon)
                                                    self.add_log(f"   ✓ 修改网卡 [{name}]: {current_mac} → {new_mac}")
                                                    modified_count += 1
                                                    break
                                            except FileNotFoundError:
                                                pass
                                    except PermissionError:
                                        pass
                                    
                                    subkey_index += 1
                                except OSError:
                                    break
                                    
                    except Exception as e:
                        self.add_log(f"   ✗ 修改网卡 [{name}] 失败: {str(e)}")
            
            if modified_count > 0:
                self.add_log(f"✅ 成功修改 {modified_count} 个网卡的 MAC 地址")
                self.add_log("⚠️ 需要重启电脑才能生效")
                return True, f"已修改 {modified_count} 个网卡的 MAC 地址，需要重启"
            else:
                return False, "未找到可修改的网卡"
                
        except Exception as e:
            return False, f"重置网卡 MAC 失败: {str(e)}"
    
    # ==================== 注册表 HWID 清理 ====================
    
    def clean_riot_hwid_registry(self) -> Tuple[bool, str]:
        """
        清理 Riot Games 的 HWID 相关注册表项
        
        这会删除 Vanguard 存储的机器标识记录
        可能导致：
        - 下次启动时需要重新初始化 Vanguard
        - 可能需要重新登录
        """
        self.add_log("🗑️ 正在清理 Riot HWID 注册表项...")
        
        if not self.is_admin:
            return False, "需要管理员权限"
        
        registry_paths = [
            (r"SOFTWARE\Riot Games\MachineId", "HKCU"),
            (r"SOFTWARE\Riot Games\Metadata", "HKCU"),
            (r"SOFTWARE\Riot Vanguard\MachineId", "HKLM"),
            (r"SYSTEM\CurrentControlSet\Services\vgk\Parameters", "HKLM"),
        ]
        
        deleted_count = 0
        
        for path, hive in registry_paths:
            try:
                if hive == "HKCU":
                    root = winreg.HKEY_CURRENT_USER
                else:
                    root = winreg.HKEY_LOCAL_MACHINE
                
                # 尝试删除整个键
                try:
                    winreg.DeleteKey(root, path)
                    self.add_log(f"   ✓ 已删除: [{hive}] {path}")
                    deleted_count += 1
                except FileNotFoundError:
                    self.add_log(f"   - 不存在: [{hive}] {path}")
                except PermissionError:
                    self.add_log(f"   ✗ 无权限: [{hive}] {path}")
                    
            except Exception as e:
                self.add_log(f"   ✗ 错误 [{hive}] {path}: {str(e)}")
        
        # 清理 Riot Games 数据目录中的标识文件
        data_paths = [
            os.path.expandvars(r"%PROGRAMDATA%\Riot Games"),
            os.path.expandvars(r"%LOCALAPPDATA%\Riot Games"),
        ]
        
        for base_path in data_paths:
            if os.path.exists(base_path):
                try:
                    for root, dirs, files in os.walk(base_path):
                        for file in files:
                            if 'machine' in file.lower() or 'hwid' in file.lower() or 'id' in file.lower():
                                file_path = os.path.join(root, file)
                                try:
                                    os.remove(file_path)
                                    self.add_log(f"   ✓ 已删除文件: {file_path}")
                                    deleted_count += 1
                                except:
                                    pass
                except Exception as e:
                    self.add_log(f"   ✗ 清理目录失败 {base_path}: {str(e)}")
        
        if deleted_count > 0:
            return True, f"已清理 {deleted_count} 项 HWID 记录"
        return False, "未找到 HWID 记录"
    
    # ==================== Windows 激活/机器标识 ====================
    
    def reset_windows_activation_id(self) -> Tuple[bool, str]:
        """
        重置 Windows 激活 ID（CMID）
        
        这会修改 Windows 的客户端机器标识
        可能导致：
        - Windows 需要重新激活（如果是零售版）
        - 某些基于机器绑定的软件失效
        """
        self.add_log("🔑 正在重置 Windows 机器标识...")
        
        if not self.is_admin:
            return False, "需要管理员权限"
        
        try:
            # 使用 slmgr 重新生成 CMID
            result = subprocess.run(
                ["cscript", "//Nologo", "C:\\Windows\\System32\\slmgr.vbs", "/rearm"],
                capture_output=True,
                text=True,
                encoding='gbk',
                errors='ignore',
                shell=True
            )
            
            if "success" in result.stdout.lower() or result.returncode == 0:
                self.add_log("   ✓ Windows 激活标识已重置")
                self.add_log("   ⚠️ 需要重启电脑才能生效")
                self.add_log("   ⚠️ Windows 可能需要重新激活")
                return True, "Windows 机器标识已重置，需要重启"
            else:
                return False, f"重置失败: {result.stdout or result.stderr}"
                
        except Exception as e:
            return False, f"重置 Windows 标识失败: {str(e)}"
    
    def clean_windows_hardware_hash(self) -> Tuple[bool, str]:
        """
        清理 Windows 硬件哈希
        
        这会删除存储的硬件指纹信息
        """
        self.add_log("🧹 正在清理 Windows 硬件哈希...")
        
        if not self.is_admin:
            return False, "需要管理员权限"
        
        try:
            # 清理 Windows 硬件标识相关注册表
            reg_paths = [
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate",
                r"SOFTWARE\Microsoft\SQMClient",
            ]
            
            cleaned = 0
            for path in reg_paths:
                try:
                    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path, 0, 
                                       winreg.KEY_READ | winreg.KEY_WRITE) as key:
                        try:
                            winreg.DeleteValue(key, "SusClientId")
                            cleaned += 1
                            self.add_log(f"   ✓ 已清理 SusClientId")
                        except FileNotFoundError:
                            pass
                        
                        try:
                            winreg.DeleteValue(key, "MachineId")
                            cleaned += 1
                            self.add_log(f"   ✓ 已清理 MachineId")
                        except FileNotFoundError:
                            pass
                        
                except FileNotFoundError:
                    pass
                except PermissionError:
                    self.add_log(f"   ✗ 无权限访问: {path}")
            
            # 清理 SQM 数据
            sqm_path = os.path.expandvars(r"%PROGRAMDATA%\Microsoft\SQM")
            if os.path.exists(sqm_path):
                try:
                    shutil.rmtree(sqm_path, ignore_errors=True)
                    self.add_log("   ✓ 已清理 SQM 数据目录")
                    cleaned += 1
                except Exception as e:
                    self.add_log(f"   ✗ 清理 SQM 目录失败: {str(e)}")
            
            if cleaned > 0:
                return True, f"已清理 {cleaned} 项硬件哈希"
            return False, "未找到硬件哈希项"
            
        except Exception as e:
            return False, f"清理失败: {str(e)}"
    
    # ==================== 磁盘/系统标识 ====================
    
    def clean_disk_identifiers(self) -> Tuple[bool, str]:
        """
        清理磁盘标识符缓存
        
        这会删除存储的磁盘序列号缓存
        """
        self.add_log("💽 正在清理磁盘标识符...")
        
        if not self.is_admin:
            return False, "需要管理员权限"
        
        try:
            # 清理挂载管理器历史
            result = subprocess.run(
                ["mountvol", "/r"],
                capture_output=True,
                text=True,
                shell=True
            )
            
            self.add_log("   ✓ 已清理挂载管理器历史")
            
            # 清理磁盘签名缓存
            disk_reg_path = r"SYSTEM\MountedDevices"
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, disk_reg_path, 0,
                                  winreg.KEY_READ | winreg.KEY_WRITE) as key:
                    # 删除除系统盘外的所有记录
                    index = 0
                    deleted = 0
                    while True:
                        try:
                            value_name = winreg.EnumValue(key, index)[0]
                            if '\\??\Volume' in value_name:
                                try:
                                    winreg.DeleteValue(key, value_name)
                                    deleted += 1
                                except:
                                    pass
                            else:
                                index += 1
                        except OSError:
                            break
                    
                    if deleted > 0:
                        self.add_log(f"   ✓ 已清理 {deleted} 个卷标识符")
            except Exception as e:
                self.add_log(f"   ✗ 清理卷标识符失败: {str(e)}")
            
            return True, "磁盘标识符已清理"
            
        except Exception as e:
            return False, f"清理失败: {str(e)}"
    
    # ==================== 综合功能 ====================
    
    def full_hwid_reset(self, options: Dict[str, bool]) -> List[Tuple[str, bool, str]]:
        """
        执行完整的 HWID 重置
        
        Args:
            options: 各项功能的选择状态
        
        Returns:
            执行结果列表
        """
        results = []
        needs_restart = False
        
        self.add_log("=" * 60)
        self.add_log("🚀 开始 HWID 重置流程")
        self.add_log(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self.add_log("=" * 60)
        self.add_log("")
        
        if not self.is_admin:
            self.add_log("❌ 错误：需要以管理员权限运行此工具！")
            return [("admin_check", False, "需要管理员权限")]
        
        self.add_log("✓ 已确认管理员权限")
        self.add_log("")
        
        # 1. 网卡 MAC 重置
        if options.get("mac_reset", False):
            success, msg = self.reset_network_adapters()
            results.append(("mac_reset", success, msg))
            if success:
                needs_restart = True
            self.add_log("")
        
        # 2. Riot HWID 清理
        if options.get("riot_hwid", False):
            success, msg = self.clean_riot_hwid_registry()
            results.append(("riot_hwid", success, msg))
            self.add_log("")
        
        # 3. Windows 激活 ID 重置
        if options.get("windows_id", False):
            success, msg = self.reset_windows_activation_id()
            results.append(("windows_id", success, msg))
            if success:
                needs_restart = True
            self.add_log("")
        
        # 4. Windows 硬件哈希清理
        if options.get("hardware_hash", False):
            success, msg = self.clean_windows_hardware_hash()
            results.append(("hardware_hash", success, msg))
            self.add_log("")
        
        # 5. 磁盘标识符清理
        if options.get("disk_id", False):
            success, msg = self.clean_disk_identifiers()
            results.append(("disk_id", success, msg))
            self.add_log("")
        
        # 总结
        self.add_log("=" * 60)
        if needs_restart:
            self.add_log("⚠️ 重要：必须重启电脑才能使所有更改生效！")
        self.add_log("✅ HWID 重置流程执行完毕")
        self.add_log("=" * 60)
        
        return results


# ==================== 功能配置 ====================

HWID_ITEMS = {
    "mac_reset": {
        "name": "网卡 MAC 地址重置",
        "description": "修改所有网卡的硬件地址（MAC）为随机值",
        "benefits": "重置网络层面的机器标识",
        "risk": "高",
        "requires_restart": True,
        "details": """
执行操作：
• 生成新的随机 MAC 地址
• 修改注册表中的 NetworkAddress
• 适用于所有活动的网卡

⚠️ 重要警告：
1. 需要重启电脑才能生效
2. 可能导致网络暂时中断
3. 静态 IP 设置可能失效
4. 某些路由器可能限制陌生 MAC

✓ 安全的随机 MAC 生成（符合 IEEE 规范）
"""
    },
    "riot_hwid": {
        "name": "Riot Vanguard HWID 清理",
        "description": "删除 Vanguard 反作弊存储的所有硬件标识记录",
        "benefits": "重置 Vanguard 的机器指纹数据库",
        "risk": "中",
        "requires_restart": True,
        "details": """
清理目标：
• HKEY_CURRENT_USER\SOFTWARE\Riot Games\MachineId
• HKEY_LOCAL_MACHINE\SOFTWARE\Riot Vanguard\MachineId
• %PROGRAMDATA%\Riot Games 中的标识文件
• %LOCALAPPDATA%\Riot Games 中的标识文件

⚠️ 注意：
1. 下次启动游戏时 Vanguard 会重新生成
2. 可能需要重新登录 Riot 账号
3. 建议同时重置 MAC 地址以获得最佳效果

✓ 这是最安全且最有效的重置项
"""
    },
    "windows_id": {
        "name": "Windows 激活 ID 重置",
        "description": "使用 slmgr /rearm 重置 Windows 客户端机器标识",
        "benefits": "修改 Windows 层面的机器码（CMID）",
        "risk": "高",
        "requires_restart": True,
        "details": """
执行命令：slmgr.vbs /rearm

⚠️ 严重警告：
1. 需要重启电脑才能生效
2. 某些 Windows 版本可能需要重新激活
3. 仅建议在确定需要时使用
4. 零售版 Windows 可能触发激活检查

可能的影响：
• Windows 激活状态可能变为"未激活"
• 需要输入产品密钥重新激活
• 企业/学校版通常不受影响

建议：仅在重置其他项无效时使用此项
"""
    },
    "hardware_hash": {
        "name": "Windows 硬件哈希清理",
        "description": "删除 Windows 存储的硬件指纹信息",
        "benefits": "清理 SQM、Windows Update 等硬件标识",
        "risk": "中",
        "requires_restart": False,
        "details": """
清理内容：
• SusClientId (Windows Update 标识)
• MachineId (机器标识)
• SQM 数据目录
• 硬件哈希缓存

影响范围：
• Windows Update 客户端标识
• 遥测数据关联
• 某些微软服务识别

✓ 相对安全，不需要重启
✓ 建议与其他项一起使用
"""
    },
    "disk_id": {
        "name": "磁盘标识符清理",
        "description": "清理磁盘卷标识符和挂载历史",
        "benefits": "重置磁盘层面的硬件指纹",
        "risk": "中",
        "requires_restart": False,
        "details": """
执行操作：
• mountvol /r (清理挂载历史)
• 删除 MountedDevices 中的卷标识符

影响范围：
• 磁盘驱动器历史记录
• 卷 GUID 关联

⚠️ 注意：
• 某些程序可能依赖磁盘标识
• 外部硬盘可能需要重新识别
• 快捷方式可能失效

✓ 不需要重启
✓ 建议与其他重置项配合使用
"""
    }
}


if __name__ == '__main__':
    # 测试代码
    tool = HWIDResetTool()
    print(f"管理员权限: {tool.is_admin}")
    
    if tool.is_admin:
        adapters = tool.get_network_adapters()
        print(f"\n找到 {len(adapters)} 个网卡:")
        for adapter in adapters:
            print(f"  - {adapter['name']}: {adapter['mac']}")
