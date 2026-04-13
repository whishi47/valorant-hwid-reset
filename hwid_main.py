"""
Valorant HWID (Hardware ID) 重置工具
⚠️ 警告：此工具会修改系统硬件标识，请谨慎使用
"""

import sys
import ctypes
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox, QTextEdit, 
    QGroupBox, QScrollArea, QMessageBox, QFileDialog, QFrame,
    QProgressBar, QDialog, QDialogButtonBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QIcon

from hwid_reset import HWIDResetTool, HWID_ITEMS


class DetailDialog(QMessageBox):
    """详细信息对话框"""
    def __init__(self, parent, item_key, item_info):
        super().__init__(parent)
        self.setWindowTitle(f"{item_info['name']} - 详细信息")
        self.setIcon(QMessageBox.Icon.Warning)
        
        # 设置样式
        self.setStyleSheet("""
            QMessageBox {
                background-color: #0f1419;
            }
            QLabel {
                color: #ffffff;
                font-size: 14px;
                line-height: 1.6;
            }
            QPushButton {
                background-color: #ff4655;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #ff5c69;
            }
        """)
        
        # 构建详细内容
        restart_tag = "🔴 需要重启" if item_info.get('requires_restart') else "🟢 无需重启"
        
        risk_color = {
            "低": "#4ade80",
            "中": "#fbbf24",
            "高": "#ef4444"
        }.get(item_info['risk'], "#ffffff")
        
        text = f"""
<b>📋 {item_info['name']}</b> <span style='color: #8b9eb0;'>{restart_tag}</span>

<b>📝 功能说明：</b><br>
{item_info['description']}

<b>✅ 预期效果：</b><br>
{item_info['benefits']}

<b>⚠️ 风险等级：<span style='color: {risk_color};'>{item_info['risk']}</span></b>

<b>📖 详细说明：</b>
<pre style='font-family: Consolas, monospace; font-size: 12px; color: #c9d1d9; background: #161b22; padding: 10px; border-radius: 6px; white-space: pre-wrap;'>"""
        
        text += item_info['details']
        text += "</pre>"
        
        self.setText(text)
        self.setStandardButtons(QMessageBox.StandardButton.Ok)


class WorkerThread(QThread):
    """后台执行 HWID 重置的工作线程"""
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(list, bool)
    
    def __init__(self, tool, options):
        super().__init__()
        self.tool = tool
        self.options = options
    
    def run(self):
        """执行 HWID 重置"""
        results = self.tool.full_hwid_reset(self.options)
        
        # 检查是否需要重启
        needs_restart = any(
            HWID_ITEMS.get(key, {}).get('requires_restart', False) 
            for key, success, _ in results if success
        )
        
        self.finished_signal.emit(results, needs_restart)


