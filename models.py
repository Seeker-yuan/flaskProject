"""
数据库模型定义
"""
import sqlite3
import json
import uuid
from datetime import datetime
from typing import List, Dict, Optional
import hashlib
import os

class DatabaseManager:
    def __init__(self, db_path='users.db'):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 创建用户表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                username TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # 创建用户会话表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT UNIQUE NOT NULL,
                user_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # 创建处理历史表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS processing_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                history_id TEXT UNIQUE NOT NULL,
                user_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                original_filename TEXT,
                file_size INTEGER,
                noise_intensity INTEGER DEFAULT 8,
                processing_time REAL,
                upload_path TEXT,
                result_path TEXT,
                thumbnail_path TEXT,
                processing_status TEXT DEFAULT 'completed',
                metadata TEXT,  -- JSON格式存储额外信息
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # 创建测试记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS test_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                test_id TEXT UNIQUE NOT NULL,
                history_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                test_models TEXT,  -- JSON格式存储测试的模型列表
                test_results TEXT,  -- JSON格式存储测试结果
                test_status TEXT DEFAULT 'completed',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (history_id) REFERENCES processing_history (history_id),
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # 创建用户设置表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE NOT NULL,
                default_noise_intensity INTEGER DEFAULT 8,
                preferred_models TEXT,  -- JSON格式
                notification_settings TEXT,  -- JSON格式
                theme_settings TEXT,  -- JSON格式
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_connection(self):
        """获取数据库连接"""
        return sqlite3.connect(self.db_path)

