
"""
公共模块
包含常量定义、依赖注入工具等
"""
from .constants import (
    UserRole,
    Permission,
    ROLE_PERMISSIONS,
    get_role_permissions,
    has_permission,
    role_has_any_permission,
    role_has_all_permissions,
)
from .dependencies import (
    get_current_user,
    require_role,
    require_permission,
    require_any_role,
    require_any_permission,
    admin_only,
    optional_current_user,
)

__all__ = [
    "UserRole",
    "Permission",
    "ROLE_PERMISSIONS",
    "get_role_permissions",
    "has_permission",
    "role_has_any_permission",
    "role_has_all_permissions",
    "get_current_user",
    "require_role",
    "require_permission",
    "require_any_role",
    "require_any_permission",
    "admin_only",
    "optional_current_user",
]
