from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                QSizePolicy, QFrame, QApplication, QTextBrowser)
from PySide6.QtGui import QFont, QClipboard
from qfluentwidgets import CardWidget, ToolButton, CaptionLabel, Action, RoundMenu, InfoBar, InfoBarPosition
from qfluentwidgets import FluentIcon as FIF


class ThinkingCard(CardWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.is_expanded = False
        self.thinking_content = ""
        self.current_theme = 'light'
        self.current_font_family = '微软雅黑'
        self.current_font_size = 10
        self.setup_ui()
    
    def setup_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(12, 8, 12, 8)
        self.main_layout.setSpacing(8)
        
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)
        
        self.icon_label = QLabel("✨")
        self.icon_label.setStyleSheet("font-size: 14px;")
        header_layout.addWidget(self.icon_label)
        
        self.title_label = CaptionLabel("深度思考中...")
        self.title_label.setStyleSheet("color: #666666; font-weight: bold;")
        header_layout.addWidget(self.title_label)
        
        header_layout.addStretch()
        
        self.toggle_btn = ToolButton(FIF.DOWN)
        self.toggle_btn.setFixedSize(24, 24)
        self.toggle_btn.clicked.connect(self.toggle_expand)
        self.toggle_btn.setVisible(False)
        header_layout.addWidget(self.toggle_btn)
        
        self.main_layout.addLayout(header_layout)
        
        self.content_label = QLabel()
        self.content_label.setWordWrap(True)
        self.content_label.setStyleSheet("color: #888888; font-size: 12px;")
        self.content_label.setVisible(False)
        self.content_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.main_layout.addWidget(self.content_label)
        
        self.setStyleSheet("""
            CardWidget {
                background-color: #f8f9fa;
                border: 1px solid #e9ecef;
                border-radius: 8px;
            }
        """)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def apply_theme(self, theme: str):
        """应用主题到思考卡片"""
        self.current_theme = theme
        if theme == 'dark':
            self.setStyleSheet("""
                CardWidget {
                    background-color: #3d3d3d;
                    border: 1px solid #555555;
                    border-radius: 8px;
                }
            """)
            self.title_label.setStyleSheet("color: #cccccc; font-weight: bold;")
            self.content_label.setStyleSheet("color: #aaaaaa; font-size: 12px;")
            self.icon_label.setStyleSheet("color: #ffffff; font-size: 14px;")
        else:
            self.setStyleSheet("""
                CardWidget {
                    background-color: #f8f9fa;
                    border: 1px solid #e9ecef;
                    border-radius: 8px;
                }
            """)
            self.title_label.setStyleSheet("color: #666666; font-weight: bold;")
            self.content_label.setStyleSheet("color: #888888; font-size: 12px;")
            self.icon_label.setStyleSheet("color: #000000; font-size: 14px;")
    
    def apply_font(self, font_family: str, font_size: int):
        """应用字体到思考卡片"""
        self.current_font_family = font_family
        self.current_font_size = font_size
        
        title_font = QFont(font_family, font_size)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        
        content_font = QFont(font_family, font_size - 2)
        self.content_label.setFont(content_font)
        
        icon_font = QFont(font_family, font_size + 4)
        self.icon_label.setFont(icon_font)
    
    def set_thinking_content(self, content: str):
        self.thinking_content = content
        self.content_label.setText(content)
        if not self.content_label.isVisible() and content:
             self.content_label.setVisible(True)
             self.is_expanded = True
             self.title_label.setText("正在深度思考...")
             self.toggle_btn.setIcon(FIF.UP)
             self.toggle_btn.setVisible(True) # Ensure toggle btn is visible when content exists
             # 确保卡片本身是可见的
             self.show()
        # 更新布局
        if hasattr(self.parent(), 'adjust_height'):
             self.parent().adjust_height()
        elif self.parent() and self.parent().parent() and hasattr(self.parent().parent(), 'adjust_height'):
             self.parent().parent().adjust_height()
    
    def append_thinking_content(self, text: str):
        self.thinking_content += text
        self.content_label.setText(self.thinking_content)
        if not self.content_label.isVisible() and self.thinking_content:
             self.content_label.setVisible(True)
             self.is_expanded = True
             self.title_label.setText("正在深度思考...")
             self.toggle_btn.setIcon(FIF.UP)
             self.toggle_btn.setVisible(True) # Ensure toggle btn is visible when content exists
             # 确保卡片本身是可见的
             self.show()
        # 更新布局
        if hasattr(self.parent(), 'adjust_height'):
             self.parent().adjust_height()
        elif self.parent() and self.parent().parent() and hasattr(self.parent().parent(), 'adjust_height'):
             self.parent().parent().adjust_height()
    
    def set_completed(self):
        self.title_label.setText("深度思考已完成")
        self.toggle_btn.setVisible(True)
        # 思考完成后，自动折叠（隐藏内容）
        self.is_expanded = False
        self.content_label.setVisible(False)
        self.toggle_btn.setIcon(FIF.DOWN)
        # 确保UI刷新
        self.update()
        # 更新布局
        if hasattr(self.parent(), 'adjust_height'):
             self.parent().adjust_height()
        elif self.parent() and self.parent().parent() and hasattr(self.parent().parent(), 'adjust_height'):
             self.parent().parent().adjust_height()
    
    def toggle_expand(self):
        self.is_expanded = not self.is_expanded
        self.content_label.setVisible(self.is_expanded)
        if self.is_expanded:
            self.toggle_btn.setIcon(FIF.UP)
        else:
            self.toggle_btn.setIcon(FIF.DOWN)
        
        # 触发布局更新，确保父容器能感知到大小变化
        self.updateGeometry()
        
        # 更新布局
        if hasattr(self.parent(), 'adjust_height'):
             self.parent().adjust_height()
        elif self.parent() and self.parent().parent() and hasattr(self.parent().parent(), 'adjust_height'):
             self.parent().parent().adjust_height()
    
    def mouseReleaseEvent(self, event):
        if self.toggle_btn.isVisible():
            self.toggle_expand()
        super().mouseReleaseEvent(event)


