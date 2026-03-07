import os
import shutil
import threading
from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                                QScrollArea, QFrame, QFileDialog)
from qfluentwidgets import (SubtitleLabel, BodyLabel, CaptionLabel, 
                            PushButton, ComboBox, SpinBox, SwitchButton,
                            CardWidget, LineEdit, PasswordLineEdit,
                            InfoBar, InfoBarPosition, MessageBox,
                            ExpandSettingCard, SettingCardGroup, IndeterminateProgressRing, ProgressBar)
from qfluentwidgets import FluentIcon as FIF

from services.auth_service import AuthService
from rag.vector_store import VectorStoreService
from utils.config_handler import load_agent_config, save_agent_api_keys, apply_runtime_api_env, get_api_key_policy_message


class SettingCard(CardWidget):
    def __init__(self, icon, title: str, content: str = None, parent=None):
        super().__init__(parent)
        self.setup_ui(icon, title, content)
    
    def setup_ui(self, icon, title: str, content: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(16)
        
        left_layout = QVBoxLayout()
        left_layout.setSpacing(2)
        
        self.title_label = BodyLabel(title)
        left_layout.addWidget(self.title_label)
        
        if content:
            self.content_label = CaptionLabel(content)
            self.content_label.setStyleSheet("color: #888888;")
            left_layout.addWidget(self.content_label)
        
        layout.addLayout(left_layout, 1)
        
        self.right_widget = QWidget()
        self.right_layout = QHBoxLayout(self.right_widget)
        self.right_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.right_widget)


