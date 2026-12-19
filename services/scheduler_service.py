"""
实时预测调度服务
负责定时执行预测任务
"""
import sys
import os
from typing import Optional
from datetime import datetime, timedelta
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.service_container import (
    get_prediction_service,
    get_data_service,
    get_prediction_result_service,
    initialize_all_services
)
from services.base_service import IPredictionService, IDataService, IPredictionResultService
from database import get_db
from models.orm import PredictionRequest, RoadSection


class PredictionScheduler:
    """预测调度器"""
    
    def __init__(self):
        self._is_running = False
        self._scheduler_thread: Optional[threading.Thread] = None
        self._interval_minutes = 10  # 每10分钟预测一次
        self._prediction_horizon = 3  # 预测未来3个时间步（30分钟）
        self._lock = threading.Lock()
        self._last_prediction_time: Optional[datetime] = None
    
    def start(self):
        """启动调度器"""
        with self._lock:
            if self._is_running:
                print("调度器已经在运行中")
                return
            
            self._is_running = True
            self._scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
            self._scheduler_thread.start()
            print(f"实时预测调度器已启动，每{self._interval_minutes}分钟执行一次")
    
    def stop(self):
        """停止调度器"""
        with self._lock:
            if not self._is_running:
                print("调度器未在运行")
                return
            
            self._is_running = False
            if self._scheduler_thread:
                self._scheduler_thread.join(timeout=5)
            print("实时预测调度器已停止")
    
    def is_running(self) -> bool:
        """检查调度器是否正在运行"""
        return self._is_running
    
    def _scheduler_loop(self):
        """调度主循环"""
        # 确保服务初始化
        initialize_all_services()
        
        while self._is_running:
            try:
                current_time = datetime.now()
                # 检查是否到了预测时间（每10分钟的整点，如10:00, 10:10, 10:20等）
                if self._should_predict_now(current_time):
                    print(f"[{current_time.strftime('%Y-%m-%d %H:%M:%S')}] 开始执行定时预测任务...")
                    self._execute_prediction(current_time)
                    self._last_prediction_time = current_time
                
                # 等待到下一个检查点
                self._wait_for_next_check()
                
            except Exception as e:
                print(f"调度器执行异常: {e}")
                import traceback
                traceback.print_exc()
                # 出错后等待1分钟再继续
                time.sleep(60)
    
    def _should_predict_now(self, current_time: datetime) -> bool:
        """判断是否应该现在执行预测"""
        # 每10分钟执行一次（如10:00, 10:10, 10:20等）
        if current_time.minute % self._interval_minutes != 0:
            return False
        
        # 检查距离上次预测是否至少间隔了指定时间
        if self._last_prediction_time:
            time_diff = current_time - self._last_prediction_time
            if time_diff.total_seconds() < self._interval_minutes * 60 - 30:  # 允许30秒误差
                return False
        
        return True
    
    def _wait_for_next_check(self):
        """等待到下一个检查点"""
        now = datetime.now()
        # 计算到下一分钟的秒数
        seconds_to_next_minute = 60 - now.second - now.microsecond / 1000000
        time.sleep(seconds_to_next_minute + 1)  # 多等1秒确保进入下一分钟
    
    def _execute_prediction(self, current_time: datetime):
        """执行预测任务"""
        try:
            prediction_service = get_prediction_service()
            data_service = get_data_service()
            prediction_result_service = get_prediction_result_service()
            
            if not prediction_service.is_initialized():
                print("预测服务未初始化，跳过本次预测")
                return
            
            # 获取所有路段
            db = next(get_db())
            try:
                sections = db.query(RoadSection).all()
            finally:
                db.close()
            
            if not sections:
                print("没有找到路段信息，跳过本次预测")
                return
            
            # 对每个路段执行预测
            for section in sections:
                try:
                    self._predict_for_section(
                        section,
                        current_time,
                        prediction_service,
                        data_service,
                        prediction_result_service
                    )
                except Exception as e:
                    print(f"预测路段 {section.section_name} (ID: {section.section_id}) 失败: {e}")
            
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 定时预测任务完成")
            
        except Exception as e:
            print(f"执行预测任务失败: {e}")
            import traceback
            traceback.print_exc()
    
    def _predict_for_section(
        self,
        section: RoadSection,
        current_time: datetime,
        prediction_service: IPredictionService,
        data_service: IDataService,
        prediction_result_service: IPredictionResultService
    ):
        """为指定路段执行预测"""
        print(f"开始预测路段: {section.section_name} (ID: {section.section_id})")
        
        # 计算预测起始时间（当前时间的下一个10分钟整点）
        minutes_to_add = (self._interval_minutes - current_time.minute % self._interval_minutes) % self._interval_minutes
        if minutes_to_add == 0:
            minutes_to_add = self._interval_minutes
        
        start_prediction_time = current_time + timedelta(minutes=minutes_to_add)
        start_prediction_time = start_prediction_time.replace(second=0, microsecond=0)
        
        # 获取该路段的历史数据
        history_data = self._get_historical_data_for_section(
            section.section_id,
            start_prediction_time,
            data_service
        )
        
        if not history_data or len(history_data) < 6:  # 至少需要6个历史时间步
            print(f"路段 {section.section_name} 历史数据不足，跳过预测")
            return
        
        # 准备预测输入数据
        flow_data = [item['flow_volume'] for item in history_data[-6:]]
        speed_data = [item['avg_speed'] for item in history_data[-6:]]
        occupancy_data = [item['occupancy_rate'] for item in history_data[-6:]]
        
        input_dict = {
            'flow_volume': flow_data,
            'avg_speed': speed_data,
            'occupancy_rate': occupancy_data,
            'vehicle_count': []
        }
        
        # 创建预测请求记录
        db = next(get_db())
        try:
            prediction_request = PredictionRequest(
                section_id=section.section_id,
                request_type='scheduled',
                prediction_horizon=self._prediction_horizon,
                status='processing',
                created_at=datetime.utcnow()
            )
            db.add(prediction_request)
            db.commit()
            db.refresh(prediction_request)
        except Exception as e:
            db.rollback()
            print(f"创建预测请求失败: {e}")
            return
        finally:
            db.close()
        
        try:
            # 执行预测
            result = prediction_service.predict(
                input_data=input_dict,
                prediction_horizon=self._prediction_horizon,
                model_type='ensemble',
                start_time=start_prediction_time.isoformat()
            )
            
            # 保存预测结果
            batch_id = prediction_result_service.save_prediction_results(
                request_id=prediction_request.request_id,
                section_id=section.section_id,
                prediction_data=result,
                confidence_level=0.95
            )
            
            # 更新预测请求状态
            db = next(get_db())
            try:
                prediction_request.status = 'completed'
                prediction_request.processed_at = datetime.utcnow()
                db.commit()
            finally:
                db.close()
            
            print(f"路段 {section.section_name} 预测完成，批次ID: {batch_id}")
            
        except Exception as e:
            # 更新预测请求状态为失败
            db = next(get_db())
            try:
                prediction_request.status = 'failed'
                prediction_request.error_message = str(e)
                db.commit()
            finally:
                db.close()
            raise
    
    def _get_historical_data_for_section(
        self,
        section_id: int,
        end_time: datetime,
        data_service: IDataService
    ) -> list:
        """获取指定路段的历史数据"""
        # 获取过去1小时的数据（6个时间步，每个10分钟）
        start_time = end_time - timedelta(hours=1)
        
        db = next(get_db())
        try:
            from models.orm import TrafficFlowData
            
            results = db.query(TrafficFlowData).filter(
                TrafficFlowData.section_id == section_id,
                TrafficFlowData.timestamp >= start_time,
                TrafficFlowData.timestamp < end_time
            ).order_by(TrafficFlowData.timestamp).all()
            
            return [
                {
                    'flow_volume': item.flow_volume or 0,
                    'avg_speed': float(item.avg_speed) if item.avg_speed else 60.0,
                    'occupancy_rate': float(item.occupancy_rate) if item.occupancy_rate else 0.5,
                    'timestamp': item.timestamp
                }
                for item in results
            ]
        finally:
            db.close()


# 全局调度器实例
_scheduler: Optional[PredictionScheduler] = None


def get_scheduler() -> PredictionScheduler:
    """获取预测调度器单例"""
    global _scheduler
    if _scheduler is None:
        _scheduler = PredictionScheduler()
    return _scheduler