class WarningDialog(QDialog):
    """严重警告对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚠️ 严重警告")
        self.setMinimumWidth(600)
        self.setStyleSheet("""
            QDialog {
                background-color: #0f1419;
            }
            QLabel {
                color: #ffffff;
                font-size: 14px;
                line-height: 1.6;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # 警告标题
        title = QLabel("🔴 HWID 重置工具 - 严重警告")
        title.setStyleSheet("font-size: 22px; font-weight: bold; color: #ef4444;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # 警告内容
        warning_text = QLabel("""
<b>此工具将修改您的系统硬件标识（HWID）。</b>

<b>⚠️ 可能的风险包括：</b>
• 网络连接中断（MAC 地址修改）
• Windows 需要重新激活
• 某些软件授权失效
• 系统不稳定或启动问题
• <b>如果操作不当，可能导致系统无法启动</b>

<b>✅ 使用要求：</b>
• 必须以管理员权限运行
• 执行前创建系统还原点
• 理解每个选项的含义
• 准备好 Windows 安装介质（以防万一）

<b>📝 免责声明：</b>
使用此工具即表示您理解并接受所有风险。
作者不对任何直接或间接损失负责。

<b>确定要继续吗？</b>
        """)
        warning_text.setWordWrap(True)
        layout.addWidget(warning_text)
        
        # 复选框
        self.understand_checkbox = QCheckBox("我已阅读并理解上述风险，愿意自行承担后果")
        self.understand_checkbox.setStyleSheet("color: #ff4655; font-weight: bold; font-size: 14px;")
        layout.addWidget(self.understand_checkbox)
        
        # 按钮
        button_box = QDialogButtonBox()
        self.yes_btn = button_box.addButton("我已理解风险，继续", QDialogButtonBox.ButtonRole.AcceptRole)
        self.no_btn = button_box.addButton("取消，退出程序", QDialogButtonBox.ButtonRole.RejectRole)
        
        self.yes_btn.setEnabled(False)
        self.yes_btn.setStyleSheet("""
            background-color: #ef4444;
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            font-weight: bold;
        """)
        self.no_btn.setStyleSheet("""
            background-color: #2a2f35;
            color: #ffffff;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            font-weight: bold;
        """)
        
        self.understand_checkbox.toggled.connect(
            lambda checked: self.yes_btn.setEnabled(checked)
        )
        
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)


class HWIDResetApp(QMainWindow):
    """HWID 重置工具主窗口"""
    
    def __init__(self):
        super().__init__()
        self.tool = HWIDResetTool()
        self.checkboxes = {}
        self.worker = None
        
        # 先显示警告对话框
        if not self.show_initial_warning():
            sys.exit(0)
        
        # 检查管理员权限
        if not self.tool.is_admin:
            self.show_admin_error()
            sys.exit(1)
        
        self.init_ui()
        self.apply_styles()
        self.show_nic_info()
    
    def show_initial_warning(self):
        """显示初始警告"""
        dialog = WarningDialog(self)
        return dialog.exec() == QDialog.DialogCode.Accepted
    
    def show_admin_error(self):
        """显示管理员权限错误"""
        msg = QMessageBox(self)
        msg.setWindowTitle("❌ 权限不足")
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setText("""
<b>需要管理员权限</b>

此工具需要修改系统级设置，必须以管理员身份运行。

<b>解决方法：</b>
1. 右键点击此程序
2. 选择"以管理员身份运行"
3. 在 UAC 提示中点击"是"
        """)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.setStyleSheet("""
            QMessageBox {
                background-color: #0f1419;
            }
            QMessageBox QLabel {
                color: #ffffff;
                font-size: 14px;
                line-height: 1.6;
            }
        """)
        msg.exec()
    
    def show_nic_info(self):
        """显示网卡信息"""
        adapters = self.tool.get_network_adapters()
        if adapters:
            self.append_log("📡 检测到的网卡信息：")
            for adapter in adapters:
                self.append_log(f"   • {adapter['name']}: {adapter['mac']}")
            self.append_log("")
    
    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("🔴 Valorant HWID 重置工具 v1.0 ⚠️ 管理员")
        self.setMinimumSize(1100, 850)
        self.resize(1200, 900)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(16)
        main_layout.setContentsMargins(40, 25, 40, 25)
        
        # === 警告标题区域 ===
        warning_frame = QFrame()
        warning_frame.setObjectName("warningFrame")
        warning_frame.setFrameShape(QFrame.Shape.StyledPanel)
        warning_layout = QVBoxLayout(warning_frame)
        warning_layout.setContentsMargins(20, 15, 20, 15)
        
        warning_title = QLabel("🔴 HWID 重置工具 - 高风险操作 🔴")
        warning_title.setObjectName("warningTitle")
        warning_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        warning_layout.addWidget(warning_title)
        
        warning_desc = QLabel("此工具会修改系统硬件标识，可能导致系统不稳定。请确保理解所有风险！")
        warning_desc.setObjectName("warningDesc")
        warning_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        warning_desc.setWordWrap(True)
        warning_layout.addWidget(warning_desc)
        
        main_layout.addWidget(warning_frame)
        
        # === 管理员状态 ===
        admin_frame = QFrame()
        admin_frame.setObjectName("adminFrame")
        admin_layout = QHBoxLayout(admin_frame)
        admin_layout.setContentsMargins(15, 10, 15, 10)
        
        admin_status = QLabel(f"✓ 管理员权限: {'已获取' if self.tool.is_admin else '未获取'}")
        admin_status.setObjectName("adminStatus" if self.tool.is_admin else "adminStatusError")
        admin_layout.addWidget(admin_status)
        
        if not self.tool.is_admin:
            admin_btn = QPushButton("🔄 重新以管理员运行")
            admin_btn.setObjectName("adminBtn")
            admin_btn.clicked.connect(self.restart_as_admin)
            admin_layout.addWidget(admin_btn)
        
        admin_layout.addStretch()
        main_layout.addWidget(admin_frame)
        
        # === HWID 重置选项区域 ===
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        options_container = QWidget()
        options_layout = QVBoxLayout(options_container)
        options_layout.setSpacing(12)
        options_layout.setContentsMargins(5, 5, 15, 5)
        
        # 创建每个 HWID 重置选项
        for key, info in HWID_ITEMS.items():
            option_widget = self.create_option_widget(key, info)
            options_layout.addWidget(option_widget)
        
        options_layout.addStretch()
        scroll.setWidget(options_container)
        main_layout.addWidget(scroll, 1)
        
        # === 日志区域 ===
        log_group = QGroupBox("📋 操作日志")
        log_group.setObjectName("logGroup")
        log_layout = QVBoxLayout(log_group)
        log_layout.setContentsMargins(15, 15, 15, 15)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setPlaceholderText("操作日志将显示在这里...")
        self.log_text.setMinimumHeight(200)
        log_layout.addWidget(self.log_text)
        
        main_layout.addWidget(log_group)
        
        # === 进度条 ===
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setMinimumHeight(28)
        self.progress_bar.setMaximumHeight(28)
        main_layout.addWidget(self.progress_bar)
        
        # === 按钮区域 ===
        button_layout = QHBoxLayout()
        
        # 全选/取消全选按钮
        self.select_all_btn = QPushButton("☑️ 全选")
        self.select_all_btn.setObjectName("secondaryBtn")
        self.select_all_btn.clicked.connect(self.select_all)
        button_layout.addWidget(self.select_all_btn)
        
        self.deselect_all_btn = QPushButton("⬜ 取消全选")
        self.deselect_all_btn.setObjectName("secondaryBtn")
        self.deselect_all_btn.clicked.connect(self.deselect_all)
        button_layout.addWidget(self.deselect_all_btn)
        
        button_layout.addStretch()
        
        # 开始执行按钮
        self.execute_btn = QPushButton("🔴 执行 HWID 重置")
        self.execute_btn.setObjectName("dangerBtn")
        self.execute_btn.setMinimumHeight(52)
        self.execute_btn.setMinimumWidth(220)
        self.execute_btn.clicked.connect(self.show_confirmation)
        button_layout.addWidget(self.execute_btn)
        
        main_layout.addLayout(button_layout)
    
    def create_option_widget(self, key, info):
        """创建单个 HWID 重置选项部件"""
        widget = QFrame()
        widget.setObjectName("optionFrame")
        widget.setFrameShape(QFrame.Shape.StyledPanel)
        widget.setMinimumHeight(100)
        
        layout = QHBoxLayout(widget)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)
        
        # 复选框
        checkbox = QCheckBox()
        checkbox.setObjectName("optionCheckbox")
        checkbox.setMinimumSize(24, 24)
        self.checkboxes[key] = checkbox
        layout.addWidget(checkbox, 0, Qt.AlignmentFlag.AlignVCenter)
        
        # 信息区域
        info_layout = QVBoxLayout()
        info_layout.setSpacing(4)
        
        # 名称 + 重启标记
        restart_tag = "🔴 需重启" if info.get('requires_restart') else "🟢 无需重启"
        name_label = QLabel(f"<b>{info['name']}</b> <span style='color: #8b9eb0; font-size: 12px;'>{restart_tag}</span>")
        name_label.setObjectName("optionName")
        info_layout.addWidget(name_label)
        
        # 描述
        desc_label = QLabel(info['description'])
        desc_label.setObjectName("optionDesc")
        desc_label.setWordWrap(True)
        info_layout.addWidget(desc_label)
        
        # 效果说明
        benefit_label = QLabel(f"<span style='color: #4ade80;'>✓</span> {info['benefits']}")
        benefit_label.setObjectName("optionBenefit")
        benefit_label.setWordWrap(True)
        info_layout.addWidget(benefit_label)
        
        layout.addLayout(info_layout, 1)
        
        # 右侧控制区域
        right_layout = QVBoxLayout()
        right_layout.setSpacing(8)
        right_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        
        # 风险标签
        risk_colors = {
            "低": ("#4ade80", "🟢"),
            "中": ("#fbbf24", "🟡"),
            "高": ("#ef4444", "🔴")
        }
        color, icon = risk_colors.get(info['risk'], ("#ffffff", "⚪"))
        risk_label = QLabel(f"<span style='color: {color};'>{icon} 风险:{info['risk']}</span>")
        risk_label.setObjectName("riskLabel")
        risk_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(risk_label)
        
        # 详情按钮
        detail_btn = QPushButton("ℹ️ 详情")
        detail_btn.setObjectName("detailBtn")
        detail_btn.setMinimumWidth(70)
        detail_btn.setMinimumHeight(28)
        detail_btn.clicked.connect(lambda: self.show_details(key, info))
        right_layout.addWidget(detail_btn)
        
        layout.addLayout(right_layout)
        
        # 点击整个框架可以切换复选框
        def toggle_checkbox(event):
            checkbox.setChecked(not checkbox.isChecked())
        
        widget.mousePressEvent = toggle_checkbox
        
        return widget
    
    def apply_styles(self):
        """应用 HWID 重置工具主题样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0a0d12;
            }
            
            QWidget {
                background-color: #0a0d12;
                color: #ffffff;
                font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
            }
            
            #warningFrame {
                background-color: #451a1a;
                border: 2px solid #ef4444;
                border-radius: 10px;
            }
            
            #warningTitle {
                color: #ef4444;
                font-size: 24px;
                font-weight: bold;
            }
            
            #warningDesc {
                color: #fca5a5;
                font-size: 14px;
            }
            
            #adminFrame {
                background-color: #1a1f26;
                border: 1px solid #2d333b;
                border-radius: 8px;
            }
            
            #adminStatus {
                color: #4ade80;
                font-size: 14px;
                font-weight: bold;
            }
            
            #adminStatusError {
                color: #ef4444;
                font-size: 14px;
                font-weight: bold;
            }
            
            #adminBtn {
                background-color: #2a2f35;
                color: #ffffff;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
            }
            
            #adminBtn:hover {
                background-color: #3a3f45;
            }
            
            QGroupBox {
                background-color: #1a1f26;
                border: 1px solid #2d333b;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
                padding: 15px;
                font-weight: bold;
                color: #ffffff;
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 10px;
                color: #ff4655;
            }
            
            QPushButton {
                border: none;
                border-radius: 8px;
                padding: 12px 24px;
                font-weight: bold;
                font-size: 14px;
                min-height: 20px;
            }
            
            #secondaryBtn {
                background-color: #2a2f35;
                color: #8b9eb0;
                padding: 8px 15px;
            }
            
            #secondaryBtn:hover {
                background-color: #3a3f45;
                color: #ffffff;
            }
            
            #dangerBtn {
                background-color: #ef4444;
                color: #ffffff;
                font-size: 16px;
                font-weight: bold;
                padding: 15px 30px;
                min-width: 220px;
            }
            
            #dangerBtn:hover {
                background-color: #f87171;
                border: 2px solid #fca5a5;
            }
            
            #dangerBtn:pressed {
                background-color: #dc2626;
            }
            
            #dangerBtn:disabled {
                background-color: #5a3a3e;
                color: #8b7a7d;
            }
            
            #optionFrame {
                background-color: #141921;
                border: 2px solid #2d333b;
                border-radius: 12px;
                padding: 5px;
            }
            
            #optionFrame:hover {
                border-color: #ff4655;
                background-color: #1c2129;
            }
            
            QCheckBox {
                spacing: 12px;
            }
            
            QCheckBox::indicator {
                width: 22px;
                height: 22px;
                border: 2px solid #5a6573;
                border-radius: 6px;
                background-color: #161b22;
            }
            
            QCheckBox::indicator:checked {
                background-color: #ef4444;
                border-color: #ef4444;
            }
            
            QCheckBox::indicator:hover {
                border-color: #ef4444;
                background-color: #1c2128;
            }
            
            #optionName {
                color: #ffffff;
                font-size: 15px;
            }
            
            #optionDesc {
                color: #8b949e;
                font-size: 13px;
            }
            
            #optionBenefit {
                color: #7d8590;
                font-size: 12px;
            }
            
            #riskLabel {
                font-size: 12px;
                font-weight: bold;
            }
            
            #detailBtn {
                background-color: #2a2f35;
                color: #8b9eb0;
                font-size: 12px;
                padding: 4px 8px;
            }
            
            #detailBtn:hover {
                background-color: #3a3f45;
                color: #ffffff;
            }
            
            QTextEdit {
                background-color: #0f1419;
                border: 2px solid #2d333b;
                border-radius: 8px;
                padding: 12px;
                color: #c9d1d9;
                font-family: 'JetBrains Mono', 'Consolas', 'Courier New', monospace;
                font-size: 13px;
                line-height: 1.6;
            }
            
            QTextEdit::placeholder {
                color: #5a6573;
            }
            
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            
            QScrollBar:vertical {
                background-color: #161b22;
                width: 12px;
                border-radius: 6px;
            }
            
            QScrollBar::handle:vertical {
                background-color: #3a3f45;
                border-radius: 6px;
                min-height: 30px;
            }
            
            QScrollBar::handle:vertical:hover {
                background-color: #ef4444;
            }
            
            QProgressBar {
                background-color: #1a1f26;
                border: none;
                border-radius: 6px;
                text-align: center;
                color: #ffffff;
                font-weight: bold;
                min-height: 28px;
            }
            
            QProgressBar::chunk {
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #ef4444,
                    stop: 1 #f87171);
                border-radius: 6px;
            }
        """)
    
    def restart_as_admin(self):
        """以管理员权限重新启动"""
        try:
            import ctypes
            ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, __file__, None, 1)
            sys.exit(0)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法提升权限: {str(e)}")
    
    def select_all(self):
        """全选所有选项"""
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(True)
        self.append_log("☑️ 已全选所有 HWID 重置项")
    
    def deselect_all(self):
        """取消全选"""
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(False)
        self.append_log("⬜ 已取消全选")
    
    def show_details(self, key, info):
        """显示详细信息"""
        dialog = DetailDialog(self, key, info)
        dialog.exec()
    
    def show_confirmation(self):
        """显示执行确认对话框"""
        # 检查选中的选项
        selected = [k for k, v in self.checkboxes.items() if v.isChecked()]
        
        if not selected:
            QMessageBox.warning(self, "⚠️ 警告", "请至少选择一个重置项目！")
            return
        
        # 检查高风险项
        high_risk = [k for k in selected if HWID_ITEMS[k]['risk'] == '高']
        needs_restart = any(HWID_ITEMS[k].get('requires_restart') for k in selected)
        
        # 构建确认信息
        message = f"""
<b>🔴 你选择了以下 {len(selected)} 个高风险操作：</b>

{chr(10).join(f"  • {HWID_ITEMS[k]['name']} [<span style='color: #ef4444;'>{HWID_ITEMS[k]['risk']}风险</span>]" for k in selected)}

"""
        if high_risk:
            message += """
<b style='color: #ef4444;'>⚠️ 包含高风险操作！</b>

"""
        
        if needs_restart:
            message += """
<b style='color: #fbbf24;'>🔄 需要重启电脑才能生效！</b>

"""
        
        message += """
<b>📋 执行前请确认：</b>
• 已创建系统还原点
• 已备份重要数据
• 理解可能导致系统不稳定
• 准备好 Windows 安装介质（应急）

<b>确定要执行吗？</b>
"""
        
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("🔔 最终确认")
        msg_box.setIcon(QMessageBox.Icon.Warning)
        msg_box.setText(message)
        msg_box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        msg_box.setDefaultButton(QMessageBox.StandardButton.No)
        msg_box.button(QMessageBox.StandardButton.Yes).setText("🔴 确认执行")
        msg_box.button(QMessageBox.StandardButton.No).setText("✗ 取消")
        
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #0f1419;
            }
            QMessageBox QLabel {
                color: #ffffff;
                font-size: 14px;
                line-height: 1.6;
            }
        """)
        
        reply = msg_box.exec()
        
        if reply == QMessageBox.StandardButton.Yes:
            self.execute_reset(selected)
    
    def execute_reset(self, selected):
        """执行 HWID 重置"""
        # 清空日志
        self.log_text.clear()
        self.tool.clear_logs()
        
        # 禁用按钮
        self.execute_btn.setEnabled(False)
        self.execute_btn.setText("🔄 执行中...")
        
        # 显示进度条
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(selected))
        self.progress_bar.setValue(0)
        
        # 构建选项字典
        options = {k: k in selected for k in HWID_ITEMS.keys()}
        
        # 创建工作线程
        self.worker = WorkerThread(self.tool, options)
        self.worker.log_signal.connect(self.append_log)
        self.worker.finished_signal.connect(self.on_reset_finished)
        self.worker.start()
    
    def append_log(self, message):
        """添加日志"""
        self.log_text.append(message)
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def on_reset_finished(self, results, needs_restart):
        """重置完成回调"""
        # 统计结果
        success_count = sum(1 for _, success, _ in results if success)
        total_count = len(results)
        
        # 显示结果对话框
        result_msg = f"""
