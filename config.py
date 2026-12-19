"""
系统配置管理模块
集中管理所有配置参数
模型仅支持1小时间隔数据训练与预测
"""
import os
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

class AppConfig:
    """应用基础配置"""
    DEBUG: bool = os.getenv('DEBUG', 'False').lower() == 'true'
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'your-secret-key-here')
    JWT_ALGORITHM: str = os.getenv('JWT_ALGORITHM', 'HS256')
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv('ACCESS_TOKEN_EXPIRE_MINUTES', '30'))

class DatabaseConfig:
    """数据库配置"""
    HOST: str = os.getenv('DB_HOST', 'localhost')
    PORT: int = int(os.getenv('DB_PORT', '3306'))
    USER: str = os.getenv('DB_USER', 'root')
    PASSWORD: str = os.getenv('DB_PASSWORD', 'your_password')
    NAME: str = os.getenv('DB_NAME', 'traffic_prediction_db')
    
    @property
    def URL(self) -> str:
        return f"mysql+pymysql://{self.USER}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.NAME}"

class ModelConfig:
    """模型配置（1小时级短时序预测）"""
    # 模型文件路径
    LSTM_MODEL_PATH: str = os.getenv('LSTM_MODEL_PATH', 'best_LSTMTrafficPredictor.pth')
    GRU_MODEL_PATH: str = os.getenv('GRU_MODEL_PATH', 'best_GRUTrafficPredictor.pth')
    
    # 模型参数
    INPUT_SIZE: int = 0  # 由特征工程动态确定，不可硬编码
    HIDDEN_SIZE: int = int(os.getenv('MODEL_HIDDEN_SIZE', '128'))
    NUM_LAYERS: int = int(os.getenv('MODEL_NUM_LAYERS', '2'))
    OUTPUT_SIZE: int = 1
    DROPOUT: float = float(os.getenv('MODEL_DROPOUT', '0.2'))
    USE_ATTENTION: bool = os.getenv('MODEL_USE_ATTENTION', 'True').lower() == 'true'

    # 序列参数（1小时级短时序）
    SEQ_LENGTH: int = int(os.getenv('SEQ_LENGTH', '6'))
    PREDICTION_HORIZON: int = int(os.getenv('PREDICTION_HORIZON', '3'))
    MINUTE_INTERVAL: int = 60
    
    # 融合权重
    LSTM_WEIGHT: float = float(os.getenv('LSTM_WEIGHT', '0.3'))
    GRU_WEIGHT: float = float(os.getenv('GRU_WEIGHT', '0.7'))
    
    # 特征列（1小时数据格式）
    FEATURE_COLUMNS: list = ['vehicle_flow', 'avg_speed', 'occupancy_rate', 'vehicle_count']
    TARGET_COLUMN: str = 'vehicle_flow'

class DataConfig:
    """数据配置（仅支持1小时间隔）"""
    DATA_DIR: str = os.getenv('DATA_DIR', 'dataset')
    TRAIN_DATA_PATH: str = os.path.join(DATA_DIR, 'madrid_3sensors', 'MAD_4051.csv')
    TEN_MIN_DATA_PATH: str = os.path.join(DATA_DIR, 'madrid_3sensors', 'MAD_4051.csv')
    
    # 训练参数
    BATCH_SIZE: int = int(os.getenv('BATCH_SIZE', '64'))
    EPOCHS: int = int(os.getenv('EPOCHS', '120'))
    LEARNING_RATE: float = float(os.getenv('LEARNING_RATE', '0.001'))

# 全局配置实例
app_config = AppConfig()
db_config = DatabaseConfig()
model_config = ModelConfig()
data_config = DataConfig()