class UserManager:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def hash_password(self, password: str) -> str:
        """密码哈希"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def create_user(self, email: str, password: str, username: str = None) -> Dict:
        """创建新用户"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            user_id = str(uuid.uuid4())
            password_hash = self.hash_password(password)
            
            cursor.execute('''
                INSERT INTO users (user_id, email, password_hash, username)
                VALUES (?, ?, ?, ?)
            ''', (user_id, email, password_hash, username))
            
            # 创建默认用户设置
            cursor.execute('''
                INSERT INTO user_settings (user_id)
                VALUES (?)
            ''', (user_id,))
            
            conn.commit()
            return {
                'success': True,
                'user_id': user_id,
                'message': '用户创建成功'
            }
        except sqlite3.IntegrityError as e:
            return {
                'success': False,
                'error': '邮箱已存在' if 'email' in str(e) else '用户创建失败'
            }
        finally:
            conn.close()
    
    def authenticate_user(self, email: str, password: str) -> Dict:
        """用户认证"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            password_hash = self.hash_password(password)
            
            cursor.execute('''
                SELECT user_id, username, is_active FROM users 
                WHERE email = ? AND password_hash = ?
            ''', (email, password_hash))
            
            user = cursor.fetchone()
            
            if user and user[2]:  # is_active
                # 更新最后登录时间
                cursor.execute('''
                    UPDATE users SET last_login = CURRENT_TIMESTAMP 
                    WHERE user_id = ?
                ''', (user[0],))
                conn.commit()
                
                return {
                    'success': True,
                    'user_id': user[0],
                    'username': user[1] or email.split('@')[0]
                }
            else:
                return {
                    'success': False,
                    'error': '邮箱或密码错误'
                }
        finally:
            conn.close()
    
    def create_session(self, user_id: str) -> str:
        """创建用户会话"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            session_id = str(uuid.uuid4())
            expires_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            # 设置会话过期时间为30天
            cursor.execute('''
                INSERT INTO user_sessions (session_id, user_id, expires_at)
                VALUES (?, ?, datetime('now', '+30 days'))
            ''', (session_id, user_id))
            
            conn.commit()
            return session_id
        finally:
            conn.close()
    
    def get_user_from_session(self, session_id: str) -> Optional[Dict]:
        """从会话获取用户信息"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT u.user_id, u.email, u.username 
                FROM users u
                JOIN user_sessions s ON u.user_id = s.user_id
                WHERE s.session_id = ? AND s.is_active = 1 
                AND s.expires_at > datetime('now')
            ''', (session_id,))
            
            user = cursor.fetchone()
            if user:
                return {
                    'user_id': user[0],
                    'email': user[1],
                    'username': user[2] or user[1].split('@')[0]
                }
            return None
        finally:
            conn.close()

class HistoryManager:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def add_processing_record(self, user_id: str, record_data: Dict) -> str:
        """添加处理记录"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            history_id = str(uuid.uuid4())
            
            cursor.execute('''
                INSERT INTO processing_history 
                (history_id, user_id, filename, original_filename, file_size, 
                 noise_intensity, processing_time, upload_path, result_path, 
                 thumbnail_path, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                history_id,
                user_id,
                record_data.get('filename'),
                record_data.get('original_filename'),
                record_data.get('file_size'),
                record_data.get('noise_intensity', 8),
                record_data.get('processing_time'),
                record_data.get('upload_path'),
                record_data.get('result_path'),
                record_data.get('thumbnail_path'),
                json.dumps(record_data.get('metadata', {}))
            ))
            
            conn.commit()
            return history_id
        finally:
            conn.close()
    
    def get_user_history(self, user_id: str, limit: int = 50, offset: int = 0) -> List[Dict]:
        """获取用户历史记录"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            print(f"[DEBUG] 查询用户历史记录 - user_id: {user_id}, limit: {limit}, offset: {offset}")
            
            cursor.execute('''
                SELECT history_id, filename, original_filename, file_size,
                       noise_intensity, processing_time, upload_path,
                       result_path, thumbnail_path, processing_status,
                       metadata, created_at
                FROM processing_history 
                WHERE user_id = ? 
                ORDER BY created_at DESC 
                LIMIT ? OFFSET ?
            ''', (user_id, limit, offset))
            
            records = cursor.fetchall()
            print(f"[DEBUG] 从数据库获取到 {len(records)} 条原始记录")
            
            history_list = []
            for record in records:
                metadata = json.loads(record[10]) if record[10] else {}
                history_item = {
                    'id': record[0],  # history_id 用作记录ID
                    'task_id': metadata.get('task_id', record[0]),  # 优先使用metadata中的task_id，否则使用history_id
                    'filename': record[1],
                    'original_filename': record[2],
                    'file_size': record[3],
                    'intensity': record[4],
                    'processing_time': record[5],
                    'upload_path': record[6],
                    'result_path': record[7],
                    'thumbnail_path': record[8],
                    'status': record[9],
                    'metadata': metadata,
                    'created_at': record[11],  # 添加created_at字段
                    'timestamp': record[11],  # 保留兼容性
                    'task_type': metadata.get('task_type', 'noise_processing'),  # 添加task_type
                    'description': metadata.get('description', '')  # 添加description
                }
                history_list.append(history_item)
            
            print(f"[DEBUG] 处理后返回 {len(history_list)} 条历史记录")
            return history_list
        finally:
            conn.close()
    
    def delete_history_record(self, user_id: str, history_id: str) -> bool:
        """删除历史记录"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                DELETE FROM processing_history 
                WHERE history_id = ? AND user_id = ?
            ''', (history_id, user_id))
            
            # 同时删除相关的测试记录
            cursor.execute('''
                DELETE FROM test_records 
                WHERE history_id = ? AND user_id = ?
            ''', (history_id, user_id))
            
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    
    def add_test_record(self, user_id: str, history_id: str, test_data: Dict) -> str:
        """添加测试记录"""
        conn = self.db.get_connection()
        cursor = conn.cursor()
        
        try:
            test_id = str(uuid.uuid4())
            
            cursor.execute('''
                INSERT INTO test_records 
                (test_id, history_id, user_id, test_models, test_results)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                test_id,
                history_id,
                user_id,
                json.dumps(test_data.get('models', [])),
                json.dumps(test_data.get('results', {}))
            ))
            
            conn.commit()
            return test_id
        finally:
            conn.close()

# 全局数据库管理器实例
db_manager = DatabaseManager()
user_manager = UserManager(db_manager)
history_manager = HistoryManager(db_manager)