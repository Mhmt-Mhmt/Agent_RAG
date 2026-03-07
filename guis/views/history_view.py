from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                                QScrollArea, QFrame)
from qfluentwidgets import (PushButton, SubtitleLabel, CaptionLabel,
                            CardWidget, ToolButton, MessageBox)
from qfluentwidgets import FluentIcon as FIF

from services.chat_service import ChatService


class HistoryItem(CardWidget):
    clicked = Signal(int)
    deleted = Signal(int)
    
    def __init__(self, conversation_id: int, title: str, updated_at: str, parent=None):
        super().__init__(parent)
        self.conversation_id = conversation_id
        self.setup_ui(title, updated_at)
    
    def setup_ui(self, title: str, updated_at: str):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 10, 10, 10)
        
        info_layout = QVBoxLayout()
        info_layout.setSpacing(3)
        
        self.title_label = SubtitleLabel(title)
        self.title_label.setStyleSheet("font-size: 14px;")
        info_layout.addWidget(self.title_label)
        
        time_str = updated_at[:16] if len(updated_at) > 16 else updated_at
        self.time_label = CaptionLabel(time_str)
        self.time_label.setStyleSheet("color: #888888;")
        info_layout.addWidget(self.time_label)
        
        layout.addLayout(info_layout, 1)
        
        self.delete_btn = ToolButton(FIF.DELETE)
        self.delete_btn.setFixedSize(32, 32)
        self.delete_btn.clicked.connect(self.on_delete)
        layout.addWidget(self.delete_btn)
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.conversation_id)
        super().mouseReleaseEvent(event)
    
    def on_delete(self):
        self.deleted.emit(self.conversation_id)


class HistoryView(QWidget):
    conversation_selected = Signal(int)
    conversation_deleted = Signal(int)
    conversations_cleared = Signal()
    new_chat_clicked = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HistoryView")
        self.setup_ui()
    
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)
        
        header_layout = QHBoxLayout()
        title = SubtitleLabel("历史对话")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        self.new_chat_btn = PushButton("新建对话")
        self.new_chat_btn.setIcon(FIF.ADD)
        self.new_chat_btn.clicked.connect(lambda: self.new_chat_clicked.emit())
        header_layout.addWidget(self.new_chat_btn)

        self.clear_all_btn = PushButton("一键清空")
        self.clear_all_btn.setIcon(FIF.DELETE)
        self.clear_all_btn.clicked.connect(self.on_clear_all)
        header_layout.addWidget(self.clear_all_btn)
        
        main_layout.addLayout(header_layout)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        self.list_container = QWidget()
        self.list_layout = QVBoxLayout(self.list_container)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch()
        
        self.scroll_area.setWidget(self.list_container)
        main_layout.addWidget(self.scroll_area, 1)
    
    def refresh_list(self):
        while self.list_layout.count() > 1:
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        

        conversations = ChatService.get_user_conversations()
        
        for conv in conversations:
            item = HistoryItem(conv['id'], conv['title'], str(conv['updated_at']))
            item.clicked.connect(self.on_item_clicked)
            item.deleted.connect(self.on_item_deleted)
            self.list_layout.insertWidget(self.list_layout.count() - 1, item)
    
    def on_item_clicked(self, conversation_id: int):
        self.conversation_selected.emit(conversation_id)
    
    def on_item_deleted(self, conversation_id: int):
        msg_box = MessageBox(
            "确认删除",
            "确定要删除这个对话吗？删除后无法恢复。",
            self
        )
        if msg_box.exec():

            ChatService.delete_conversation(conversation_id)
            self.refresh_list()
            self.conversation_deleted.emit(conversation_id)

    def on_clear_all(self):
        msg_box = MessageBox(
            "确认清空",
            "确定要一键清空全部历史对话吗？删除后无法恢复。",
            self
        )
        if msg_box.exec():
            ChatService.delete_all_conversations()
            self.refresh_list()
            self.conversations_cleared.emit()
