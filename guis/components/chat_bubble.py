from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                                QSizePolicy, QFrame)
from PySide6.QtGui import QFont
from qfluentwidgets import CardWidget, ToolButton, CaptionLabel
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
    
    def append_thinking_content(self, text: str):
        self.thinking_content += text
        self.content_label.setText(self.thinking_content)
    
    def set_completed(self):
        self.title_label.setText("深度思考已完成")
        self.toggle_btn.setVisible(True)
    
    def toggle_expand(self):
        self.is_expanded = not self.is_expanded
        self.content_label.setVisible(self.is_expanded)
        if self.is_expanded:
            self.toggle_btn.setIcon(FIF.UP)
        else:
            self.toggle_btn.setIcon(FIF.DOWN)
    
    def mouseReleaseEvent(self, event):
        if self.toggle_btn.isVisible():
            self.toggle_expand()
        super().mouseReleaseEvent(event)


class ChatBubble(QWidget):
    def __init__(self, content: str, role: str, parent=None):
        super().__init__(parent)
        self.content = content
        self.role = role
        self.thinking_card = None
        self.current_theme = 'light'
        self.current_font_family = '微软雅黑'
        self.current_font_size = 10
        self.setup_ui()
    
    def setup_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(10, 5, 10, 5)
        
        self.bubble = QFrame()
        self.bubble.setObjectName("chatBubble")
        bubble_layout = QVBoxLayout(self.bubble)
        bubble_layout.setContentsMargins(14, 10, 14, 10)
        bubble_layout.setSpacing(8)
        
        self.content_label = QLabel(self.content)
        self.content_label.setWordWrap(True)
        self.content_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.content_label.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)
        
        font = QFont()
        font.setPointSize(10)
        self.content_label.setFont(font)
        
        bubble_layout.addWidget(self.content_label)
        
        if self.role == "user":
            self.bubble.setStyleSheet("""
                QFrame#chatBubble {
                    background-color: #0078d4;
                    border-radius: 12px;
                }
                QFrame#chatBubble QLabel {
                    color: white;
                    background-color: transparent;
                }
            """)
            main_layout.addStretch()
            main_layout.addWidget(self.bubble)
            self.bubble.setMaximumWidth(600)
        else:
            self.bubble.setStyleSheet("""
                QFrame#chatBubble {
                    background-color: #f0f0f0;
                    border-radius: 12px;
                    border: 1px solid #e0e0e0;
                }
                QFrame#chatBubble QLabel {
                    color: #333333;
                    background-color: transparent;
                }
            """)
            main_layout.addWidget(self.bubble)
            main_layout.addStretch()
            self.bubble.setMaximumWidth(700)
    
    def apply_theme(self, theme: str):
        """应用主题到聊天气泡"""
        self.current_theme = theme
        if self.role == "user":
            if theme == 'dark':
                self.bubble.setStyleSheet("""
                    QFrame#chatBubble {
                        background-color: #005a9e;
                        border-radius: 12px;
                    }
                    QFrame#chatBubble QLabel {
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
                    QFrame#chatBubble QLabel {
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
                    QFrame#chatBubble QLabel {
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
                    QFrame#chatBubble QLabel {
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
        self.content_label.setFont(font)
        
        # 如果有思考卡片，也更新它的字体
        if self.thinking_card:
            self.thinking_card.apply_font(font_family, font_size)
    
    def add_thinking_card(self) -> ThinkingCard:
        if not self.thinking_card and self.role == "assistant":
            self.thinking_card = ThinkingCard()
            bubble_layout = self.bubble.layout()
            bubble_layout.insertWidget(0, self.thinking_card)
        return self.thinking_card
    
    def update_content(self, content: str):
        self.content = content
        self.content_label.setText(content)
    
    def append_content(self, text: str):
        self.content += text
        self.content_label.setText(self.content)
