import os
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication
from qfluentwidgets import (NavigationItemPosition, FluentWindow, 
                            MessageBox, InfoBar, InfoBarPosition,
                            RoundMenu, Action, MenuAnimationType,
                            setTheme, Theme)
from qfluentwidgets import FluentIcon as FIF

from services.chat_service import ChatService

from services.auth_service import AuthService
from views.login_view import LoginView, RegisterDialog, LoginDialog
from views.chat_view import ChatView
from views.history_view import HistoryView
from views.settings_view import SettingsView, AdminSettingsView


class MainWindow(FluentWindow):
    def __init__(self):
        super().__init__()
        self.is_logged_in = False
        self.settings_view = None
        self.admin_settings_view = None
        self.current_theme = 'light'
        self.current_font_family = '微软雅黑'
        self.current_font_size = 14
        self.init_window()
        self.init_views()
        self.setup_navigation()
        self.navigationInterface.setVisible(True)
        self.apply_theme('light')  # 初始化主题
    
    def init_window(self):
        self.resize(1000, 700)
        self.setWindowTitle("智能AI水利专家")
        self.setWindowIcon(FIF.PEOPLE.icon())
        
        desktop = QApplication.screens()[0].availableGeometry()
        w, h = desktop.width(), desktop.height()
        self.move(w // 2 - self.width() // 2, h // 2 - self.height() // 2)
    
    def init_views(self):
        self.login_view = LoginView(self)
        self.login_view.login_success.connect(self.on_login_success)
        
        self.chat_view = ChatView(self)
        self.chat_view.conversation_updated.connect(self.on_conversation_updated)
        
        self.history_view = HistoryView(self)
        self.history_view.conversation_selected.connect(self.on_conversation_selected)
        self.history_view.conversation_deleted.connect(self.on_conversation_deleted)
        self.history_view.conversations_cleared.connect(self.on_conversations_cleared)
        self.history_view.new_chat_clicked.connect(self.on_new_chat)
    
    def on_login_success(self):
        self.is_logged_in = True
        
        # 更新头像显示
        self.update_user_card()
        
        # 创建新对话
        ChatService.create_new_conversation()
        self.history_view.refresh_list()
        
        # 切换到聊天界面
        self.switchTo(self.chat_view)
        
        # 如果是管理员，添加管理设置
        if AuthService.is_admin() and not self.admin_settings_view:
            self.admin_settings_view = AdminSettingsView(self)
            self.addSubInterface(self.admin_settings_view, FIF.DEVELOPER_TOOLS, '管理', NavigationItemPosition.BOTTOM)
    
    def setup_navigation(self):
        # 默认头像路径
        default_avatar = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "gui", "gui_templates", "navigation_user_card", "resource", "shoko.png"
        )
        
        # 头像（未登录状态）- 保存引用
        self.user_card = self.navigationInterface.addUserCard(
            routeKey='userCard',
            avatar=default_avatar,
            title='未登录',
            subtitle='点击登录',
            onClick=self.show_user_menu,
            position=NavigationItemPosition.TOP,
            aboveMenuButton=False
        )
        
        # 新建对话
        self.navigationInterface.addItem(
            routeKey='new_chat',
            icon=FIF.ADD,
            text='新建对话',
            onClick=self.on_new_chat,
            selectable=False,
            tooltip='新建对话',
            position=NavigationItemPosition.TOP
        )
        
        # 对话
        self.addSubInterface(self.chat_view, FIF.CHAT, '对话', NavigationItemPosition.TOP)
        
        # 历史记录
        self.addSubInterface(self.history_view, FIF.HISTORY, '历史记录', NavigationItemPosition.TOP)
        
        # 设置
        self.settings_view = SettingsView(self)
        self.settings_view.theme_changed.connect(self.on_theme_changed)
        self.settings_view.font_changed.connect(self.on_font_changed)
        self.addSubInterface(self.settings_view, FIF.SETTING, '设置', NavigationItemPosition.BOTTOM)
    
    def update_user_card(self):
        """更新头像卡片显示"""
        user = AuthService.get_current_user()
        
        if hasattr(self, 'user_card') and self.user_card:
            if user:
                nickname = user.get('nickname', '用户')
                email = user.get('email', '')
                is_admin = user.get('is_admin', 0)
                
                if is_admin:
                    self.user_card.setTitle(f"{nickname} [管理员]")
                else:
                    self.user_card.setTitle(nickname)
                self.user_card.setSubtitle(email)
            else:
                self.user_card.setTitle('未登录')
                self.user_card.setSubtitle('点击登录')
    
    def on_theme_changed(self, theme: str):
        self.current_theme = theme
        self.apply_theme(theme)
    
    def apply_theme(self, theme: str):
        """应用主题到整个窗口"""
        if theme == 'dark':
            setTheme(Theme.DARK)
            # 深色主题样式
            self.setStyleSheet("""
                QWidget {
                    background-color: #202020;
                    color: #ffffff;
                }
            """)
            # 更新聊天区域背景
            if hasattr(self, 'chat_view') and self.chat_view:
                self.chat_view.apply_theme(theme)
                self.chat_view.scroll_area.setStyleSheet("QScrollArea { background-color: #202020; border: none; }")
                self.chat_view.chat_container.setStyleSheet("background-color: #202020;")
        else:
            setTheme(Theme.LIGHT)
            # 浅色主题样式
            self.setStyleSheet("""
                QWidget {
                    background-color: #ffffff;
                    color: #000000;
                }
            """)
            # 更新聊天区域背景
            if hasattr(self, 'chat_view') and self.chat_view:
                self.chat_view.apply_theme(theme)
                self.chat_view.scroll_area.setStyleSheet("QScrollArea { background-color: white; border: none; }")
                self.chat_view.chat_container.setStyleSheet("background-color: white;")
    
    def on_font_changed(self, font_family: str, font_size: int):
        self.current_font_family = font_family
        self.current_font_size = font_size
        self.apply_font(font_family, font_size)
    
    def apply_font(self, font_family: str, font_size: int):
        """应用字体到整个应用"""
        font = QFont(font_family, font_size)
        QApplication.instance().setFont(font)
        
        # 强制更新所有子控件的字体
        for widget in QApplication.instance().allWidgets():
            widget.setFont(font)
            widget.update()
        
        # 更新聊天界面的字体
        if hasattr(self, 'chat_view') and self.chat_view:
            for i in range(self.chat_view.chat_layout.count()):
                item = self.chat_view.chat_layout.itemAt(i)
                if item and item.widget():
                    widget = item.widget()
                    if hasattr(widget, 'apply_font'):
                        widget.apply_font(font_family, font_size)
                        
                        # 如果气泡有思考卡片，也更新它的字体
                        if hasattr(widget, 'thinking_card') and widget.thinking_card:
                            widget.thinking_card.apply_font(font_family, font_size)
    
    def show_user_menu(self):
        menu = RoundMenu(parent=self)
        
        user = AuthService.get_current_user()
        if user:
            # 已登录状态
            is_admin = user.get('is_admin', 0)
            role_text = "管理员" if is_admin else "普通用户"
            
            info_action = Action(FIF.PEOPLE, f"{user.get('nickname', '未设置')} ({role_text})")
            info_action.setEnabled(False)
            menu.addAction(info_action)
            
            email_action = Action(FIF.MAIL, f"{user.get('email', '')}")
            email_action.setEnabled(False)
            menu.addAction(email_action)
            
            menu.addSeparator()
            
            logout_action = Action(FIF.POWER_BUTTON, "退出登录")
            logout_action.triggered.connect(self.on_logout)
            menu.addAction(logout_action)
        else:
            # 未登录状态
            login_action = Action(FIF.PEOPLE, "登录")
            login_action.triggered.connect(self.show_login_dialog)
            menu.addAction(login_action)
            
            register_action = Action(FIF.ADD, "注册")
            register_action.triggered.connect(self.show_register_dialog)
            menu.addAction(register_action)
        
        menu.exec(self.cursor().pos(), aniType=MenuAnimationType.DROP_DOWN)
    
    def show_login_dialog(self):
        """显示登录对话框"""

        dialog = LoginDialog(self)
        dialog.login_success.connect(self.on_login_success)
        dialog.exec()
    
    def show_register_dialog(self):
        """显示注册对话框"""

        dialog = RegisterDialog(self)
        dialog.register_success.connect(self.on_login_success)
        dialog.exec()
    
    def on_new_chat(self):
        if not self.is_logged_in:
            InfoBar.warning(
                title="提示",
                content="请先登录",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
            return
        
        self.chat_view.new_conversation()
        self.switchTo(self.chat_view)
        self.history_view.refresh_list()
    
    def on_conversation_selected(self, conversation_id: int):
        self.chat_view.load_conversation(conversation_id)
        self.switchTo(self.chat_view)
    
    def on_conversation_deleted(self, conversation_id: int):
        current_id = ChatService.get_current_conversation_id()
        if current_id == conversation_id:
            self.chat_view.clear_chat()
            ChatService.create_new_conversation()
    
    def on_conversation_updated(self):
        self.history_view.refresh_list()

    def on_conversations_cleared(self):
        self.chat_view.clear_chat()
        if self.is_logged_in:
            ChatService.create_new_conversation()
        self.switchTo(self.chat_view)
    
    def on_logout(self):
        msg_box = MessageBox(
            "退出登录",
            "确定要退出登录吗？",
            self
        )
        if msg_box.exec():
            AuthService.logout()
            ChatService.clear_current_conversation()
            
            # 清理聊天界面
            self.chat_view.clear_chat()
            
            # 清理历史记录
            self.history_view.refresh_list()
            
            # 移除管理员设置界面（如果有）
            if self.admin_settings_view:
                self.navigationInterface.removeWidget(self.admin_settings_view.objectName())
                self.stackedWidget.removeWidget(self.admin_settings_view)
                self.admin_settings_view = None
            
            # 更新头像为未登录状态
            self.update_user_card()
            
            self.is_logged_in = False
            
            InfoBar.success(
                title="已退出",
                content="您已成功退出登录",
                orient=Qt.Orientation.Horizontal,
                isClosable=True,
                position=InfoBarPosition.TOP,
                duration=2000,
                parent=self
            )
