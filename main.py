import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox, QTextEdit, 
    QGroupBox, QScrollArea, QMessageBox, QFileDialog, QFrame,
    QProgressBar, QSplitter
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon, QPalette, QColor

from cleaner import ValorantCleaner, CLEAN_ITEMS


class WorkerThread(QThread):
    """后台执行清理任务的工作线程"""
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)
    finished_signal = pyqtSignal(list)
    
    def __init__(self, cleaner, options):
        super().__init__()
        self.cleaner = cleaner
        self.options = options
    
    def run(self):
        """执行清理任务"""
        results = self.cleaner.clean_all(self.options)
        self.finished_signal.emit(results)


class DetailDialog(QMessageBox):
    """详细信息对话框"""
    def __init__(self, parent, item_key, item_info):
        super().__init__(parent)
        self.setWindowTitle(f"{item_info['name']} - 详细信息")
        self.setIcon(QMessageBox.Icon.Information)
        
        # 设置样式
        self.setStyleSheet("""
            QMessageBox {
                background-color: #0f1419;
            }
            QLabel {
                color: #ffffff;
                font-size: 14px;
            }
            QPushButton {
                background-color: #ff4655;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #ff5c69;
            }
        """)
        
        # 构建详细内容
        risk_color = {
            "低": "#4ade80",
            "中": "#fbbf24",
            "高": "#ef4444"
        }.get(item_info['risk'], "#ffffff")
        
        text = f"""
<b>📋 {item_info['name']}</b>

<b>📝 功能说明：</b>
{item_info['description']}

<b>✅ 解决的问题：</b>
{item_info['benefits']}

<b>⚠️ 风险等级：<span style='color: {risk_color};'>{item_info['risk']}</span></b>

<b>📖 详细说明：</b>
<pre style='font-family: Consolas, monospace; white-space: pre-wrap;'>{item_info['details']}</pre>
        """
        
        self.setText(text)
        self.setStandardButtons(QMessageBox.StandardButton.Ok)


