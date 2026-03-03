from PySide6.QtCore import Qt, Signal, QThread
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, 
                                QScrollArea, QFrame)
from PySide6.QtGui import QKeyEvent
from qfluentwidgets import (TextEdit, PushButton, SubtitleLabel,
                            ProgressRing, SwitchButton, CaptionLabel)
from qfluentwidgets import FluentIcon as FIF
from chat_bubble import ChatBubble
import re

from chat_service import ChatService


class ChatTextEdit(TextEdit):
    enter_pressed = Signal()
    
    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
                super().keyPressEvent(event)
            else:
                self.enter_pressed.emit()
                return
        super().keyPressEvent(event)


class ChatWorker(QThread):
    chunk_received = Signal(str)
    thinking_received = Signal(str)
    thinking_completed = Signal()  # 思考完成信号
    finished_signal = Signal()
    error_signal = Signal(str)
    
    def __init__(self, message: str, deep_thinking: bool = True):
        super().__init__()
        self.message = message
        self.deep_thinking = deep_thinking
        self.thinking_buffer = ""
        self.content_buffer = ""
        self.thinking_done = False
    
    def run(self):
        try:
            from chat_service import ChatService
            full_text = ""
            
            for chunk in ChatService.send_message(self.message):
                full_text += chunk
                self.parse_and_emit(full_text)
            
            self.finished_signal.emit()
        except Exception as e:
            self.error_signal.emit(str(e))
    
    def parse_and_emit(self, full_text: str):
        """解析并发送思考内容和正文"""
        think_pattern = r'<think>(.*?)</think>'
        think_match = re.search(think_pattern, full_text, re.DOTALL)
        
        # 情况1：正在思考中（有<think>但没有</think>）
        if '<think>' in full_text and '</think>' not in full_text:
            if self.deep_thinking:
                think_start = full_text.find('<think>') + len('<think>')
                thinking_text = full_text[think_start:]
                if thinking_text != self.thinking_buffer:
                    new_content = thinking_text[len(self.thinking_buffer):]
                    self.thinking_buffer = thinking_text
                    self.thinking_received.emit(new_content)
        
        # 情况2：思考完成（匹配到完整的<think>...</think>）
        elif think_match:
            # 思考内容
            thinking_text = think_match.group(1).strip()
            if self.deep_thinking and not self.thinking_done:
                # 发送剩余的思考内容
                if thinking_text != self.thinking_buffer:
                    remaining = thinking_text[len(self.thinking_buffer):] if len(thinking_text) > len(self.thinking_buffer) else ""
                    if remaining:
                        self.thinking_received.emit(remaining)
                    self.thinking_buffer = thinking_text
                self.thinking_done = True
                self.thinking_completed.emit()
            
            # 正文内容（</think>标签后的内容）
            content_after = full_text[think_match.end():].strip()
            if content_after != self.content_buffer:
                new_content = content_after[len(self.content_buffer):]
                self.content_buffer = content_after
                if new_content:
                    self.chunk_received.emit(new_content)
        
        # 情况3：没有think标签，直接输出
        else:
            if full_text != self.content_buffer:
                new_content = full_text[len(self.content_buffer):]
                self.content_buffer = full_text
                self.chunk_received.emit(new_content)


