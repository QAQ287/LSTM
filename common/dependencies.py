
"""
依赖注入工具模块
- 获取当前用户
- 权限检查
- 角色验证
"""
from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional

from auth import decode_access_token
from models.orm import User
from database import get_db
from common.constants import UserRole, Permission, has_permission


def get_current_user(
    token: str,
    db: Session = Depends(get_db)
) -> User:
    """
    从token获取当前用户
    失败抛出 401 异常
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无法验证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = decode_access_token(token)
    if not payload:
        raise credentials_exception
    
    user_id: Optional[int] = payload.get("user_id")
    if not user_id:
        raise credentials_exception
    
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="用户已被禁用"
        )
    
    return user


def require_role(required_role: UserRole):
    """
    角色检查依赖
    用法: current_user: User = Depends(require_role(UserRole.ADMIN))
    """
    def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        if current_user.role != required_role.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"需要 {required_role.value} 权限"
            )
        return current_user
    return role_checker


def require_permission(required_permission: Permission):
    """
    权限检查依赖
    用法: current_user: User = Depends(require_permission(Permission.USER_DELETE))
    """
    def permission_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        if not has_permission(current_user.role, required_permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"需要 {required_permission.value} 权限"
            )
        return current_user
    return permission_checker


def require_any_role(roles: list[UserRole]):
    """
    检查是否有任一角色
    """
    def role_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        role_values = [r.value for r in roles]
        if current_user.role not in role_values:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="权限不足"
            )
        return current_user
    return role_checker


def require_any_permission(permissions: list[Permission]):
    """
    检查是否有任一权限
    """
    def permission_checker(
        current_user: User = Depends(get_current_user)
    ) -> User:
        for permission in permissions:
            if has_permission(current_user.role, permission):
                return current_user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="权限不足"
        )
    return permission_checker


def admin_only(current_user: User = Depends(get_current_user)) -> User:
    """
    仅管理员可用的依赖
    """
    if current_user.role != UserRole.ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="需要管理员权限"
        )
    return current_user


def optional_current_user(
    token: Optional[str] = None,
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    可选的当前用户（不强制登录）
    """
    if not token:
        return None
    
    try:
        return get_current_user(token, db)
    except HTTPException:
        return None
