# models/orm.py - 数据库ORM模型定义
# 包含所有数据库表的实体定义和Pydantic数据模型
# 字段注释遵循统一规范，确保前后端数据结构一致

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON, DECIMAL, BIGINT, BigInteger, Index
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime as dt


# ============================================
# 数据库表实体模型（SQLAlchemy ORM）
# ============================================

class User(Base):
    """用户表 - 存储系统用户信息"""
    __tablename__ = 'users'

    user_id = Column(Integer, primary_key=True, autoincrement=True, comment='用户ID（主键）')
    username = Column(String(50), unique=True, nullable=False, comment='用户名（唯一标识）')
    password_hash = Column(String(255), nullable=False, comment='密码哈希值（BCrypt加密）')
    role = Column(String(20), default='user', comment='角色：admin/admin_user/user/analyst')
    avatar_url = Column(String(255), comment='头像URL地址')
    nickname = Column(String(50), comment='用户昵称/显示名')
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')
    is_active = Column(Boolean, default=True, comment='是否激活状态')
    last_login = Column(DateTime, comment='最后登录时间')

    # 关联关系
    prediction_requests = relationship('PredictionRequest', back_populates='user')
    operation_logs = relationship('OperationLog', back_populates='user')


class OperationLog(Base):
    """操作日志表 - 记录系统用户操作"""
    __tablename__ = 'operation_logs'

    log_id = Column(BIGINT, primary_key=True, autoincrement=True, comment='日志ID（主键）')
    user_id = Column(Integer, ForeignKey('users.user_id'), comment='操作用户ID（外键关联users表）')
    operation = Column(String(100), nullable=False, comment='操作类型（如：create/update/delete/login）')
    module = Column(String(50), comment='操作模块（如：prediction/data/user）')
    description = Column(Text, comment='操作描述详情')
    ip_address = Column(String(50), comment='操作IP地址')
    user_agent = Column(String(500), comment='浏览器User-Agent')
    request_method = Column(String(10), comment='HTTP请求方法（GET/POST/PUT/DELETE）')
    request_url = Column(String(500), comment='请求URL')
    response_status = Column(Integer, comment='响应状态码')
    execution_time = Column(Integer, comment='执行耗时（毫秒）')
    created_at = Column(DateTime, default=datetime.utcnow, comment='日志创建时间')

    # 关联关系
    user = relationship('User', back_populates='operation_logs')


class SystemConfig(Base):
    """系统配置表 - 存储系统运行参数"""
    __tablename__ = 'system_config'

    config_id = Column(Integer, primary_key=True, autoincrement=True, comment='配置ID（主键）')
    config_key = Column(String(100), unique=True, nullable=False, comment='配置键名（唯一）')
    config_value = Column(Text, comment='配置值')
    config_type = Column(String(20), default='string', comment='配置类型：string/number/boolean/json')
    description = Column(String(255), comment='配置项描述')
    is_system = Column(Boolean, default=False, comment='是否系统配置（不可删除）')
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')


class MonitorPoint(Base):
    """监测点位表 - 存储交通监测点信息"""
    __tablename__ = 'monitor_points'

    point_id = Column(Integer, primary_key=True, autoincrement=True, comment='点位ID（主键）')
    point_name = Column(String(100), nullable=False, comment='监测点名称')
    location = Column(String(200), comment='地理位置描述')
    monitor_type = Column(String(20), comment='监测类型：video/magnetic/radar/loop')
    latitude = Column(DECIMAL(10, 7), comment='纬度坐标')
    longitude = Column(DECIMAL(10, 7), comment='经度坐标')
    status = Column(Boolean, default=True, comment='状态：启用(True)/停用(False)')
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')


class RoadSection(Base):
    """路段信息表 - 存储城市道路路段信息"""
    __tablename__ = 'road_sections'

    section_id = Column(Integer, primary_key=True, autoincrement=True, comment='路段ID（主键）')
    section_name = Column(String(100), unique=True, nullable=False, comment='路段名称（唯一标识）')
    road_name = Column(String(100), comment='所属道路名称')
    start_point = Column(String(200), comment='路段起点描述')
    end_point = Column(String(200), comment='路段终点描述')
    length = Column(DECIMAL(8, 2), comment='路段长度（公里）')
    lanes = Column(Integer, comment='车道数量')
    speed_limit = Column(Integer, comment='限速（km/h）')
    latitude_start = Column(DECIMAL(10, 7), comment='起点纬度')
    longitude_start = Column(DECIMAL(10, 7), comment='起点经度')
    latitude_end = Column(DECIMAL(10, 7), comment='终点纬度')
    longitude_end = Column(DECIMAL(10, 7), comment='终点经度')
    status = Column(String(20), default='正常', comment='路段状态：正常/施工/管制')
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')


