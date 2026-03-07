import sqlite3
import os
from datetime import datetime
from typing import Optional
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "app.db")


def ensure_db_dir():
    db_dir = os.path.dirname(DB_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)


@contextmanager
def get_connection():
    ensure_db_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_database():
    with get_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                nickname TEXT,
                avatar_path TEXT,
                is_admin INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT DEFAULT '新对话',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                thinking_content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id) REFERENCES conversations (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER UNIQUE NOT NULL,
                font_size INTEGER DEFAULT 14,
                theme TEXT DEFAULT 'light',
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS app_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT
            )
        ''')
        
        # 数据库迁移：添加缺失的列
        _migrate_database(conn)
        
        conn.commit()


def _migrate_database(conn):
    """数据库迁移：检测并添加缺失的列"""
    cursor = conn.cursor()
    
    # 检查users表是否有is_admin列
    cursor.execute("PRAGMA table_info(users)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'is_admin' not in columns:
        cursor.execute('ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0')
    
    # 检查messages表是否有thinking_content列
    cursor.execute("PRAGMA table_info(messages)")
    columns = [col[1] for col in cursor.fetchall()]
    if 'thinking_content' not in columns:
        cursor.execute('ALTER TABLE messages ADD COLUMN thinking_content TEXT')


class UserDAO:
    @staticmethod
    def create_user(email: str, password_hash: str, nickname: str = None, is_admin: int = 0) -> int:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (email, password_hash, nickname, is_admin) VALUES (?, ?, ?, ?)',
                (email, password_hash, nickname or email.split('@')[0], is_admin)
            )
            conn.commit()
            return cursor.lastrowid
    
    @staticmethod
    def get_user_by_email(email: str) -> Optional[dict]:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[dict]:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    @staticmethod
    def update_user(user_id: int, nickname: str = None, avatar_path: str = None):
        with get_connection() as conn:
            cursor = conn.cursor()
            if nickname:
                cursor.execute('UPDATE users SET nickname = ? WHERE id = ?', (nickname, user_id))
            if avatar_path:
                cursor.execute('UPDATE users SET avatar_path = ? WHERE id = ?', (avatar_path, user_id))
            conn.commit()
    
    @staticmethod
    def update_password(user_id: int, password_hash: str):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE users SET password_hash = ? WHERE id = ?', (password_hash, user_id))
            conn.commit()


class ConversationDAO:
    @staticmethod
    def create_conversation(user_id: int, title: str = "新对话") -> int:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO conversations (user_id, title) VALUES (?, ?)',
                (user_id, title)
            )
            conn.commit()
            return cursor.lastrowid
    
    @staticmethod
    def get_conversations_by_user(user_id: int) -> list:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM conversations WHERE user_id = ? ORDER BY updated_at DESC',
                (user_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_conversation_by_id(conversation_id: int) -> Optional[dict]:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM conversations WHERE id = ?', (conversation_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    @staticmethod
    def update_conversation_title(conversation_id: int, title: str):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?',
                (title, datetime.now(), conversation_id)
            )
            conn.commit()
    
    @staticmethod
    def update_conversation_time(conversation_id: int):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE conversations SET updated_at = ? WHERE id = ?',
                (datetime.now(), conversation_id)
            )
            conn.commit()
    
    @staticmethod
    def delete_conversation(conversation_id: int):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM messages WHERE conversation_id = ?', (conversation_id,))
            cursor.execute('DELETE FROM conversations WHERE id = ?', (conversation_id,))
            conn.commit()

    @staticmethod
    def delete_conversations_by_user(user_id: int):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id FROM conversations WHERE user_id = ?', (user_id,))
            conversation_ids = [row["id"] for row in cursor.fetchall()]
            for conversation_id in conversation_ids:
                cursor.execute('DELETE FROM messages WHERE conversation_id = ?', (conversation_id,))
            cursor.execute('DELETE FROM conversations WHERE user_id = ?', (user_id,))
            conn.commit()


class MessageDAO:
    @staticmethod
    def create_message(conversation_id: int, role: str, content: str, thinking_content: str = None) -> int:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO messages (conversation_id, role, content, thinking_content) VALUES (?, ?, ?, ?)',
                (conversation_id, role, content, thinking_content)
            )
            conn.commit()
            ConversationDAO.update_conversation_time(conversation_id)
            return cursor.lastrowid
    
    @staticmethod
    def get_messages_by_conversation(conversation_id: int) -> list:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC',
                (conversation_id,)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def delete_messages_by_conversation(conversation_id: int):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM messages WHERE conversation_id = ?', (conversation_id,))
            conn.commit()


init_database()


class UserSettingsDAO:
    @staticmethod
    def get_settings(user_id: int) -> Optional[dict]:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM user_settings WHERE user_id = ?', (user_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    @staticmethod
    def create_or_update_settings(user_id: int, font_size: int = None, theme: str = None):
        with get_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute('SELECT * FROM user_settings WHERE user_id = ?', (user_id,)).fetchone()
            
            if existing:
                if font_size is not None:
                    cursor.execute('UPDATE user_settings SET font_size = ? WHERE user_id = ?', (font_size, user_id))
                if theme is not None:
                    cursor.execute('UPDATE user_settings SET theme = ? WHERE user_id = ?', (theme, user_id))
            else:
                cursor.execute(
                    'INSERT INTO user_settings (user_id, font_size, theme) VALUES (?, ?, ?)',
                    (user_id, font_size or 14, theme or 'light')
                )
            conn.commit()


class AppSettingsDAO:
    @staticmethod
    def get_setting(key: str) -> Optional[str]:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT value FROM app_settings WHERE key = ?', (key,))
            row = cursor.fetchone()
            return row['value'] if row else None
    
    @staticmethod
    def set_setting(key: str, value: str):
        with get_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute('SELECT * FROM app_settings WHERE key = ?', (key,)).fetchone()
            
            if existing:
                cursor.execute('UPDATE app_settings SET value = ? WHERE key = ?', (value, key))
            else:
                cursor.execute('INSERT INTO app_settings (key, value) VALUES (?, ?)', (key, value))
            conn.commit()
    
    @staticmethod
    def delete_setting(key: str):
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM app_settings WHERE key = ?', (key,))
            conn.commit()