class SettingsView(QWidget):
    theme_changed = Signal(str)
    font_changed = Signal(str, int)  # font_family, font_size
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsView")
        self.setup_ui()
    
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 20, 30, 20)
        content_layout.setSpacing(20)
        
        title = SubtitleLabel("设置")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        content_layout.addWidget(title)
        
        appearance_label = BodyLabel("外观")
        appearance_label.setStyleSheet("font-weight: bold; color: #666666;")
        content_layout.addWidget(appearance_label)
        
        theme_card = SettingCard(FIF.BRUSH, "主题模式", "选择应用程序的外观主题")
        self.theme_combo = ComboBox()
        self.theme_combo.addItems(["浅色", "深色"])
        self.theme_combo.setCurrentIndex(0)
        self.theme_combo.currentTextChanged.connect(self.on_theme_changed)
        theme_card.right_layout.addWidget(self.theme_combo)
        content_layout.addWidget(theme_card)
        
        # 字体系列
        font_family_card = SettingCard(FIF.FONT, "字体系列", "选择界面字体")
        self.font_combo = ComboBox()
        self.font_combo.addItems(["微软雅黑", "宋体", "黑体", "Arial", "Consolas", "Segoe UI"])
        self.font_combo.setCurrentIndex(0)
        self.font_combo.currentTextChanged.connect(self.on_font_changed)
        font_family_card.right_layout.addWidget(self.font_combo)
        content_layout.addWidget(font_family_card)
        
        # 字体大小
        font_size_card = SettingCard(FIF.FONT_SIZE, "字体大小", "调整界面字体大小")
        self.font_spin = SpinBox()
        self.font_spin.setRange(10, 24)
        self.font_spin.setValue(14)
        self.font_spin.valueChanged.connect(self.on_font_changed)
        font_size_card.right_layout.addWidget(self.font_spin)
        content_layout.addWidget(font_size_card)
        
        account_label = BodyLabel("账户")
        account_label.setStyleSheet("font-weight: bold; color: #666666;")
        content_layout.addWidget(account_label)
        
        password_card = SettingCard(FIF.FINGERPRINT, "修改密码", "更改您的账户密码")
        self.change_pwd_btn = PushButton("修改")
        self.change_pwd_btn.clicked.connect(self.show_change_password_dialog)
        password_card.right_layout.addWidget(self.change_pwd_btn)
        content_layout.addWidget(password_card)
        
        login_label = BodyLabel("登录")
        login_label.setStyleSheet("font-weight: bold; color: #666666;")
        content_layout.addWidget(login_label)
        
        remember_card = SettingCard(FIF.SAVE, "记住密码", "下次登录时自动填充密码")
        self.remember_switch = SwitchButton()
        self.remember_switch.setChecked(True)
        remember_card.right_layout.addWidget(self.remember_switch)
        content_layout.addWidget(remember_card)
        
        content_layout.addStretch()
        
        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)
    
    def on_theme_changed(self, text: str):
        theme = 'dark' if text == '深色' else 'light'
        self.theme_changed.emit(theme)
    
    def on_font_changed(self):
        font_family = self.font_combo.currentText()
        font_size = self.font_spin.value()
        self.font_changed.emit(font_family, font_size)
    
    def show_change_password_dialog(self):

        
        if AuthService.is_admin():
            InfoBar.warning(
                title="\u63d0\u793a",
                content="\u7ba1\u7406\u5458\u5bc6\u7801\u4e0d\u53ef\u4fee\u6539",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
            return
        
        dialog = ChangePasswordDialog(self)
        dialog.exec()


class CustomProgressDialog(MessageBox):
    """自定义进度对话框，带有进度条"""
    def __init__(self, title, content, parent=None):
        super().__init__(title, content, parent)
        self.progressBar = ProgressBar(self)
        self.progressBar.setFixedWidth(200)
        
        # 将进度条添加到视图布局中（在标题和内容下方）
        self.textLayout.addWidget(self.progressBar, 0, Qt.AlignCenter)
        
        # 隐藏默认按钮
        self.yesButton.hide()
        self.cancelButton.hide()
        self.buttonGroup.hide()
        
    def set_message(self, msg):
        self.contentLabel.setText(msg)

    def set_progress(self, current, total):
        if total > 0:
            self.progressBar.setMaximum(total)
            self.progressBar.setValue(current)
        else:
            self.progressBar.setMaximum(0)
            self.progressBar.setMinimum(0)


class KBImportWorker(QThread):
    finished = Signal()
    error = Signal(str)
    progress = Signal(int, int, str)  # current, total, message
    
    def __init__(self, folder_path, dest_dir):
        super().__init__()
        self.folder_path = folder_path
        self.dest_dir = dest_dir
        
    def run(self):
        try:
            supported_exts = ('.txt', '.csv', '.md', '.json')
            if not os.path.exists(self.folder_path):
                self.error.emit("文件夹不存在")
                return
                
            files = [f for f in os.listdir(self.folder_path) if f.lower().endswith(supported_exts) and os.path.isfile(os.path.join(self.folder_path, f))]
            total_files = len(files)
            
            if total_files == 0:
                self.error.emit("未找到支持的文件")
                return

            # Phase 1: Copy files
            for i, filename in enumerate(files):
                src_path = os.path.join(self.folder_path, filename)
                dest_path = os.path.join(self.dest_dir, filename)
                
                self.progress.emit(i, total_files, f"正在复制文件: {filename}")
                shutil.copy(src_path, dest_path)
            
            self.progress.emit(total_files, total_files, f"文件复制完成，开始更新索引...")
            
            # Phase 2: Update Vector Store
            vs = VectorStoreService()
            
            def report_progress(current, total, msg):
                self.progress.emit(current, total, f"正在建立索引: {msg}")
            
            vs.load_document(rebuild=True, progress_callback=report_progress)
            self.finished.emit()
            
        except Exception as e:
            self.error.emit(str(e))


class KBUpdateWorker(QThread):
    finished = Signal()
    error = Signal(str)
    progress = Signal(int, int, str)  # current, total, message
    
    def __init__(self, rebuild=True):
        super().__init__()
        self.rebuild = rebuild
        
    def run(self):
        try:
            vs = VectorStoreService()
            # 传递回调函数
            vs.load_document(rebuild=self.rebuild, progress_callback=self.report_progress)
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))
            
    def report_progress(self, current, total, message):
        self.progress.emit(current, total, message)


class AdminSettingsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("AdminSettingsView")
        self.setup_ui()
        self.load_api_config_values()
    
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 20, 30, 20)
        content_layout.setSpacing(20)
        
        title = SubtitleLabel("\u7ba1\u7406\u8bbe\u7f6e")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        content_layout.addWidget(title)
        
        kb_label = BodyLabel("\u77e5\u8bc6\u5e93\u7ba1\u7406")
        kb_label.setStyleSheet("font-weight: bold; color: #666666;")
        content_layout.addWidget(kb_label)
        
        kb_card = SettingCard(FIF.DOCUMENT, "知识库文件", "管理RAG知识库文件")
        self.kb_btn = PushButton("打开目录")
        self.kb_btn.clicked.connect(self.open_kb_folder)
        kb_card.right_layout.addWidget(self.kb_btn)
        content_layout.addWidget(kb_card)
                
        import_folder_card = SettingCard(FIF.FOLDER_ADD, "导入知识库文件夹", "导入包含多个知识库文件的文件夹")
        self.import_folder_btn = PushButton("选择文件夹")
        self.import_folder_btn.clicked.connect(self.import_kb_folder)
        import_folder_card.right_layout.addWidget(self.import_folder_btn)
        content_layout.addWidget(import_folder_card)
                
        import_card = SettingCard(FIF.ADD, "导入单个文件", "导入单个知识库文件")
        self.import_btn = PushButton("选择文件")
        self.import_btn.clicked.connect(self.import_kb_file)
        import_card.right_layout.addWidget(self.import_btn)
        content_layout.addWidget(import_card)
        
        prompt_label = BodyLabel("\u63d0\u793a\u8bcd\u7ba1\u7406")
        prompt_label.setStyleSheet("font-weight: bold; color: #666666;")
        content_layout.addWidget(prompt_label)
        
        prompt_card = SettingCard(FIF.EDIT, "\u63d0\u793a\u8bcd\u6587\u4ef6", "\u7ba1\u7406\u7cfb\u7edf\u63d0\u793a\u8bcd\u6587\u4ef6")
        self.prompt_btn = PushButton("\u6253\u5f00\u76ee\u5f55")
        self.prompt_btn.clicked.connect(self.open_prompt_folder)
        prompt_card.right_layout.addWidget(self.prompt_btn)
        content_layout.addWidget(prompt_card)
        
        api_label = BodyLabel("API\u914d\u7f6e")
        api_label.setStyleSheet("font-weight: bold; color: #666666;")
        content_layout.addWidget(api_label)

        self.api_rule_label = CaptionLabel(get_api_key_policy_message())
        self.api_rule_label.setWordWrap(True)
        self.api_rule_label.setStyleSheet("color: #b55a00;")
        content_layout.addWidget(self.api_rule_label)
        
        model_api_card = SettingCard(FIF.DEVELOPER_TOOLS, "大模型 API Key", "明文优先，留空则使用环境变量")
        self.model_api_input = PasswordLineEdit()
        self.model_api_input.setPlaceholderText("请输入 DashScope API Key")
        self.model_api_input.setClearButtonEnabled(True)
        self.model_api_input.setFixedWidth(320)
        model_api_card.right_layout.addWidget(self.model_api_input)
        content_layout.addWidget(model_api_card)

        amap_api_card = SettingCard(FIF.DOCUMENT, "高德 API Key", "明文优先，留空则使用环境变量")
        self.amap_api_input = PasswordLineEdit()
        self.amap_api_input.setPlaceholderText("请输入高德 API Key")
        self.amap_api_input.setClearButtonEnabled(True)
        self.amap_api_input.setFixedWidth(320)
        amap_api_card.right_layout.addWidget(self.amap_api_input)
        content_layout.addWidget(amap_api_card)

        api_save_card = SettingCard(FIF.SAVE, "保存 API 配置", "保存到 config/agent.yml")
        self.save_api_btn = PushButton("保存")
        self.save_api_btn.clicked.connect(self.save_api_config)
        api_save_card.right_layout.addWidget(self.save_api_btn)
        content_layout.addWidget(api_save_card)
        
        content_layout.addStretch()
        
        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)

    def load_api_config_values(self):
        config = load_agent_config()
        self.model_api_input.setText(str(config.get("dashscope_api_key", "") or ""))
        self.amap_api_input.setText(str(config.get("amap_api_key", "") or ""))

    def save_api_config(self):
        try:
            amap_plaintext = self.amap_api_input.text().strip()
            dashscope_plaintext = self.model_api_input.text().strip()
            save_agent_api_keys(
                amap_api_key=amap_plaintext,
                dashscope_api_key=dashscope_plaintext,
            )
            apply_runtime_api_env()
            missing_env_keys = []
            if not dashscope_plaintext and not (os.getenv("DASHSCOPE_API_KEY") or os.getenv("dashscope_api_key")):
                missing_env_keys.append("大模型 API Key")
            if not amap_plaintext and not (os.getenv("AMAP_API_KEY") or os.getenv("amap_api_key")):
                missing_env_keys.append("高德 API Key")
            if missing_env_keys:
                InfoBar.warning(
                    title="已保存，需补充配置",
                    content=f"未检测到 {', '.join(missing_env_keys)}。{get_api_key_policy_message()}",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=6000,
                    parent=self
                )
            else:
                InfoBar.success(
                    title="成功",
                    content=f"API 配置已保存。{get_api_key_policy_message()}",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=4000,
                    parent=self
                )
        except Exception as e:
            InfoBar.error(
                title="错误",
                content=f"保存 API 配置失败: {str(e)}",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def get_project_root(self) -> str:
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    
    def open_kb_folder(self):
        path = os.path.join(self.get_project_root(), "data")
        if os.path.exists(path):
            os.startfile(path)
        else:
            InfoBar.error(
                title="\u9519\u8bef",
                content="\u77e5\u8bc6\u5e93\u76ee\u5f55\u4e0d\u5b58\u5728",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def import_kb_folder(self):
        folder_path = QFileDialog.getExistingDirectory(
            self, "选择知识库文件夹", ""
        )
        if folder_path:
            dest_dir = os.path.join(self.get_project_root(), "data")
            if not os.path.exists(dest_dir):
                os.makedirs(dest_dir)
            
            self.loading_dialog = CustomProgressDialog("正在导入知识库", "准备导入...", self)
            self.loading_dialog.show()
            
            self.kb_worker = KBImportWorker(folder_path, dest_dir)
            self.kb_worker.finished.connect(self.on_kb_update_finished)
            self.kb_worker.error.connect(self.on_kb_update_error)
            self.kb_worker.progress.connect(self.on_kb_update_progress)
            self.kb_worker.start()
    
    def import_kb_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "\u9009\u62e9\u77e5\u8bc6\u5e93\u6587\u4ef6", "", 
            "\u6587\u672c\u6587\u4ef6 (*.txt);;CSV\u6587\u4ef6 (*.csv);;All Files (*)"
        )
        if file_path:
            try:
                dest_dir = os.path.join(self.get_project_root(), "data")
                if not os.path.exists(dest_dir):
                    os.makedirs(dest_dir)
                
                dest_path = os.path.join(dest_dir, os.path.basename(file_path))
                shutil.copy(file_path, dest_path)
                
                InfoBar.success(
                    title="\u6210\u529f",
                    content=f"\u6587\u4ef6\u5df2\u5bfc\u5165\u5230 {dest_path}",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
                
                # 更新向量库
                self.start_kb_update(f"文件已导入到 {dest_path}，正在更新知识库...")
            except Exception as e:
                InfoBar.error(
                    title="\u9519\u8bef",
                    content=f"\u5bfc\u5165\u5931\u8d25: {str(e)}",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=3000,
                    parent=self
                )
    
    def start_kb_update(self, msg: str):
        self.loading_dialog = CustomProgressDialog("正在更新知识库", msg, self)
        self.loading_dialog.show()
        
        self.kb_worker = KBUpdateWorker(rebuild=True)
        self.kb_worker.finished.connect(self.on_kb_update_finished)
        self.kb_worker.error.connect(self.on_kb_update_error)
        self.kb_worker.progress.connect(self.on_kb_update_progress)
        self.kb_worker.start()

    def on_kb_update_progress(self, current, total, message):
        if hasattr(self, 'loading_dialog') and self.loading_dialog.isVisible():
            if total > 0:
                self.loading_dialog.set_message(f"{message} ({current}/{total})")
                self.loading_dialog.set_progress(current, total)
            else:
                self.loading_dialog.set_message(message)
                self.loading_dialog.set_progress(0, 0)
        
    def on_kb_update_finished(self):
        if hasattr(self, 'loading_dialog'):
            self.loading_dialog.close()
            
        InfoBar.success(
            title="更新完成",
            content="知识库向量索引已更新",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=3000,
            parent=self
        )
        
    def on_kb_update_error(self, error_msg: str):
        if hasattr(self, 'loading_dialog'):
            self.loading_dialog.close()
            
        InfoBar.error(
            title="更新失败",
            content=f"向量库更新失败: {error_msg}",
            orient=Qt.Orientation.Horizontal,
            isClosable=True,
            position=InfoBarPosition.TOP,
            duration=5000,
            parent=self
        )

    def open_prompt_folder(self):
        path = os.path.join(self.get_project_root(), "prompts")
        if os.path.exists(path):
            os.startfile(path)
        else:
            InfoBar.error(
                title="\u9519\u8bef",
                content="\u63d0\u793a\u8bcd\u76ee\u5f55\u4e0d\u5b58\u5728",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def open_config_folder(self):
        path = os.path.join(self.get_project_root(), "config")
        if os.path.exists(path):
            os.startfile(path)
        else:
            InfoBar.error(
                title="\u9519\u8bef",
                content="\u914d\u7f6e\u76ee\u5f55\u4e0d\u5b58\u5728",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )


class ChangePasswordDialog(MessageBox):
    def __init__(self, parent=None):
        super().__init__("\u4fee\u6539\u5bc6\u7801", "", parent)
        
        self.old_pwd = PasswordLineEdit()
        self.old_pwd.setPlaceholderText("\u539f\u5bc6\u7801")
        
        self.new_pwd = PasswordLineEdit()
        self.new_pwd.setPlaceholderText("\u65b0\u5bc6\u7801 (6-20\u4f4d)")
        
        self.confirm_pwd = PasswordLineEdit()
        self.confirm_pwd.setPlaceholderText("\u786e\u8ba4\u65b0\u5bc6\u7801")
        
        self.textLayout.addWidget(self.old_pwd)
        self.textLayout.addWidget(self.new_pwd)
        self.textLayout.addWidget(self.confirm_pwd)
        
        self.yesButton.setText("\u786e\u8ba4")
        self.cancelButton.setText("\u53d6\u6d88")
        
        self.yesButton.clicked.disconnect()
        self.yesButton.clicked.connect(self.on_confirm)
    
    def on_confirm(self):
        old_pwd = self.old_pwd.text()
        new_pwd = self.new_pwd.text()
        confirm_pwd = self.confirm_pwd.text()
        
        success, msg = AuthService.change_password(old_pwd, new_pwd, confirm_pwd)
        
        if success:
            InfoBar.success(
                title="\u6210\u529f",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self.parent()
            )
            self.accept()
        else:
            InfoBar.error(
                title="\u9519\u8bef",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