class TrafficFlowData(Base):
    """交通流量数据表 - LSTM模型的核心输入数据源"""
    __tablename__ = 'traffic_flow_data'

    data_id = Column(BigInteger, primary_key=True, autoincrement=True, comment='数据ID（主键）')
    section_id = Column(Integer, ForeignKey('road_sections.section_id', ondelete='CASCADE'), index=True, comment='路段ID（外键关联road_sections表）')
    timestamp = Column(DateTime, nullable=False, index=True, comment='数据采集时间戳')

    # 核心交通指标
    flow_volume = Column(Integer, comment='车流量（辆/时段）')
    avg_speed = Column(DECIMAL(8, 2), comment='平均车速（km/h）')
    occupancy_rate = Column(DECIMAL(5, 2), comment='道路占有率（%）')
    vehicle_count = Column(Integer, comment='车辆总数')
    avg_headway = Column(DECIMAL(6, 2), comment='平均车头时距（秒）')
    congestion_index = Column(DECIMAL(4, 2), comment='拥堵指数（1-10）')
    
    # 外部影响因素
    weather_condition = Column(String(50), comment='天气状况（晴/阴/雨/雪）')
    temperature = Column(DECIMAL(5, 2), comment='温度（℃）')
    
    # 时间特征标记
    is_holiday = Column(Boolean, default=False, comment='是否节假日')
    is_weekend = Column(Boolean, default=False, comment='是否周末')
    is_peak_hour = Column(Boolean, default=False, comment='是否高峰时段')
    day_of_week = Column(Integer, comment='星期几（0-6，周一为0）')
    time_period = Column(String(20), comment='时段划分（早高峰/平峰/晚高峰/夜间）')
    
    # 数据质量标记
    data_quality = Column(String(20), default='good', comment='数据质量：good/medium/bad')
    created_at = Column(DateTime, default=datetime.utcnow, comment='入库时间')

    __table_args__ = (
        Index('idx_section_timestamp', 'section_id', 'timestamp'),
        Index('idx_timestamp', 'timestamp'),
    )


class LSTMModel(Base):
    """LSTM模型版本表 - 存储训练好的模型元信息"""
    __tablename__ = 'lstm_models'

    model_id = Column(Integer, primary_key=True, autoincrement=True, comment='模型ID（主键）')
    model_name = Column(String(100), nullable=False, comment='模型名称')
    version = Column(String(20), nullable=False, comment='模型版本号')

    # 架构参数
    architecture = Column(String(50), default='LSTM', comment='模型架构：LSTM/GRU/Ensemble')
    input_features = Column(JSON, comment='输入特征列表（JSON格式）')
    output_feature = Column(String(50), comment='输出特征名称')
    sequence_length = Column(Integer, comment='输入序列长度')
    hidden_size = Column(Integer, comment='隐藏层神经元数量')
    num_layers = Column(Integer, comment='网络层数')
    dropout_rate = Column(DECIMAL(3, 2), comment='Dropout比率')

    # 训练参数
    training_samples = Column(Integer, comment='训练样本数量')
    training_epochs = Column(Integer, comment='训练轮数')
    batch_size = Column(Integer, comment='批处理大小')
    learning_rate = Column(DECIMAL(10, 6), comment='学习率')
    optimizer = Column(String(50), comment='优化器类型')

    # 模型文件信息
    model_file_path = Column(String(255), comment='模型文件路径')
    total_parameters = Column(Integer, comment='模型参数总数')

    # 状态信息
    status = Column(String(20), default='active', comment='状态：active/inactive/deprecated')
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')
    description = Column(Text, comment='模型描述说明')

    __table_args__ = (
        Index('uk_model_version', 'model_name', 'version', unique=True),
    )


