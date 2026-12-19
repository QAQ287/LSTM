"""
服务容器模块
实现依赖注入，管理服务实例的创建和注入
"""
from typing import Callable, Dict, Type, Any
from sqlalchemy.orm import Session
from fastapi import Depends

from .prediction_service import PredictionService, IPredictionService, prediction_service as _ps_singleton
from .data_service import DataService, IDataService
from .auth_service import AuthService, IAuthService
from .prediction_result_service import PredictionResultService, IPredictionResultService

from repositories.traffic_repository import TrafficRepository, ITrafficRepository
from repositories.user_repository import UserRepository, IUserRepository

from database import get_db


class ServiceContainer:
    """服务容器类"""
    
    def __init__(self):
        self._services: Dict[Type, Any] = {}
        self._factories: Dict[Type, Callable] = {}
        
        # 注册服务工厂
        self._register_factories()
    
    def _register_factories(self):
        """注册服务工厂"""
        # 预测服务（单例）
        self._factories[IPredictionService] = lambda: PredictionService()
        
        # 预测结果服务（每次请求创建新实例）
        self._factories[IPredictionResultService] = lambda: PredictionResultService()
        
        # 数据服务（每次请求创建新实例）
        self._factories[IDataService] = lambda db: DataService(db)
        
        # 认证服务（每次请求创建新实例）
        self._factories[IAuthService] = lambda db: AuthService(db)
        
        # 仓储服务
        self._factories[ITrafficRepository] = lambda db: TrafficRepository(db)
        self._factories[IUserRepository] = lambda db: UserRepository(db)
    
    def get_service(self, service_type: Type, db: Session = None) -> Any:
        """获取服务实例"""
        # 单例服务
        if service_type == IPredictionService:
            if IPredictionService not in self._services:
                self._services[IPredictionService] = self._factories[IPredictionService]()
            return self._services[IPredictionService]
        
        # 预测结果服务（不需要db）
        if service_type == IPredictionResultService:
            return self._factories[service_type]()
        
        # 需要数据库会话的服务
        if db is not None:
            return self._factories[service_type](db)
        
        raise ValueError(f"服务 {service_type} 需要数据库会话")
    
    def initialize_services(self):
        """初始化所有单例服务"""
        # 初始化预测服务
        prediction_service = self.get_service(IPredictionService)
        prediction_service.initialize()


# 全局服务容器实例
service_container = ServiceContainer()


# FastAPI依赖注入函数
def get_prediction_service() -> IPredictionService:
    """获取预测服务（使用模块级单例）"""
    return _ps_singleton


def get_data_service(db: Session = Depends(get_db)) -> IDataService:
    """获取数据服务"""
    return service_container.get_service(IDataService, db)


def get_auth_service(db: Session = Depends(get_db)) -> IAuthService:
    """获取认证服务"""
    return service_container.get_service(IAuthService, db)


def get_prediction_result_service() -> IPredictionResultService:
    """获取预测结果服务"""
    return service_container.get_service(IPredictionResultService)


def get_traffic_repository(db: Session = Depends(get_db)) -> ITrafficRepository:
    """获取交通仓储"""
    return service_container.get_service(ITrafficRepository, db)


def get_user_repository(db: Session) -> IUserRepository:
    """获取用户仓储"""
    return service_container.get_service(IUserRepository, db)


def initialize_all_services():
    """初始化所有服务"""
    _ps_singleton.initialize()
