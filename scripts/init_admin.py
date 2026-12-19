
"""
初始化管理员用户脚本
创建默认的 admin 用户
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import db
from models.orm import User
from auth import hash_password
from common.constants import UserRole


def init_admin_user(
    username: str = "admin",
    password: str = "admin123",
    nickname: str = "系统管理员"
):
    """
    初始化管理员用户
    
    Args:
        username: 用户名
        password: 密码
        nickname: 昵称
    """
    session = db.get_session()
    try:
        # 检查是否已存在
        existing = session.query(User).filter(User.username == username).first()
        if existing:
            print(f"用户 '{username}' 已存在，跳过创建")
            if existing.role != UserRole.ADMIN.value:
                print(f"更新角色为 {UserRole.ADMIN.value}")
                existing.role = UserRole.ADMIN.value
                session.commit()
            return existing
        
        # 创建新用户
        hashed_pw, salt = hash_password(password)
        admin_user = User(
            username=username,
            password_hash=hashed_pw,
            role=UserRole.ADMIN.value,
            nickname=nickname,
            is_active=True
        )
        
        session.add(admin_user)
        session.commit()
        session.refresh(admin_user)
        
        print("=" * 60)
        print("✅ 管理员用户创建成功！")
        print("=" * 60)
        print(f"  用户名: {username}")
        print(f"  密码: {password}")
        print(f"  角色: {UserRole.ADMIN.value}")
        print(f"  昵称: {nickname}")
        print("=" * 60)
        print("⚠️  请务必在首次登录后修改默认密码！")
        
        return admin_user
    
    except Exception as e:
        session.rollback()
        print(f"❌ 创建失败: {e}")
        raise
    finally:
        session.close()


def init_analyst_user(
    username: str = "analyst",
    password: str = "analyst123",
    nickname: str = "普通用户"
):
    """初始化普通用户"""
    session = db.get_session()
    try:
        existing = session.query(User).filter(User.username == username).first()
        if existing:
            print(f"用户 '{username}' 已存在")
            # 确保角色为 user
            if existing.role != UserRole.USER.value:
                existing.role = UserRole.USER.value
                session.commit()
            return existing
        
        hashed_pw, salt = hash_password(password)
        analyst_user = User(
            username=username,
            password_hash=hashed_pw,
            role=UserRole.USER.value,
            nickname=nickname,
            is_active=True
        )
        
        session.add(analyst_user)
        session.commit()
        session.refresh(analyst_user)
        
        print(f"\n✅ 普通用户创建成功: {username}/{password}")
        return analyst_user
    except Exception as e:
        session.rollback()
        print(f"❌ 创建用户失败: {e}")
        raise
    finally:
        session.close()


def init_demo_user(
    username: str = "user",
    password: str = "user123",
    nickname: str = "普通用户"
):
    """初始化普通用户"""
    session = db.get_session()
    try:
        existing = session.query(User).filter(User.username == username).first()
        if existing:
            print(f"用户 '{username}' 已存在")
            return existing
        
        hashed_pw, salt = hash_password(password)
        demo_user = User(
            username=username,
            password_hash=hashed_pw,
            role=UserRole.USER.value,
            nickname=nickname,
            is_active=True
        )
        
        session.add(demo_user)
        session.commit()
        session.refresh(demo_user)
        
        print(f"\n✅ 普通用户创建成功: {username}/{password}")
        return demo_user
    except Exception as e:
        session.rollback()
        print(f"❌ 创建用户失败: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    print("正在初始化用户...")
    
    # 创建管理员
    init_admin_user()
    
    # 创建示例用户
    init_analyst_user()
    init_demo_user()
    
    print("\n✅ 用户初始化完成！")