class TrainingHistory(Base):
    """模型训练历史表 - 记录每轮训练的损失值"""
    __tablename__ = 'training_history'

    history_id = Column(Integer, primary_key=True, autoincrement=True, comment='记录ID（主键）')
    model_id = Column(Integer, ForeignKey('lstm_models.model_id', ondelete='CASCADE'), index=True, comment='模型ID（外键关联lstm_models表）')
    epoch = Column(Integer, nullable=False, comment='训练轮次')

    train_loss = Column(DECIMAL(10, 6), comment='训练损失')
    val_loss = Column(DECIMAL(10, 6), comment='验证损失')
    learning_rate = Column(DECIMAL(10, 8), comment='当前学习率')
    duration_seconds = Column(Integer, comment='本轮耗时（秒）')

    created_at = Column(DateTime, default=datetime.utcnow, comment='记录时间')

    __table_args__ = (
        Index('uk_model_epoch', 'model_id', 'epoch', unique=True),
    )


class ModelEvaluation(Base):
    """模型评估指标表 - 存储模型在不同数据集上的评估结果"""
    __tablename__ = 'model_evaluation'

    evaluation_id = Column(Integer, primary_key=True, autoincrement=True, comment='评估ID（主键）')
    model_id = Column(Integer, ForeignKey('lstm_models.model_id', ondelete='CASCADE'), index=True, comment='模型ID（外键关联lstm_models表）')
    dataset_type = Column(String(20), nullable=False, comment='数据集类型：train/validation/test')
    model_name = Column(String(100), comment='模型名称')
    model_version = Column(String(20), comment='模型版本')

    # 主要评估指标
    mse = Column(DECIMAL(12, 6), comment='均方误差（Mean Squared Error）')
    rmse = Column(DECIMAL(12, 6), comment='均方根误差（Root Mean Squared Error）')
    mae = Column(DECIMAL(12, 6), comment='平均绝对误差（Mean Absolute Error）')
    r2_score = Column(DECIMAL(10, 6), comment='决定系数（R² Score）')
    mape = Column(DECIMAL(10, 4), comment='平均绝对百分比误差（Mean Absolute Percentage Error）')
    
    # 扩展评估指标
    mase = Column(DECIMAL(10, 6), comment='平均绝对标度误差（Mean Absolute Scaled Error）')
    smape = Column(DECIMAL(10, 4), comment='对称平均绝对百分比误差（Symmetric MAPE）')
    explained_variance = Column(DECIMAL(10, 6), comment='解释方差（Explained Variance）')
    max_error = Column(DECIMAL(12, 6), comment='最大误差（Max Error）')
    median_absolute_error = Column(DECIMAL(12, 6), comment='中位数绝对误差（Median Absolute Error）')
    mean_error = Column(DECIMAL(12, 6), comment='预测误差均值（偏差）')
    std_error = Column(DECIMAL(12, 6), comment='预测误差标准差')

    # 数据集信息
    sample_count = Column(Integer, comment='评估样本数量')
    input_features = Column(JSON, comment='输入特征列表（JSON格式）')
    target_feature = Column(String(50), comment='目标特征名称')
    
    # 评估配置
    confidence_level = Column(DECIMAL(5, 4), default=0.95, comment='置信水平')
    prediction_horizon = Column(Integer, comment='预测步长')
    
    # 评估环境信息
    device = Column(String(20), comment='评估设备：cpu/gpu')
    evaluation_duration_ms = Column(Integer, comment='评估耗时（毫秒）')
    
    # 状态和备注
    status = Column(String(20), default='completed', comment='评估状态：completed/failed/running')
    error_message = Column(Text, comment='错误信息')
    notes = Column(Text, comment='备注说明')
    
    evaluation_date = Column(DateTime, default=datetime.utcnow, comment='评估日期')
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')

    __table_args__ = (
        Index('idx_model_dataset', 'model_id', 'dataset_type'),
        Index('idx_evaluation_date', 'evaluation_date'),
    )


class PredictionRequest(Base):
    """预测请求表 - 记录预测任务请求"""
    __tablename__ = 'prediction_requests'

    request_id = Column(Integer, primary_key=True, autoincrement=True, comment='请求ID（主键）')
    section_id = Column(Integer, ForeignKey('road_sections.section_id', ondelete='SET NULL'), index=True, comment='路段ID（外键关联road_sections表）')
    model_id = Column(Integer, ForeignKey('lstm_models.model_id', ondelete='SET NULL'), comment='使用的模型ID（外键关联lstm_models表）')

    request_type = Column(String(20), default='single', comment='请求类型：single/batch')
    input_sequence_json = Column(JSON, comment='输入序列数据（JSON格式）')
    sequence_length = Column(Integer, comment='输入序列长度')
    prediction_horizon = Column(Integer, comment='预测步长')

    status = Column(String(20), default='pending', index=True, comment='状态：pending/running/completed/failed')
    created_at = Column(DateTime, default=datetime.utcnow, index=True, comment='创建时间')
    processed_at = Column(DateTime, comment='处理完成时间')
    processing_time_ms = Column(Integer, comment='处理耗时（毫秒）')
    error_message = Column(Text, comment='错误信息')

    user_id = Column(Integer, ForeignKey('users.user_id'), comment='发起请求的用户ID')
    user = relationship('User', back_populates='prediction_requests')


