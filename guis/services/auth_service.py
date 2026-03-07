import hashlib
import re
import json
from typing import Optional, Tuple
from services.database import UserDAO, AppSettingsDAO


ADMIN_EMAIL = "manager"
ADMIN_PASSWORD = "123456"


class AuthService:
    _current_user: Optional[dict] = None
    
    @staticmethod
    def hash_password(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()
    
    @staticmethod
    def validate_email(email: str) -> bool:
        if email == ADMIN_EMAIL:
            return True
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_password(password: str) -> Tuple[bool, str]:
        if len(password) < 6:
            return False, "密码长度不能少于6位"
        if len(password) > 20:
            return False, "密码长度不能超过20位"
        return True, ""
    
    @classmethod
    def register(cls, email: str, password: str, confirm_password: str) -> Tuple[bool, str]:
        if not email or not password:
            return False, "邮箱和密码不能为空"
        
        if email == ADMIN_EMAIL:
            return False, "该用户名已被保留"
        
        if not cls.validate_email(email):
            return False, "邮箱格式不正确"
        
        valid, msg = cls.validate_password(password)
        if not valid:
            return False, msg
        
        if password != confirm_password:
            return False, "两次输入的密码不一致"
        
        existing_user = UserDAO.get_user_by_email(email)
        if existing_user:
            return False, "该邮箱已被注册"
        
        try:
            password_hash = cls.hash_password(password)
            UserDAO.create_user(email, password_hash)
            return True, "注册成功"
        except Exception as e:
            return False, f"注册失败: {str(e)}"
    
    @classmethod
    def login(cls, email: str, password: str, remember: bool = True) -> Tuple[bool, str]:
        if not email or not password:
            return False, "邮箱和密码不能为空"
        
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            cls._current_user = {
                'id': 0,
                'email': ADMIN_EMAIL,
                'nickname': '管理员',
                'is_admin': 1,
                'avatar_path': None
            }
            if remember:
                cls.save_remembered_credentials(email, password)
            return True, "登录成功"
        
        user = UserDAO.get_user_by_email(email)
        if not user:
            return False, "该邮箱未注册"
        
        password_hash = cls.hash_password(password)
        if user['password_hash'] != password_hash:
            return False, "密码错误"
        
        cls._current_user = user
        
        if remember:
            cls.save_remembered_credentials(email, password)
        
        return True, "登录成功"
    
    @classmethod
    def logout(cls):
        cls._current_user = None
    
    @classmethod
    def get_current_user(cls) -> Optional[dict]:
        return cls._current_user
    
    @classmethod
    def is_logged_in(cls) -> bool:
        return cls._current_user is not None
    
    @classmethod
    def is_admin(cls) -> bool:
        if cls._current_user:
            return cls._current_user.get('is_admin', 0) == 1
        return False
    
    @classmethod
    def update_nickname(cls, nickname: str) -> Tuple[bool, str]:
        if not cls._current_user:
            return False, "用户未登录"
        
        if cls._current_user.get('id') == 0:
            cls._current_user['nickname'] = nickname
            return True, "昵称更新成功"
        
        try:
            UserDAO.update_user(cls._current_user['id'], nickname=nickname)
            cls._current_user['nickname'] = nickname
            return True, "昵称更新成功"
        except Exception as e:
            return False, f"更新失败: {str(e)}"
    
    @classmethod
    def change_password(cls, old_password: str, new_password: str, confirm_password: str) -> Tuple[bool, str]:
        if not cls._current_user:
            return False, "用户未登录"
        
        if cls._current_user.get('id') == 0:
            return False, "管理员密码不可修改"
        
        user = UserDAO.get_user_by_id(cls._current_user['id'])
        if not user:
            return False, "用户不存在"
        
        if cls.hash_password(old_password) != user['password_hash']:
            return False, "原密码错误"
        
        valid, msg = cls.validate_password(new_password)
        if not valid:
            return False, msg
        
        if new_password != confirm_password:
            return False, "两次输入的新密码不一致"
        
        try:
            UserDAO.update_password(cls._current_user['id'], cls.hash_password(new_password))
            return True, "密码修改成功"
        except Exception as e:
            return False, f"修改失败: {str(e)}"
    
    @classmethod
    def save_remembered_credentials(cls, email: str, password: str):
        credentials = json.dumps({'email': email, 'password': password})
        AppSettingsDAO.set_setting('remembered_credentials', credentials)
    
    @classmethod
    def get_remembered_credentials(cls) -> Optional[Tuple[str, str]]:
        credentials_str = AppSettingsDAO.get_setting('remembered_credentials')
        if credentials_str:
            try:
                credentials = json.loads(credentials_str)
                return credentials.get('email'), credentials.get('password')
            except:
                pass
        return None
    
    @classmethod
    def clear_remembered_credentials(cls):
        AppSettingsDAO.delete_setting('remembered_credentials')