<b>📊 执行结果统计</b>

成功: <span style='color: #4ade80;'>{success_count}</span> / {total_count}

<b>详细结果：</b>
{chr(10).join(f"  {'✓' if success else '✗'} {HWID_ITEMS[key]['name']}: {msg}" for key, success, msg in results)}

"""
        if needs_restart:
            result_msg += """
<b style='color: #ef4444;'>⚠️ 必须重启电脑才能生效！</b>

请在重启后：
1. 检查网络连接是否正常
2. 启动 Valorant 测试
3. 如有问题，使用系统还原点恢复
"""
        else:
            result_msg += """
<b>✅ 无需重启，更改已生效</b>
"""
        
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("✅ 执行完成")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setText(result_msg)
        
        if needs_restart:
            msg_box.addButton("立即重启", QMessageBox.ButtonRole.AcceptRole)
            msg_box.addButton("稍后重启", QMessageBox.ButtonRole.RejectRole)
        else:
            msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #0f1419;
            }
            QMessageBox QLabel {
                color: #ffffff;
                font-size: 14px;
                line-height: 1.6;
            }
        """)
        
        reply = msg_box.exec()
        
        # 如果用户选择立即重启
        if needs_restart and msg_box.clickedButton().text() == "立即重启":
            import os
            os.system("shutdown /r /t 0")
        
        # 恢复按钮状态
        self.execute_btn.setEnabled(True)
        self.execute_btn.setText("🔴 执行 HWID 重置")
        self.progress_bar.setVisible(False)


def main():
    """主入口"""
    # 设置高 DPI 支持
    os.environ['QT_AUTO_SCREEN_SCALE_FACTOR'] = '1'
    os.environ['QT_SCALE_FACTOR'] = '1'
    
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # 设置全局字体
    font = QFont('Segoe UI', 10)
    if not QFont(font).exactMatch():
        font = QFont('Microsoft YaHei', 10)
    app.setFont(font)
    
    window = HWIDResetApp()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