class PredictionResult(Base):
    """预测结果表 - 存储单个时间点的预测结果"""
    __tablename__ = 'prediction_results'

    result_id = Column(Integer, primary_key=True, autoincrement=True, comment='结果ID（主键）')
    request_id = Column(Integer, ForeignKey('prediction_requests.request_id', ondelete='CASCADE'), index=True, comment='请求ID（外键关联prediction_requests表）')
    section_id = Column(Integer, ForeignKey('road_sections.section_id', ondelete='CASCADE'), index=True, comment='路段ID（外键关联road_sections表）')
    
    # 预测时间点
    prediction_timestamp = Column(DateTime, nullable=False, index=True, comment='预测的时间点')
    
    # 预测值
    predicted_flow = Column(Integer, comment='预测车流量')
    predicted_speed = Column(DECIMAL(8, 2), comment='预测车速')
    confidence_lower = Column(Integer, comment='置信区间下限')
    confidence_upper = Column(Integer, comment='置信区间上限')
    confidence_level = Column(DECIMAL(5, 4), default=0.95, comment='置信水平')
    
    # 实际值（验证后填充）
    actual_flow = Column(Integer, comment='实际车流量')
    actual_speed = Column(DECIMAL(8, 2), comment='实际车速')
    
    # 误差指标
    prediction_error = Column(DECIMAL(10, 2), comment='预测绝对误差')
    prediction_error_percent = Column(DECIMAL(8, 4), comment='预测相对误差（%）')
    prediction_accuracy = Column(DECIMAL(6, 4), comment='预测准确率（%）')
    
    # 模型信息
    model_type = Column(String(50), comment='模型类型')
    model_version = Column(String(50), comment='模型版本')
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')
    verified_at = Column(DateTime, comment='验证时间')
    
    __table_args__ = (
        Index('idx_request_timestamp', 'request_id', 'prediction_timestamp'),
        Index('idx_section_timestamp', 'section_id', 'prediction_timestamp'),
    )


class UploadedFile(Base):
    """上传文件表 - 存储用户上传的文件信息"""
    __tablename__ = 'uploaded_files'

    file_id = Column(String(36), primary_key=True, comment='文件ID（UUID）')
    file_name = Column(String(255), nullable=False, comment='原始文件名')
    file_path = Column(String(500), comment='文件存储路径')
    file_size = Column(BIGINT, comment='文件大小（字节）')
    file_type = Column(String(50), comment='文件类型')
    status = Column(String(20), default='uploaded', comment='状态：uploaded/processed/deleted')
    record_count = Column(Integer, default=0, comment='文件记录数')
    time_span = Column(String(100), comment='时间范围')
    upload_time = Column(DateTime, default=datetime.utcnow, comment='上传时间')
    processed_at = Column(DateTime, comment='处理时间')
    created_at = Column(DateTime, default=datetime.utcnow, comment='创建时间')

    __table_args__ = (
        Index('idx_upload_time', 'upload_time'),
        Index('idx_status', 'status'),
    )


class PredictionBatch(Base):
    """预测批次表 - 存储一次预测请求的全部结果汇总"""
    __tablename__ = 'prediction_batches'
    
    batch_id = Column(Integer, primary_key=True, autoincrement=True, comment='批次ID（主键）')
    request_id = Column(Integer, ForeignKey('prediction_requests.request_id', ondelete='CASCADE'), unique=True, index=True, comment='请求ID（外键关联prediction_requests表）')
    section_id = Column(Integer, ForeignKey('road_sections.section_id', ondelete='CASCADE'), index=True, comment='路段ID（外键关联road_sections表）')
    
    # 预测配置
    model_type = Column(String(50), comment='模型类型')
    prediction_horizon = Column(Integer, comment='预测步数')
    confidence_level = Column(DECIMAL(5, 4), default=0.95, comment='置信水平')
    start_time = Column(DateTime, comment='预测起始时间')
    end_time = Column(DateTime, comment='预测结束时间')
    
    # 批次统计
    total_predictions = Column(Integer, comment='预测总数')
    avg_predicted_flow = Column(DECIMAL(10, 2), comment='平均预测流量')
    max_predicted_flow = Column(Integer, comment='最大预测流量')
    min_predicted_flow = Column(Integer, comment='最小预测流量')
    
    # 状态
    status = Column(String(20), default='pending', comment='状态：pending/completed/verified')
    verified_count = Column(Integer, default=0, comment='已验证数量')
    avg_accuracy = Column(DECIMAL(6, 4), comment='平均准确率')
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True, comment='创建时间')
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment='更新时间')


