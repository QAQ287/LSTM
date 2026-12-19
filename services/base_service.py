"""
服务层抽象基类
定义服务接口，实现依赖倒置原则
"""
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime


class IPredictionService(ABC):
    """预测服务接口"""
    
    @abstractmethod
    def initialize(self) -> None:
        """初始化服务"""
        pass
    
    @abstractmethod
    def predict(self, input_data: Dict[str, List[float]], 
                prediction_horizon: int = 4, 
                model_type: str = "ensemble",
                start_time: Optional[str] = None) -> Dict[str, Any]:
        """执行预测"""
        pass
    
    @abstractmethod
    def is_initialized(self) -> bool:
        """检查服务是否已初始化"""
        pass
    
    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """获取服务状态"""
        pass

    @abstractmethod
    def reload_data(self) -> Dict[str, Any]:
        """重新加载历史数据"""
        pass


class IDataService(ABC):
    """数据服务接口"""
    
    @abstractmethod
    def get_traffic_stats(self, hours: int = 24) -> Dict[str, Any]:
        """获取交通统计数据"""
        pass
    
    @abstractmethod
    def get_flow_trend(self, section_id: Optional[int] = None, hours: int = 24) -> Dict[str, Any]:
        """获取流量趋势"""
        pass
    
    @abstractmethod
    def get_section_info(self, section_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """获取路段信息"""
        pass
    
    @abstractmethod
    def get_monitor_points(self) -> List[Dict[str, Any]]:
        """获取监控点信息"""
        pass
    
    @abstractmethod
    def add_traffic_data(self, data: List[Dict[str, Any]]) -> int:
        """添加交通数据"""
        pass
    
    @abstractmethod
    def get_traffic_data_by_time_range(self, start_time: str, prediction_horizon: int) -> List[Dict[str, Any]]:
        """根据时间范围获取真实流量数据"""
        pass
    
    @abstractmethod
    def get_historical_data_before(self, start_time: str, history_hours: int = 12) -> List[Dict[str, Any]]:
        """获取指定时间之前的历史数据（用于预测输入）"""
        pass


class IAuthService(ABC):
    """认证服务接口"""
    
    @abstractmethod
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        pass
    
    @abstractmethod
    def hash_password(self, password: str) -> str:
        """加密密码"""
        pass
    
    @abstractmethod
    def create_access_token(self, data: Dict[str, Any], expires_delta: Optional[int] = None) -> str:
        """创建访问令牌"""
        pass
    
    @abstractmethod
    def decode_access_token(self, token: str) -> Optional[Dict[str, Any]]:
        """解码访问令牌"""
        pass
    
    @abstractmethod
    def authenticate_user(self, username: str, password: str, role: str) -> Optional[Dict[str, Any]]:
        """验证用户身份"""
        pass
    
    @abstractmethod
    def register_user(self, user_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """注册用户"""
        pass
    
    @abstractmethod
    def login(self, username: str, password: str, role: str) -> Optional[Dict[str, Any]]:
        """用户登录"""
        pass


class ITrafficRepository(ABC):
    """交通数据仓储接口"""
    
    @abstractmethod
    def get_traffic_flow_by_section(self, section_id: int, start_time: datetime = None, 
                                    end_time: datetime = None) -> List[Dict[str, Any]]:
        """获取路段流量数据"""
        pass
    
    @abstractmethod
    def get_traffic_stats(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """获取交通统计"""
        pass
    
    @abstractmethod
    def add_traffic_flow(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """添加流量数据"""
        pass
    
    @abstractmethod
    def get_all_sections(self) -> List[Dict[str, Any]]:
        """获取所有路段"""
        pass
    
    @abstractmethod
    def get_section_by_id(self, section_id: int) -> Optional[Dict[str, Any]]:
        """获取路段信息"""
        pass


class IPredictionResultService(ABC):
    """预测结果管理服务接口"""
    
    @abstractmethod
    def save_prediction_results(
        self,
        request_id: int,
        section_id: int,
        prediction_data: Dict[str, Any],
        confidence_level: float = 0.95,
        actual_flows: Optional[List[Optional[int]]] = None,
        error_rates: Optional[List[Optional[float]]] = None,
        accuracies: Optional[List[Optional[float]]] = None
    ) -> int:
        """保存预测结果"""
        pass
    
    @abstractmethod
    def get_prediction_batches(
        self,
        section_id: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        model_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """查询预测批次"""
        pass
    
    @abstractmethod
    def get_prediction_results(
        self,
        batch_id: Optional[int] = None,
        section_id: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        verified_only: bool = False,
        page: int = 1,
        page_size: int = 100
    ) -> Dict[str, Any]:
        """查询预测结果"""
        pass
    
    @abstractmethod
    def verify_prediction_results(
        self,
        batch_id: Optional[int] = None,
        section_id: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """验证预测结果"""
        pass
    
    @abstractmethod
    def get_prediction_accuracy_stats(
        self,
        section_id: Optional[int] = None,
        model_type: Optional[str] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """获取预测准确率统计"""
        pass


class IUserRepository(ABC):
    """用户数据仓储接口"""
    
    @abstractmethod
    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """获取用户"""
        pass
    
    @abstractmethod
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """根据用户名获取用户"""
        pass
    
    @abstractmethod
    def add_user(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """添加用户"""
        pass
    
    @abstractmethod
    def update_user(self, user_id: int, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """更新用户"""
        pass
    
    @abstractmethod
    def add_operation_log(self, user_id: int, operation: str, detail: str = "") -> None:
        """添加操作日志"""
        pass
