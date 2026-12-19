"""
用户数据仓储层
封装用户相关的数据库访问逻辑
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from models import User, OperationLog, SystemConfig
from services.base_service import IUserRepository


class UserRepository(IUserRepository):
    """用户数据仓储类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # === 用户操作 ===
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_all_users(self) -> List[User]:
        """获取所有用户"""
        return self.db.query(User).all()
    
    def add_user(self, data: Dict[str, Any]) -> User:
        """添加用户"""
        user = User(
            username=data['username'],
            password_hash=data['password_hash'],
            role=data.get('role', 'user'),
            nickname=data.get('nickname')
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def update_user(self, user_id: int, data: Dict[str, Any]) -> Optional[User]:
        """更新用户信息"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return None
        
        if 'role' in data:
            user.role = data['role']
        if 'password_hash' in data:
            user.password_hash = data['password_hash']
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'nickname' in data:
            user.nickname = data['nickname']
        if 'avatar_url' in data:
            user.avatar_url = data['avatar_url']
        
        user.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def delete_user(self, user_id: int) -> bool:
        """删除用户"""
        user = self.get_user_by_id(user_id)
        
        if not user:
            return False
        
        self.db.delete(user)
        self.db.commit()
        
        return True
    
    def check_username_exists(self, username: str) -> bool:
        """检查用户名是否存在"""
        return self.db.query(User).filter(User.username == username).first() is not None
    
    # === 操作日志 ===
    
    def add_operation_log(self, user_id: int, operation: str, detail: str = "") -> OperationLog:
        """添加操作日志"""
        log = OperationLog(
            user_id=user_id,
            operation=operation,
            detail=detail,
            created_at=datetime.now()
        )
        
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        
        return log
    
    def get_user_operation_logs(self, user_id: int, limit: int = 50) -> List[OperationLog]:
        """获取用户操作日志"""
        return self.db.query(OperationLog)\
            .filter(OperationLog.user_id == user_id)\
            .order_by(OperationLog.created_at.desc())\
            .limit(limit)\
            .all()
    
    def get_recent_operations(self, hours: int = 24, limit: int = 100) -> List[OperationLog]:
        """获取最近的操作日志"""
        start_time = datetime.now() - datetime.timedelta(hours=hours)
        
        return self.db.query(OperationLog)\
            .filter(OperationLog.created_at >= start_time)\
            .order_by(OperationLog.created_at.desc())\
            .limit(limit)\
            .all()
    
    # === 系统配置 ===
    
    def get_system_config(self, key: str) -> Optional[SystemConfig]:
        """获取系统配置"""
        return self.db.query(SystemConfig).filter(SystemConfig.config_key == key).first()
    
    def set_system_config(self, key: str, value: str, description: str = "") -> SystemConfig:
        """设置系统配置"""
        config = self.get_system_config(key)
        
        if config:
            config.config_value = value
            config.description = description
        else:
            config = SystemConfig(
                config_key=key,
                config_value=value,
                description=description
            )
            self.db.add(config)
        
        self.db.commit()
        self.db.refresh(config)
        
        return config
    
    def get_all_system_configs(self) -> List[SystemConfig]:
        """获取所有系统配置"""
        return self.db.query(SystemConfig).all()
