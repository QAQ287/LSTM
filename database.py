"""
数据库配置和连接管理
用于连接MySQL数据库，提供会话管理和表初始化功能
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from config import db_config

Base = declarative_base()


class DatabaseConfig:
    """数据库配置类"""
    
    def __init__(self):
        self.DATABASE_URL = db_config.URL
        
        print(f"正在连接到数据库: {db_config.NAME}@{db_config.HOST}:{db_config.PORT}")
        
        self.engine = create_engine(
            self.DATABASE_URL,
            pool_size=10,
            max_overflow=20,
            pool_timeout=30,
            pool_recycle=1800,
            echo=False
        )
        
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
    
    def get_session(self):
        return self.SessionLocal()
    
    def init_db(self):
        try:
            # 导入所有模型以确保它们被注册到 Base.metadata
            from models import User, OperationLog, SystemConfig, MonitorPoint, RoadSection, TrafficFlowData, LSTMModel, TrainingHistory, ModelEvaluation, PredictionRequest, PredictionResult, PredictionBatch
            
            Base.metadata.create_all(bind=self.engine)
            print("[OK] 数据库表创建/更新成功！")
            return True
        except Exception as e:
            print(f"[ERROR] 数据库表创建失败: {str(e)}")
            raise


# 全局数据库配置实例
db = DatabaseConfig()


def get_db():
    """获取数据库会话"""
    session = db.get_session()
    try:
        yield session
    finally:
        session.close()