class ChatBubble(QWidget):
    def __init__(self, content: str, role: str, parent=None):
        super().__init__(parent)
        self.content = content
        self.role = role
        self.is_user_message = str(role).lower() in ("user", "human", "admin", "manager")
        self.thinking_card = None
        self.current_theme = 'light'
        self.current_font_family = '微软雅黑'
        self.current_font_size = 10
        self.setup_ui()
    
    def setup_ui(self):
        # Ensure ChatBubble takes full width to allow internal layout to align bubble correctly
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 5, 10, 5)
        
        self.bubble = QFrame()
        self.bubble.setObjectName("chatBubble")
        bubble_layout = QVBoxLayout(self.bubble)
        bubble_layout.setContentsMargins(14, 10, 14, 10)
        bubble_layout.setSpacing(8)
        
        # Use QTextBrowser for Markdown rendering
        self.content_view = QTextBrowser()
        self.content_view.setOpenExternalLinks(True)
        self.content_view.setFrameShape(QFrame.Shape.NoFrame)
        # Set transparent background to blend with bubble
        self.content_view.setStyleSheet("background-color: transparent; border: none;")
        self.content_view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content_view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.content_view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.content_view.setMarkdown(self.content)
        
        # Adjust height based on content - Initial set
        # We need to ensure the widget has a proper size hint or update geometry
        self.content_view.document().contentsChanged.connect(self.adjust_height)
        
        font = QFont()
        font.setPointSize(10)
        self.content_view.setFont(font)
        
        bubble_layout.addWidget(self.content_view)
        
        # Action Bar (Initial hidden)
        self.action_bar = QWidget()
        action_layout = QHBoxLayout(self.action_bar)
        action_layout.setContentsMargins(0, 5, 0, 0)
        action_layout.setSpacing(5)
        
        # Copy Button
        self.copy_btn = ToolButton(FIF.COPY)
        self.copy_btn.setFixedSize(28, 28)
        self.copy_btn.setToolTip("复制")
        self.copy_btn.clicked.connect(self.copy_content)
        action_layout.addWidget(self.copy_btn)
        
        if not self.is_user_message:
            # Markdown Copy
            self.md_copy_btn = ToolButton(FIF.CODE)
            self.md_copy_btn.setFixedSize(28, 28)
            self.md_copy_btn.setToolTip("复制 Markdown")
            self.md_copy_btn.clicked.connect(self.copy_markdown)
            action_layout.addWidget(self.md_copy_btn)
            
            # Like
            self.like_btn = ToolButton(FIF.ACCEPT)
            self.like_btn.setFixedSize(28, 28)
            self.like_btn.setToolTip("点赞")
            self.like_btn.clicked.connect(self.on_like)
            action_layout.addWidget(self.like_btn)
            
            # Dislike
            self.dislike_btn = ToolButton(FIF.BASKETBALL)
            self.dislike_btn.setFixedSize(28, 28)
            self.dislike_btn.setToolTip("点踩")
            self.dislike_btn.clicked.connect(self.on_dislike)
            action_layout.addWidget(self.dislike_btn)
        
        # Delete Button (for both)
        self.delete_btn = ToolButton(FIF.DELETE)
        self.delete_btn.setFixedSize(28, 28)
        self.delete_btn.setToolTip("删除")
        self.delete_btn.clicked.connect(self.delete_message)
        action_layout.addWidget(self.delete_btn)
        
        action_layout.addStretch()
        self.action_bar.setVisible(True)
        bubble_layout.addWidget(self.action_bar)

        if self.is_user_message:
            main_layout.addStretch(1)  # Push to right
            main_layout.addWidget(self.bubble, 0, Qt.AlignmentFlag.AlignRight)
            self.bubble.setMaximumWidth(600)
        else:
            main_layout.addWidget(self.bubble, 0, Qt.AlignmentFlag.AlignLeft)
            main_layout.addStretch(1) # Push to left
            self.bubble.setMaximumWidth(700)
        
        self.apply_theme(self.current_theme)
    
    def apply_theme(self, theme: str):
        """应用主题到聊天气泡"""
        self.current_theme = theme
        if self.is_user_message:
            if theme == 'dark':
                self.bubble.setStyleSheet("""
                    QFrame#chatBubble {
                        background-color: #005a9e;
                        border-radius: 12px;
                    }
                    QFrame#chatBubble QLabel, QFrame#chatBubble QTextBrowser {
                        color: white;
                        background-color: transparent;
                    }
                """)
            else:
                self.bubble.setStyleSheet("""
                    QFrame#chatBubble {
                        background-color: #0078d4;
                        border-radius: 12px;
                    }
                    QFrame#chatBubble QLabel, QFrame#chatBubble QTextBrowser {
                        color: white;
                        background-color: transparent;
                    }
                """)
        else:
            if theme == 'dark':
                self.bubble.setStyleSheet("""
                    QFrame#chatBubble {
                        background-color: #3d3d3d;
                        border-radius: 12px;
                        border: 1px solid #555555;
                    }
                    QFrame#chatBubble QLabel, QFrame#chatBubble QTextBrowser {
                        color: #ffffff;
                        background-color: transparent;
                    }
                """)
            else:
                self.bubble.setStyleSheet("""
                    QFrame#chatBubble {
                        background-color: #f0f0f0;
                        border-radius: 12px;
                        border: 1px solid #e0e0e0;
                    }
                    QFrame#chatBubble QLabel, QFrame#chatBubble QTextBrowser {
                        color: #333333;
                        background-color: transparent;
                    }
                """)
        
        # 如果有思考卡片，也更新它的主题
        if self.thinking_card:
            self.thinking_card.apply_theme(theme)
    
    def apply_font(self, font_family: str, font_size: int):
        """应用字体到聊天气泡"""
        self.current_font_family = font_family
        self.current_font_size = font_size
        
        font = QFont(font_family, font_size)
        self.content_view.setFont(font)
        
        # 如果有思考卡片，也更新它的字体
        if self.thinking_card:
            self.thinking_card.apply_font(font_family, font_size)
            
    def adjust_height(self):
        width = self.content_view.width()
        if width <= 0:
             return
             
        # Set text width to current width to trigger relayout
        self.content_view.document().setTextWidth(width)
        # Get document size
        doc_height = self.content_view.document().size().height()
        # Add a little padding
        self.content_view.setFixedHeight(int(doc_height + 20)) # Increased padding
        
        # 强制更新整个气泡的大小提示，以适应思考卡片的伸缩
        self.bubble.adjustSize()
        self.adjustSize()
        self.updateGeometry()
        
    def resizeEvent(self, event):
        self.adjust_height()
        super().resizeEvent(event)
    
    def add_thinking_card(self) -> ThinkingCard:
        if not self.thinking_card and not self.is_user_message:
            # 确保在布局最前面插入
            self.thinking_card = ThinkingCard()
            # 需要重新获取layout，确保是bubble的layout
            layout = self.bubble.layout()
            if layout:
                layout.insertWidget(0, self.thinking_card)
                self.thinking_card.show()
        return self.thinking_card
    
    def append_content(self, text: str):
        self.content += text
        self.content_view.setMarkdown(self.content)
        self.adjust_height()

    def update_content(self, content: str):
        self.content = content
        self.content_view.setMarkdown(content)
        self.adjust_height()
    


    def copy_content(self):
        QApplication.clipboard().setText(self.content)
        self.show_success_tip("已复制到剪贴板")

    def copy_markdown(self):
        # 简单处理：如果是AI回复，假设内容本身可能是Markdown格式
        QApplication.clipboard().setText(self.content)
        self.show_success_tip("Markdown 已复制")
    
    def delete_message(self):
        # 实际逻辑应由上层调用处理，这里发送信号或直接隐藏
        self.setVisible(False)
        # TODO: 发送删除信号给 ChatView
    
    def on_like(self):
        self.like_btn.setIcon(FIF.HEART)
        self.show_success_tip("感谢您的点赞！")
        
    def on_dislike(self):
        self.dislike_btn.setIcon(FIF.BASKETBALL)
        self.show_success_tip("感谢反馈，我们会继续改进！")
        
    def show_success_tip(self, text):
        InfoBar.success(
            title="",
            content=text,
            orient=Qt.Orientation.Horizontal,
            isClosable=False,
            position=InfoBarPosition.TOP,
            duration=1500,
            parent=self.window()
        )