class ChatView(QWidget):
    conversation_updated = Signal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ChatView")
        self.current_assistant_bubble = None
        self.current_thinking_card = None
        self.chat_worker = None
        self.deep_thinking_enabled = True
        self.setup_ui()
    
    def setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet("QScrollArea { background-color: white; border: none; }")
        
        self.chat_container = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_container)
        self.chat_layout.setContentsMargins(10, 10, 10, 10)
        self.chat_layout.setSpacing(10)
        self.chat_layout.addStretch()
        
        self.scroll_area.setWidget(self.chat_container)
        main_layout.addWidget(self.scroll_area, 1)
        
        input_container = QWidget()
        input_container.setObjectName("inputContainer")
        input_main_layout = QVBoxLayout(input_container)
        input_main_layout.setContentsMargins(15, 8, 15, 10)
        input_main_layout.setSpacing(8)
        
        options_layout = QHBoxLayout()
        options_layout.setSpacing(10)
        
        self.thinking_switch = SwitchButton()
        self.thinking_switch.setChecked(True)
        self.thinking_switch.checkedChanged.connect(self.on_thinking_toggle)
        
        self.thinking_label = CaptionLabel("深度思考")
        
        options_layout.addWidget(self.thinking_label)
        options_layout.addWidget(self.thinking_switch)
        options_layout.addStretch()
        
        self.tip_label = CaptionLabel("Enter 发送，Ctrl+Enter 换行")
        options_layout.addWidget(self.tip_label)
        
        input_main_layout.addLayout(options_layout)
        
        input_layout = QHBoxLayout()
        input_layout.setSpacing(10)
        
        self.message_input = ChatTextEdit()
        self.message_input.setPlaceholderText("输入消息...")
        self.message_input.setFixedHeight(70)
        self.message_input.setObjectName("messageInput")
        self.message_input.enter_pressed.connect(self.send_message)
        input_layout.addWidget(self.message_input, 1)
        
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(5)
        
        self.send_btn = PushButton("发送")
        self.send_btn.setIcon(FIF.SEND)
        self.send_btn.setFixedSize(80, 35)
        self.send_btn.clicked.connect(self.send_message)
        btn_layout.addWidget(self.send_btn)
        
        self.loading_ring = ProgressRing()
        self.loading_ring.setFixedSize(35, 35)
        self.loading_ring.setVisible(False)
        btn_layout.addWidget(self.loading_ring)
        
        btn_layout.addStretch()
        input_layout.addLayout(btn_layout)
        
        input_main_layout.addLayout(input_layout)
        self.input_container = input_container
        main_layout.addWidget(input_container)
        
        # 应用默认主题
        self.apply_theme('light')
    
    def on_thinking_toggle(self, checked: bool):
        self.deep_thinking_enabled = checked
    
    def apply_theme(self, theme: str):
        """应用主题到聊天界面"""
        self.current_theme = theme
        if theme == 'dark':
            self.scroll_area.setStyleSheet("QScrollArea { background-color: #202020; border: none; }")
            self.chat_container.setStyleSheet("background-color: #202020;")
            self.input_container.setStyleSheet("""
                QWidget#inputContainer { background-color: #2d2d2d; }
            """)
            self.message_input.setStyleSheet("""
                TextEdit#messageInput {
                    border: 1px solid #404040;
                    border-radius: 8px;
                    padding: 8px;
                    background-color: #3d3d3d;
                    color: #ffffff;
                }
            """)
            self.thinking_label.setStyleSheet("color: #aaaaaa;")
            self.tip_label.setStyleSheet("color: #888888; font-size: 11px;")
        else:
            self.scroll_area.setStyleSheet("QScrollArea { background-color: white; border: none; }")
            self.chat_container.setStyleSheet("background-color: white;")
            self.input_container.setStyleSheet("""
                QWidget#inputContainer { background-color: #f9f9f9; }
            """)
            self.message_input.setStyleSheet("""
                TextEdit#messageInput {
                    border: 1px solid #e0e0e0;
                    border-radius: 8px;
                    padding: 8px;
                    background-color: white;
                    color: #000000;
                }
            """)
            self.thinking_label.setStyleSheet("color: #666666;")
            self.tip_label.setStyleSheet("color: #999999; font-size: 11px;")
        
        # 更新现有气泡的主题
        for i in range(self.chat_layout.count()):
            item = self.chat_layout.itemAt(i)
            if item and item.widget():
                widget = item.widget()
                if hasattr(widget, 'apply_theme'):
                    widget.apply_theme(theme)
    
    def add_message_bubble(self, content: str, role: str, thinking_content: str = None) -> ChatBubble:
        bubble = ChatBubble(content, role)
        
        # 如果是assistant消息且有思考内容，添加思考卡片
        if role == "assistant" and thinking_content:
            thinking_card = bubble.add_thinking_card()
            thinking_card.set_thinking_content(thinking_content)
            thinking_card.set_completed()
        
        self.chat_layout.insertWidget(self.chat_layout.count() - 1, bubble)
        
        QThread.msleep(50)
        self.scroll_to_bottom()
        
        return bubble
    
    def scroll_to_bottom(self):
        scrollbar = self.scroll_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def send_message(self):
        message = self.message_input.toPlainText().strip()
        if not message:
            return
        
        if self.chat_worker and self.chat_worker.isRunning():
            return
        
        self.message_input.clear()
        self.add_message_bubble(message, "user")
        
        self.current_assistant_bubble = self.add_message_bubble("", "assistant")
        
        if self.deep_thinking_enabled:
            self.current_thinking_card = self.current_assistant_bubble.add_thinking_card()
        else:
            self.current_thinking_card = None
        
        self.send_btn.setEnabled(False)
        self.loading_ring.setVisible(True)
        
        self.chat_worker = ChatWorker(message, self.deep_thinking_enabled)
        self.chat_worker.chunk_received.connect(self.on_chunk_received)
        self.chat_worker.thinking_received.connect(self.on_thinking_received)
        self.chat_worker.thinking_completed.connect(self.on_thinking_completed)
        self.chat_worker.finished_signal.connect(self.on_generation_finished)
        self.chat_worker.error_signal.connect(self.on_generation_error)
        self.chat_worker.start()
    
    def on_chunk_received(self, chunk: str):
        if self.current_assistant_bubble:
            self.current_assistant_bubble.append_content(chunk)
            self.scroll_to_bottom()
    
    def on_thinking_received(self, chunk: str):
        if self.current_thinking_card:
            self.current_thinking_card.append_thinking_content(chunk)
            self.scroll_to_bottom()
    
    def on_thinking_completed(self):
        """思考完成时调用"""
        if self.current_thinking_card:
            self.current_thinking_card.set_completed()
    
    def on_generation_finished(self):
        self.send_btn.setEnabled(True)
        self.loading_ring.setVisible(False)
        
        # 如果思考卡片存在且未完成，标记为完成
        if self.current_thinking_card and not self.current_thinking_card.is_expanded:
            self.current_thinking_card.set_completed()
        
        self.current_assistant_bubble = None
        self.current_thinking_card = None
        self.conversation_updated.emit()
    
    def on_generation_error(self, error: str):
        self.send_btn.setEnabled(True)
        self.loading_ring.setVisible(False)
        if self.current_assistant_bubble:
            self.current_assistant_bubble.append_content(f"\n\n错误: {error}")
        self.current_assistant_bubble = None
        self.current_thinking_card = None
    
    def load_conversation(self, conversation_id: int):
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        

        ChatService.set_current_conversation(conversation_id)
        messages = ChatService.get_conversation_messages(conversation_id)
        
        for msg in messages:
            thinking_content = msg.get('thinking_content')
            self.add_message_bubble(msg['content'], msg['role'], thinking_content)
    
    def clear_chat(self):
        while self.chat_layout.count() > 1:
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        

        ChatService.clear_current_conversation()
    
    def new_conversation(self):
        self.clear_chat()

        ChatService.create_new_conversation()
        self.conversation_updated.emit()