class ValorantResetTool(QMainWindow):
    """Valorant 机器码重置工具 - 主窗口"""
    
    def __init__(self):
        super().__init__()
        self.cleaner = ValorantCleaner()
        self.checkboxes = {}
        self.worker = None
        self.init_ui()
        self.apply_styles()
    
    def init_ui(self):
        """初始化用户界面 - 优化版"""
        self.setWindowTitle("Valorant 机器码重置工具 v1.0")
        self.setMinimumSize(1000, 750)
        self.resize(1100, 800)
        
        # 中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(16)
        main_layout.setContentsMargins(40, 25, 40, 25)
        
        # === 标题区域 ===
        title_label = QLabel("⚔️ Valorant 机器码重置工具")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setObjectName("title")
        main_layout.addWidget(title_label)
        
        # 副标题
        subtitle = QLabel("安全清理游戏缓存和配置，修复游戏错误")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setObjectName("subtitle")
        main_layout.addWidget(subtitle)
        
        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setObjectName("separator")
        main_layout.addWidget(line)
        
        # === 路径选择区域 ===
        path_group = QGroupBox("🎮 Valorant 安装路径")
        path_group.setObjectName("pathGroup")
        path_layout = QHBoxLayout(path_group)
        path_layout.setSpacing(12)
        path_layout.setContentsMargins(15, 15, 15, 15)
        
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("请选择或输入 Valorant 安装路径（例如：C:\\Riot Games\\VALORANT\\live）...")
        self.path_input.setMinimumHeight(42)
        path_layout.addWidget(self.path_input, 1)
        
        browse_btn = QPushButton("📁 浏览")
        browse_btn.setObjectName("browseBtn")
        browse_btn.clicked.connect(self.browse_path)
        browse_btn.setMinimumWidth(100)
        browse_btn.setMinimumHeight(42)
        path_layout.addWidget(browse_btn)
        
        main_layout.addWidget(path_group)
        
        # === 清理选项区域 ===
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        options_container = QWidget()
        options_layout = QVBoxLayout(options_container)
        options_layout.setSpacing(12)
        options_layout.setContentsMargins(5, 5, 15, 5)
        
        # 创建每个清理选项
        for key, info in CLEAN_ITEMS.items():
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
        self.log_text.setMinimumHeight(180)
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
        self.execute_btn = QPushButton("🚀 开始执行清理")
        self.execute_btn.setObjectName("executeBtn")
        self.execute_btn.setMinimumHeight(52)
        self.execute_btn.setMinimumWidth(200)
        self.execute_btn.clicked.connect(self.show_confirmation)
        button_layout.addWidget(self.execute_btn)
        
        main_layout.addLayout(button_layout)
    
    def create_option_widget(self, key, info):
        """创建单个选项部件 - 优化版"""
        widget = QFrame()
        widget.setObjectName("optionFrame")
        widget.setFrameShape(QFrame.Shape.StyledPanel)
        widget.setMinimumHeight(90)
        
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
        
        # 名称
        name_label = QLabel(f"<b>{info['name']}</b>")
        name_label.setObjectName("optionName")
        name_label.setStyleSheet("font-size: 15px;")
        info_layout.addWidget(name_label)
        
        # 描述
        desc_label = QLabel(info['description'])
        desc_label.setObjectName("optionDesc")
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("font-size: 13px; color: #8b949e;")
        info_layout.addWidget(desc_label)
        
        # 解决什么问题
        benefit_label = QLabel(f"<span style='color: #4ade80;'>✓</span> {info['benefits']}")
        benefit_label.setObjectName("optionBenefit")
        benefit_label.setWordWrap(True)
        benefit_label.setStyleSheet("font-size: 12px; color: #7d8590;")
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
        detail_btn.setStyleSheet("padding: 4px 8px; font-size: 12px;")
        detail_btn.clicked.connect(lambda: self.show_details(key, info))
        right_layout.addWidget(detail_btn)
        
        layout.addLayout(right_layout)
        
        # 点击整个框架可以切换复选框
        def toggle_checkbox(event):
            checkbox.setChecked(not checkbox.isChecked())
        
        widget.mousePressEvent = toggle_checkbox
        
        return widget
    
    def apply_styles(self):
        """应用 Valorant 主题样式 - 优化版"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0f1419;
            }
            
            QWidget {
                background-color: #0f1419;
                color: #ffffff;
                font-family: 'Segoe UI', 'Microsoft YaHei', sans-serif;
            }
            
            #title {
                color: #ff4655;
                font-size: 32px;
                font-weight: bold;
                padding: 15px;
                letter-spacing: 2px;
            }
            
            #subtitle {
                color: #8b9eb0;
                font-size: 14px;
                padding-bottom: 15px;
            }
            
            #separator {
                color: #2a2f35;
                max-height: 2px;
                background-color: #2a2f35;
                margin: 5px 0;
            }
            
            QGroupBox {
                background-color: #1f2328;
                border: 1px solid #2a2f35;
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
            
            QLineEdit {
                background-color: #161b22;
                border: 2px solid #30363d;
                border-radius: 8px;
                padding: 12px 16px;
                color: #ffffff;
                font-size: 14px;
                selection-background-color: #ff4655;
                min-height: 20px;
            }
            
            QLineEdit:focus {
                border-color: #ff4655;
                background-color: #1c2128;
            }
            
            QLineEdit::placeholder {
                color: #5a6573;
            }
            
            QPushButton {
                border: none;
                border-radius: 8px;
                padding: 12px 24px;
                font-weight: bold;
                font-size: 14px;
                min-height: 20px;
            }
            
            #browseBtn {
                background-color: #2a2f35;
                color: #ffffff;
            }
            
            #browseBtn:hover {
                background-color: #3a3f45;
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
            
            #executeBtn {
                background-color: #ff4655;
                color: #ffffff;
                font-size: 16px;
                font-weight: bold;
                padding: 15px 30px;
                min-width: 180px;
            }
            
            #executeBtn:hover {
                background-color: #ff5c69;
                border: 2px solid #ff8a93;
            }
            
            #executeBtn:pressed {
                background-color: #cc3844;
            }
            
            #executeBtn:disabled {
                background-color: #5a3a3e;
                color: #8b7a7d;
            }
            
            #optionFrame {
                background-color: #1a1f26;
                border: 2px solid #2d333b;
                border-radius: 12px;
                padding: 5px;
            }
            
            #optionFrame:hover {
                border-color: #ff4655;
                background-color: #222830;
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
                background-color: #ff4655;
                border-color: #ff4655;
            }
            
            QCheckBox::indicator:hover {
                border-color: #ff4655;
                background-color: #1c2128;
            }
            
            #optionName {
                color: #ffffff;
                font-size: 15px;
            }
            
            #optionDesc {
                color: #8b9eb0;
                font-size: 13px;
            }
            
            #optionBenefit {
                color: #8b9eb0;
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
                padding: 5px 10px;
            }
            
            #detailBtn:hover {
                background-color: #3a3f45;
                color: #ffffff;
            }
            
            QTextEdit {
                background-color: #161b22;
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
                background-color: #ff4655;
            }
            
            QProgressBar {
                background-color: #1a1f26;
                border: none;
                border-radius: 6px;
                text-align: center;
                color: #ffffff;
                font-weight: bold;
                min-height: 25px;
            }
            
            QProgressBar::chunk {
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 #ff4655,
                    stop: 1 #ff8a93);
                border-radius: 6px;
            }
            
            QMessageBox {
                background-color: #0f1419;
            }
            
            QMessageBox QLabel {
                color: #ffffff;
            }
            
            QMessageBox QPushButton {
                background-color: #ff4655;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 4px;
                font-weight: bold;
                min-width: 80px;
            }
            
            QMessageBox QPushButton:hover {
                background-color: #ff5c69;
            }
        """)
    
    def browse_path(self):
        """浏览选择路径"""
        folder = QFileDialog.getExistingDirectory(
            self,
            "选择 Valorant 安装目录",
            "C:/Riot Games",
            QFileDialog.Option.ShowDirsOnly
        )
        if folder:
            self.path_input.setText(folder)
            self.cleaner.valorant_path = folder
            self.append_log(f"✓ 已设置路径: {folder}")
    
    def select_all(self):
        """全选所有选项"""
        for checkbox in self.checkboxes.values():
            checkbox.setChecked(True)
        self.append_log("☑️ 已全选所有选项")
    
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
            QMessageBox.warning(
                self,
                "⚠️ 警告",
                "请至少选择一个清理项目！"
            )
            return
        
        # 构建确认信息
        selected_names = [CLEAN_ITEMS[k]['name'] for k in selected]
        has_high_risk = any(CLEAN_ITEMS[k]['risk'] == '高' for k in selected)
        
        message = f"""
<b>你选择了以下 {len(selected)} 个项目进行清理：</b>

{chr(10).join(f"  • {name}" for name in selected_names)}

"""
        if has_high_risk:
            message += """
<b style='color: #ef4444;'>⚠️ 警告：你选择了高风险的清理项目！</b>
<b style='color: #ef4444;'>网络重置需要重启计算机，请确保已保存所有工作。</b>

"""
        
        message += """
<b>📋 重要提示：</b>
• 清理过程中请勿关闭程序或启动游戏
• 某些清理项需要重新登录 Riot 账号
• 建议在清理后重启计算机

<b>确定要继续吗？</b>
"""
        
        # 创建确认对话框
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("🔔 执行确认")
        msg_box.setIcon(QMessageBox.Icon.Question)
        msg_box.setText(message)
        msg_box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        msg_box.setDefaultButton(QMessageBox.StandardButton.No)
        msg_box.button(QMessageBox.StandardButton.Yes).setText("✓ 确定执行")
        msg_box.button(QMessageBox.StandardButton.No).setText("✗ 取消")
        
        # 应用样式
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
            self.execute_clean(selected)
    
    def execute_clean(self, selected):
        """执行清理"""
        # 更新路径
        self.cleaner.valorant_path = self.path_input.text()
        
        # 清空日志
        self.log_text.clear()
        self.cleaner.clear_logs()
        
        # 禁用按钮
        self.execute_btn.setEnabled(False)
        self.execute_btn.setText("🔄 执行中...")
        
        # 显示进度条
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(selected))
        self.progress_bar.setValue(0)
        
        # 构建选项字典
        options = {k: k in selected for k in CLEAN_ITEMS.keys()}
        
        # 记录开始
        self.append_log("=" * 50)
        self.append_log("🚀 开始执行清理任务")
        self.append_log(f"📅 时间: 初始化完成")
        self.append_log("=" * 50)
        
        # 创建工作线程
        self.worker = WorkerThread(self.cleaner, options)
        self.worker.log_signal.connect(self.append_log)
        self.worker.progress_signal.connect(self.update_progress)
        self.worker.finished_signal.connect(self.on_clean_finished)
        self.worker.start()
    
    def update_progress(self, value):
        """更新进度条"""
        self.progress_bar.setValue(value)
    
    def append_log(self, message):
        """添加日志"""
        self.log_text.append(message)
        # 滚动到底部
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def on_clean_finished(self, results):
        """清理完成回调"""
        self.append_log("=" * 50)
        self.append_log("✅ 所有任务执行完毕")
        self.append_log("=" * 50)
        
        # 统计结果
        success_count = sum(1 for _, success, _ in results if success)
        total_count = len(results)
        
        # 显示结果对话框
        result_msg = f"""
<b>📊 执行结果统计</b>

成功: <span style='color: #4ade80;'>{success_count}</span> / {total_count}

<b>详细结果：</b>
{chr(10).join(f"  {'✓' if success else '✗'} {CLEAN_ITEMS[key]['name']}: {msg}" for key, success, msg in results)}

<b>💡 建议：</b>
• 清理完成后建议重启计算机
• 首次启动游戏可能需要重新登录
• 如问题仍未解决，请联系 Riot 客服
"""
        
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("✅ 执行完成")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setText(result_msg)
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
        
        msg_box.exec()
        
        # 恢复按钮状态
        self.execute_btn.setEnabled(True)
        self.execute_btn.setText("🚀 开始执行清理")
        self.progress_bar.setVisible(False)


def main():
    """主入口"""
    # 设置高 DPI 支持
    os.environ['QT_AUTO_SCREEN_SCALE_FACTOR'] = '1'
    
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # 设置全局字体
    font = QFont('Microsoft YaHei', 10)
    app.setFont(font)
    
    window = ValorantResetTool()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
