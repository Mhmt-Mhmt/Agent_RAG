import sys
import os
import re

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from typing import Generator, Optional, Tuple
from services.database import ConversationDAO, MessageDAO
from services.auth_service import AuthService
from agent.react_agent import ReactAgent
from utils.config_handler import get_api_key_policy_message, get_dashscope_api_key_source
from utils.logger_handler import logger


class ChatService:
    _agent: Optional[ReactAgent] = None
    _current_conversation_id: Optional[int] = None
    
    @classmethod
    def get_agent(cls) -> ReactAgent:
        if cls._agent is None:
            cls._agent = ReactAgent()
        return cls._agent
    
    @classmethod
    def create_new_conversation(cls, title: str = "新对话") -> Optional[int]:
        user = AuthService.get_current_user()
        if not user:
            return None
        
        conversation_id = ConversationDAO.create_conversation(user['id'], title)
        cls._current_conversation_id = conversation_id
        return conversation_id
    
    @classmethod
    def get_current_conversation_id(cls) -> Optional[int]:
        return cls._current_conversation_id
    
    @classmethod
    def set_current_conversation(cls, conversation_id: int):
        cls._current_conversation_id = conversation_id
    
    @classmethod
    def get_user_conversations(cls) -> list:
        """获取用户对话列表，过滤掉空对话"""
        user = AuthService.get_current_user()
        if not user:
            return []
        
        conversations = ConversationDAO.get_conversations_by_user(user['id'])
        
        # 过滤掉没有消息的空对话（不删除当前对话）
        non_empty_conversations = []
        for conv in conversations:
            messages = MessageDAO.get_messages_by_conversation(conv['id'])
            if len(messages) > 0:
                non_empty_conversations.append(conv)
            elif conv['id'] != cls._current_conversation_id:
                # 只删除非当前对话的空对话
                ConversationDAO.delete_conversation(conv['id'])
        
        return non_empty_conversations
    
    @classmethod
    def get_conversation_messages(cls, conversation_id: int) -> list:
        return MessageDAO.get_messages_by_conversation(conversation_id)
    
    @classmethod
    def delete_conversation(cls, conversation_id: int):
        ConversationDAO.delete_conversation(conversation_id)
        if cls._current_conversation_id == conversation_id:
            cls._current_conversation_id = None

    @classmethod
    def delete_all_conversations(cls):
        user = AuthService.get_current_user()
        if not user:
            return
        ConversationDAO.delete_conversations_by_user(user["id"])
        cls._current_conversation_id = None
    
    @classmethod
    def send_message(cls, content: str) -> Generator[str, None, None]:
        if not cls._current_conversation_id:
            conversation_id = cls.create_new_conversation()
            if not conversation_id:
                yield "错误：用户未登录"
                return
        
        MessageDAO.create_message(cls._current_conversation_id, "user", content)
        
        agent = cls.get_agent()
        full_response = []
        
        try:
            for chunk in agent.execute_stream(content):
                full_response.append(chunk)
                yield chunk
        except Exception as e:
            logger.error(f"[聊天服务]生成回复失败: {str(e)}")
            error_msg = cls.format_user_friendly_error(str(e))
            full_response.append(error_msg)
            yield error_msg
        
        final_response = "".join(full_response).strip()
        if final_response:
            thinking_content, main_content = cls.parse_thinking_and_content(final_response)
            MessageDAO.create_message(
                cls._current_conversation_id, 
                "assistant", 
                main_content,
                thinking_content
            )
            
            messages = MessageDAO.get_messages_by_conversation(cls._current_conversation_id)
            if len(messages) == 2:
                title = content[:20] + "..." if len(content) > 20 else content
                ConversationDAO.update_conversation_title(cls._current_conversation_id, title)
    
    @classmethod
    def parse_thinking_and_content(cls, text: str) -> Tuple[Optional[str], str]:
        """解析思考内容和正文"""
        think_match = re.search(r'<think>(.*?)</think>', text, re.DOTALL)
        
        if think_match:
            thinking_content = think_match.group(1).strip()
            main_content = text[think_match.end():].strip()
            return thinking_content, main_content
        else:
            return None, text

    @classmethod
    def format_user_friendly_error(cls, error_text: str) -> str:
        text = str(error_text or "")
        lower_text = text.lower()
        key_error_patterns = [
            "invalidapikey",
            "invalid api-key",
            "status_code: 401",
            "unauthorized",
            "authentication",
            "apikey",
        ]
        if any(pattern in lower_text for pattern in key_error_patterns):
            source = get_dashscope_api_key_source()
            source_text = "明文配置" if source == "plaintext" else ("环境变量" if source == "env" else "未检测到可用配置")
            return (
                "当前 API Key 校验失败，暂时无法调用大模型。\n"
                f"当前取值来源：{source_text}。\n"
                "请先在“管理-API 配置”中检查并更新 Key。\n"
                f"{get_api_key_policy_message()}"
            )
        return (
            "生成回复失败，请稍后重试。\n"
            "若问题持续，请检查网络连接和 API Key 配置。"
        )
    
    @classmethod
    def clear_current_conversation(cls):
        cls._current_conversation_id = None