# ============================================
# Pydantic数据模型（前后端数据传输）
# ============================================

class UserCreate(BaseModel):
    """用户创建请求模型"""
    username: str
    password: str
    nickname: Optional[str] = None

    class Config:
        orm_mode = True


class UserLogin(BaseModel):
    """用户登录请求模型"""
    username: str
    password: str
    role: str


class UserResponse(BaseModel):
    """用户信息响应模型"""
    user_id: int
    username: str
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str
    created_at: Optional[dt] = None
    last_login: Optional[dt] = None

    class Config:
        orm_mode = True


class UserProfileUpdate(BaseModel):
    """用户资料更新请求模型"""
    nickname: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        orm_mode = True


class PasswordChange(BaseModel):
    """密码修改请求模型"""
    old_password: str
    new_password: str


class Token(BaseModel):
    """JWT令牌响应模型"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class MonitorPointCreate(BaseModel):
    """监测点创建请求模型"""
    point_name: str
    location: Optional[str] = None
    monitor_type: Optional[str] = "video"
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    class Config:
        orm_mode = True


class MonitorPointUpdate(BaseModel):
    """监测点更新请求模型"""
    point_name: Optional[str] = None
    location: Optional[str] = None
    monitor_type: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: Optional[bool] = None

    class Config:
        orm_mode = True


class MonitorPointResponse(BaseModel):
    """监测点响应模型"""
    point_id: int
    point_name: str
    location: Optional[str] = None
    monitor_type: Optional[str] = None
    status: bool
    created_at: Optional[dt] = None

    class Config:
        orm_mode = True


class OperationLogResponse(BaseModel):
    """操作日志响应模型"""
    log_id: int
    user_id: Optional[int] = None
    operation: str
    module: Optional[str] = None
    description: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: Optional[dt] = None

    class Config:
        orm_mode = True


class RoadSectionResponse(BaseModel):
    """路段信息响应模型"""
    section_id: int
    section_name: str
    road_name: Optional[str] = None
    start_point: Optional[str] = None
    end_point: Optional[str] = None
    length: Optional[float] = None
    lanes: Optional[int] = None
    speed_limit: Optional[int] = None
    status: str
    created_at: Optional[dt] = None

    class Config:
        orm_mode = True


class TrafficFlowDataResponse(BaseModel):
    """交通流量数据响应模型"""
    data_id: int
    section_id: int
    timestamp: dt
    flow_volume: Optional[int] = None
    avg_speed: Optional[float] = None
    occupancy_rate: Optional[float] = None
    vehicle_count: Optional[int] = None
    congestion_index: Optional[float] = None
    weather_condition: Optional[str] = None
    is_weekend: bool
    is_peak_hour: bool
    time_period: Optional[str] = None
    data_quality: str

    class Config:
        orm_mode = True


class PredictionRequestResponse(BaseModel):
    """预测请求响应模型"""
    request_id: int
    section_id: Optional[int] = None
    model_id: Optional[int] = None
    request_type: str
    prediction_horizon: int
    status: str
    created_at: dt
    processed_at: Optional[dt] = None

    class Config:
        orm_mode = True


class PredictionResultResponse(BaseModel):
    """预测结果响应模型"""
    result_id: int
    request_id: int
    section_id: int
    prediction_timestamp: dt
    predicted_flow: Optional[int] = None
    predicted_speed: Optional[float] = None
    confidence_lower: Optional[int] = None
    confidence_upper: Optional[int] = None
    actual_flow: Optional[int] = None
    prediction_error: Optional[float] = None
    prediction_accuracy: Optional[float] = None
    model_type: Optional[str] = None
    model_version: Optional[str] = None

    class Config:
        orm_mode = True
