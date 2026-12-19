
"""
常量定义模块
- 用户角色
- 权限定义
- 其他系统常量
"""
from enum import Enum


class UserRole(str, Enum):
    """用户角色枚举"""
    ADMIN = "admin"
    USER = "user"


class Permission(str, Enum):
    """权限枚举"""
    # 用户管理
    USER_VIEW = "user:view"
    USER_CREATE = "user:create"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    
    # 数据管理
    DATA_VIEW = "data:view"
    DATA_UPLOAD = "data:upload"
    DATA_DELETE = "data:delete"
    DATA_EXPORT = "data:export"
    
    # 预测
    PREDICTION_RUN = "prediction:run"
    PREDICTION_HISTORY = "prediction:history"
    
    # 模型管理
    MODEL_VIEW = "model:view"
    MODEL_TRAIN = "model:train"
    MODEL_DEPLOY = "model:deploy"
    MODEL_DELETE = "model:delete"
    
    # 系统管理
    SYSTEM_CONFIG = "system:config"
    SYSTEM_LOGS = "system:logs"
    SYSTEM_BACKUP = "system:backup"


# 角色-权限映射表
ROLE_PERMISSIONS = {
    UserRole.ADMIN: [
        Permission.USER_VIEW,
        Permission.USER_CREATE,
        Permission.USER_UPDATE,
        Permission.USER_DELETE,
        Permission.DATA_VIEW,
        Permission.DATA_UPLOAD,
        Permission.DATA_DELETE,
        Permission.DATA_EXPORT,
        Permission.PREDICTION_RUN,
        Permission.PREDICTION_HISTORY,
        Permission.MODEL_VIEW,
        Permission.MODEL_TRAIN,
        Permission.MODEL_DEPLOY,
        Permission.MODEL_DELETE,
        Permission.SYSTEM_CONFIG,
        Permission.SYSTEM_LOGS,
        Permission.SYSTEM_BACKUP,
    ],
    UserRole.USER: [
        Permission.DATA_VIEW,
        Permission.PREDICTION_RUN,
        Permission.PREDICTION_HISTORY,
        Permission.MODEL_VIEW,
    ],
}


def get_role_permissions(role: str) -> list[Permission]:
    """获取角色的权限列表"""
    if role in ROLE_PERMISSIONS:
        return ROLE_PERMISSIONS[role]
    return ROLE_PERMISSIONS[UserRole.USER]


def has_permission(role: str, permission: Permission) -> bool:
    """检查角色是否有指定权限"""
    role_perms = get_role_permissions(role)
    return permission in role_perms


def role_has_any_permission(role: str, permissions: list[Permission]) -> bool:
    """检查角色是否有任一权限"""
    role_perms = get_role_permissions(role)
    for p in permissions:
        if p in role_perms:
            return True
    return False


def role_has_all_permissions(role: str, permissions: list[Permission]) -> bool:
    """检查角色是否有所有权限"""
    role_perms = get_role_permissions(role)
    for p in permissions:
        if p not in role_perms:
            return False
    return True


# 最小权限用户配置
MIN_REQUIRED_ADMIN_USERNAME = "admin"
MIN_REQUIRED_ADMIN_PASSWORD = "admin123"
