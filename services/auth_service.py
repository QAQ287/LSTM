"""
认证服务模块
封装用户认证和授权逻辑
"""
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from jose import JWTError, jwt
import bcrypt

from config import app_config
from models import User, UserCreate, UserLogin, Token
from .base_service import IAuthService


class AuthService(IAuthService):
    """认证服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """验证密码 - 支持两种格式：标准bcrypt格式 和 旧格式 hash:salt"""
        # bcrypt限制密码长度为72字节
        plain_password = plain_password[:72]
        
        # 检查是否是旧格式（包含冒号分隔符）
        if ':' in hashed_password:
            # 旧格式：hash:salt
            try:
                parts = hashed_password.split(':')
                if len(parts) >= 2:
                    stored_hash = parts[0]
                    return bcrypt.checkpw(plain_password.encode('utf-8'), stored_hash.encode('utf-8'))
            except Exception:
                return False
        
        # 标准bcrypt格式（以$2b$或$2a$开头）
        try:
            return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
        except Exception:
            return False
    
    def hash_password(self, password: str) -> str:
        """加密密码 - bcrypt限制密码长度为72字节"""
        # bcrypt限制密码长度为72字节，超过部分会被忽略
        password = password[:72]
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """创建访问令牌"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.now() + expires_delta
        else:
            expire = datetime.now() + timedelta(minutes=app_config.ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, app_config.SECRET_KEY, algorithm=app_config.JWT_ALGORITHM)
        
        return encoded_jwt
    
    def decode_access_token(self, token: str) -> Optional[Dict[str, Any]]:
        """解码访问令牌"""
        try:
            payload = jwt.decode(token, app_config.SECRET_KEY, algorithms=[app_config.JWT_ALGORITHM])
            return payload
        except JWTError:
            return None
    
    def authenticate_user(self, username: str, password: str, role: str) -> Optional[User]:
        """验证用户身份并检查角色"""
        user = self.db.query(User).filter(User.username == username).first()
        
        if not user or not self.verify_password(password, user.password_hash):
            return None
        
        # 验证角色是否匹配
        if user.role != role:
            return None
        
        return user
    
    def register_user(self, user_create: UserCreate) -> Optional[User]:
        """注册新用户"""
        existing_user = self.db.query(User).filter(User.username == user_create.username).first()
        if existing_user:
            return None
        
        hashed_password = self.hash_password(user_create.password)
        user = User(
            username=user_create.username,
            password_hash=hashed_password,
            nickname=user_create.nickname,
            role='user'  # 默认注册为普通用户
        )
        
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        return user
    
    def get_current_user(self, token: str) -> Optional[User]:
        """获取当前用户"""
        payload = self.decode_access_token(token)
        
        if not payload or "sub" not in payload:
            return None
        
        user_id = payload["sub"]
        user = self.db.query(User).filter(User.user_id == user_id).first()
        
        return user
    
    def login(self, login_data: UserLogin) -> Optional[Token]:
        """用户登录"""
        user = self.authenticate_user(login_data.username, login_data.password, login_data.role)
        
        if not user:
            return None
        
        access_token = self.create_access_token(
            data={"sub": str(user.user_id), "username": user.username}
        )
        
        from models import UserResponse
        
        return Token(
            access_token=access_token,
            token_type="bearer",
            user=UserResponse(
                user_id=user.user_id,
                username=user.username,
                nickname=user.nickname,
                avatar_url=user.avatar_url,
                role=user.role,
                created_at=user.created_at,
                last_login=user.last_login
            )
        )
    
    def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        """修改用户密码"""
        user = self.db.query(User).filter(User.user_id == user_id).first()
        
        if not user:
            return False
        
        # 验证旧密码
        if not self.verify_password(old_password, user.password_hash):
            return False
        
        # 更新新密码
        user.password_hash = self.hash_password(new_password)
        user.updated_at = datetime.now()
        
        self.db.commit()
        self.db.refresh(user)
        
        return True
