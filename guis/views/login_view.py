from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                                QStackedWidget, QSpacerItem, QSizePolicy)
from qfluentwidgets import (LineEdit, PasswordLineEdit, PushButton, 
                            SubtitleLabel, CaptionLabel, HyperlinkButton,
                            InfoBar, InfoBarPosition, MessageBox)

from services.auth_service import AuthService


class LoginView(QWidget):
    login_success = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LoginView")
        self.setup_ui()
        self.load_remembered_credentials()
    
    def setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(50, 50, 50, 50)
        self.main_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.stacked_widget = QStackedWidget()
        self.login_page = self.create_login_page()
        self.register_page = self.create_register_page()
        
        self.stacked_widget.addWidget(self.login_page)
        self.stacked_widget.addWidget(self.register_page)
        
        self.main_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
        self.main_layout.addWidget(self.stacked_widget, 0, Qt.AlignmentFlag.AlignCenter)
        self.main_layout.addSpacerItem(QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding))
    
    def load_remembered_credentials(self):

        credentials = AuthService.get_remembered_credentials()
        if credentials:
            email, password = credentials
            if email and password:
                self.login_email.setText(email)
                self.login_password.setText(password)
    
    def create_login_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(15)
        layout.setContentsMargins(0, 0, 0, 0)
        
        title = SubtitleLabel("登录")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        layout.addSpacing(20)
        
        self.login_email = LineEdit()
        self.login_email.setPlaceholderText("邮箱")
        self.login_email.setFixedWidth(300)
        layout.addWidget(self.login_email)
        
        self.login_password = PasswordLineEdit()
        self.login_password.setPlaceholderText("密码")
        self.login_password.setFixedWidth(300)
        layout.addWidget(self.login_password)
        
        layout.addSpacing(10)
        
        self.login_btn = PushButton("登录")
        self.login_btn.setFixedWidth(300)
        self.login_btn.clicked.connect(self.on_login)
        layout.addWidget(self.login_btn)
        
        switch_layout = QHBoxLayout()
        switch_label = CaptionLabel("没有账号？")
        switch_btn = HyperlinkButton("", "立即注册")
        switch_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(1))
        switch_layout.addStretch()
        switch_layout.addWidget(switch_label)
        switch_layout.addWidget(switch_btn)
        switch_layout.addStretch()
        layout.addLayout(switch_layout)
        
        return page
    
    def create_register_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(15)
        layout.setContentsMargins(0, 0, 0, 0)
        
        title = SubtitleLabel("注册")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        layout.addSpacing(20)
        
        self.register_email = LineEdit()
        self.register_email.setPlaceholderText("邮箱")
        self.register_email.setFixedWidth(300)
        layout.addWidget(self.register_email)
        
        self.register_password = PasswordLineEdit()
        self.register_password.setPlaceholderText("密码 (6-20位)")
        self.register_password.setFixedWidth(300)
        layout.addWidget(self.register_password)
        
        self.register_confirm = PasswordLineEdit()
        self.register_confirm.setPlaceholderText("确认密码")
        self.register_confirm.setFixedWidth(300)
        layout.addWidget(self.register_confirm)
        
        layout.addSpacing(10)
        
        self.register_btn = PushButton("注册")
        self.register_btn.setFixedWidth(300)
        self.register_btn.clicked.connect(self.on_register)
        layout.addWidget(self.register_btn)
        
        switch_layout = QHBoxLayout()
        switch_label = CaptionLabel("已有账号？")
        switch_btn = HyperlinkButton("", "返回登录")
        switch_btn.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))
        switch_layout.addStretch()
        switch_layout.addWidget(switch_label)
        switch_layout.addWidget(switch_btn)
        switch_layout.addStretch()
        layout.addLayout(switch_layout)
        
        return page
    
    def on_login(self):

        
        email = self.login_email.text().strip()
        password = self.login_password.text()
        
        success, msg = AuthService.login(email, password)
        
        if success:
            InfoBar.success(
                title="成功",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            self.login_success.emit()
        else:
            InfoBar.error(
                title="错误",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
    
    def on_register(self):

        
        email = self.register_email.text().strip()
        password = self.register_password.text()
        confirm = self.register_confirm.text()
        
        success, msg = AuthService.register(email, password, confirm)
        
        if success:
            InfoBar.success(
                title="成功",
                content=msg + "，请登录",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            self.stacked_widget.setCurrentIndex(0)
            self.register_email.clear()
            self.register_password.clear()
            self.register_confirm.clear()
        else:
            InfoBar.error(
                title="错误",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )


class LoginDialog(MessageBox):
    """登录对话框"""
    login_success = Signal()
    
    def __init__(self, parent=None):
        super().__init__("登录", "", parent)
        
        self.email_input = LineEdit()
        self.email_input.setPlaceholderText("邮箱/账号")
        self.email_input.setFixedWidth(280)
        
        self.password_input = PasswordLineEdit()
        self.password_input.setPlaceholderText("密码")
        self.password_input.setFixedWidth(280)
        
        self.textLayout.addWidget(self.email_input)
        self.textLayout.addWidget(self.password_input)
        
        self.yesButton.setText("登录")
        self.cancelButton.setText("取消")
        
        self.load_remembered_credentials()
        
        self.yesButton.clicked.disconnect()
        self.yesButton.clicked.connect(self.on_login)
    
    def load_remembered_credentials(self):

        credentials = AuthService.get_remembered_credentials()
        if credentials:
            email, password = credentials
            if email and password:
                self.email_input.setText(email)
                self.password_input.setText(password)
    
    def on_login(self):

        
        email = self.email_input.text().strip()
        password = self.password_input.text()
        
        success, msg = AuthService.login(email, password)
        
        if success:
            InfoBar.success(
                title="成功",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self.parent()
            )
            self.login_success.emit()
            self.accept()
        else:
            InfoBar.error(
                title="错误",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )


class RegisterDialog(MessageBox):
    """注册对话框"""
    register_success = Signal()
    
    def __init__(self, parent=None):
        super().__init__("注册", "", parent)
        
        self.email_input = LineEdit()
        self.email_input.setPlaceholderText("邮箱")
        self.email_input.setFixedWidth(280)
        
        self.password_input = PasswordLineEdit()
        self.password_input.setPlaceholderText("密码 (6-20位)")
        self.password_input.setFixedWidth(280)
        
        self.confirm_input = PasswordLineEdit()
        self.confirm_input.setPlaceholderText("确认密码")
        self.confirm_input.setFixedWidth(280)
        
        self.textLayout.addWidget(self.email_input)
        self.textLayout.addWidget(self.password_input)
        self.textLayout.addWidget(self.confirm_input)
        
        self.yesButton.setText("注册")
        self.cancelButton.setText("取消")
        
        self.yesButton.clicked.disconnect()
        self.yesButton.clicked.connect(self.on_register)
    
    def on_register(self):

        
        email = self.email_input.text().strip()
        password = self.password_input.text()
        confirm = self.confirm_input.text()
        
        success, msg = AuthService.register(email, password, confirm)
        
        if success:
            login_success, login_msg = AuthService.login(email, password)
            if login_success:
                InfoBar.success(
                    title="成功",
                    content="注册成功，已自动登录",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=2000,
                    parent=self.parent()
                )
                self.register_success.emit()
                self.accept()
            else:
                InfoBar.success(
                    title="成功",
                    content=msg + "，请登录",
                    orient=Qt.Orientation.Horizontal,
                    isClosable=True,
                    position=InfoBarPosition.TOP,
                    duration=2000,
                    parent=self.parent()
                )
                self.accept()
        else:
            InfoBar.error(
                title="错误",
                content=msg,
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=3000,
                parent=self
            )
