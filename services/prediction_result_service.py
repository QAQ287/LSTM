"""
预测结果管理服务
负责预测结果的存储、查询和验证
"""
import sys
import os
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import PredictionRequest, PredictionResult, PredictionBatch, TrafficFlowData, RoadSection
from database import get_db
from services.base_service import IPredictionResultService


class PredictionResultService(IPredictionResultService):
    """预测结果管理服务"""
    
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
        """
        保存预测结果到数据库
        
        Args:
            request_id: 预测请求ID
            section_id: 路段ID
            prediction_data: 预测数据，包含 predicted_flow, predicted_speed, timestamps, confidence_intervals
            confidence_level: 置信水平
            actual_flows: 实际流量列表（可选，用于计算误差）
            error_rates: 误差率列表（可选，已预先计算）
            accuracies: 准确度列表（可选，已预先计算）
            
        Returns:
            batch_id: 批次ID
        """
        session = next(get_db())
        try:
            predicted_flows = prediction_data.get('predicted_flow', [])
            predicted_speeds = prediction_data.get('predicted_speed', [])
            timestamps = prediction_data.get('timestamps', [])
            confidence_intervals = prediction_data.get('confidence_intervals', [])
            model_info = prediction_data.get('model_info', {})
            
            # 创建预测批次
            start_time = pd.to_datetime(timestamps[0]) if timestamps else None
            end_time = pd.to_datetime(timestamps[-1]) if timestamps else None
            
            verified_count = 0
            total_accuracy = 0.0
            
            batch = PredictionBatch(
                request_id=request_id,
                section_id=section_id,
                model_type=model_info.get('model_type', 'unknown'),
                prediction_horizon=len(predicted_flows),
                confidence_level=confidence_level,
                start_time=start_time,
                end_time=end_time,
                total_predictions=len(predicted_flows),
                avg_predicted_flow=np.mean(predicted_flows) if predicted_flows else 0,
                max_predicted_flow=max(predicted_flows) if predicted_flows else 0,
                min_predicted_flow=min(predicted_flows) if predicted_flows else 0,
                status='completed'
            )
            session.add(batch)
            session.flush()
            
            # 保存每个预测结果
            for i in range(len(predicted_flows)):
                ts = pd.to_datetime(timestamps[i]) if i < len(timestamps) else None
                ci = confidence_intervals[i] if i < len(confidence_intervals) else {}
                
                actual = actual_flows[i] if actual_flows and i < len(actual_flows) else None
                
                result = PredictionResult(
                    request_id=request_id,
                    section_id=section_id,
                    prediction_timestamp=ts,
                    predicted_flow=predicted_flows[i],
                    predicted_speed=predicted_speeds[i] if i < len(predicted_speeds) else None,
                    confidence_lower=ci.get('lower'),
                    confidence_upper=ci.get('upper'),
                    confidence_level=confidence_level,
                    model_type=model_info.get('model_type'),
                    model_version='v1.0'
                )
                
                # 如果传入了实际流量和误差数据，直接保存
                if actual is not None and actual >= 10:
                    result.actual_flow = int(actual)
                    error = abs(predicted_flows[i] - actual)
                    result.prediction_error = float(error)
                    result.prediction_error_percent = float(error / actual * 100)
                    result.prediction_accuracy = float(max(0, 100 - result.prediction_error_percent))
                    result.verified_at = datetime.utcnow()
                    verified_count += 1
                    total_accuracy += result.prediction_accuracy
                elif actual is not None:
                    result.actual_flow = int(actual)
                    if predicted_flows[i] is not None:
                        result.prediction_error = float(abs(predicted_flows[i] - actual))
                
                session.add(result)
            
            # 更新批次统计
            if verified_count > 0:
                batch.verified_count = verified_count
                batch.avg_accuracy = float(total_accuracy / verified_count)
                batch.status = 'verified' if verified_count == len(predicted_flows) else 'partially_verified'
            
            session.commit()
            print(f"[OK] 预测结果已保存: 批次 {batch.batch_id}, {len(predicted_flows)} 个时间点, {verified_count} 个已验证")
            return batch.batch_id
            
        except Exception as e:
            session.rollback()
            print(f"[ERROR] 保存预测结果失败: {e}")
            raise
        finally:
            session.close()
    
    def get_prediction_batches(
        self,
        section_id: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        model_type: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        查询预测批次
        
        Args:
            section_id: 路段ID
            start_time: 开始时间
            end_time: 结束时间
            model_type: 模型类型
            page: 页码
            page_size: 每页数量
            
        Returns:
            包含批次列表和分页信息的字典
        """
        session = next(get_db())
        try:
            query = session.query(PredictionBatch)
            
            if section_id:
                query = query.filter(PredictionBatch.section_id == section_id)
            if start_time:
                query = query.filter(PredictionBatch.start_time >= start_time)
            if end_time:
                query = query.filter(PredictionBatch.end_time <= end_time)
            if model_type:
                query = query.filter(PredictionBatch.model_type == model_type)
            
            total = query.count()
            batches = query.order_by(PredictionBatch.created_at.desc()) \
                         .offset((page - 1) * page_size) \
                         .limit(page_size) \
                         .all()
            
            return {
                'batches': batches,
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size
            }
            
        except Exception as e:
            print(f"[ERROR] 查询预测批次失败: {e}")
            raise
        finally:
            session.close()
    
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
        """
        查询预测结果
        
        Args:
            batch_id: 批次ID
            section_id: 路段ID
            start_time: 开始时间
            end_time: 结束时间
            verified_only: 仅查询已验证的
            page: 页码
            page_size: 每页数量
            
        Returns:
            包含结果列表和分页信息的字典
        """
        session = next(get_db())
        try:
            query = session.query(PredictionResult)
            
            if batch_id:
                # 通过批次获取 request_id
                batch = session.query(PredictionBatch).filter(PredictionBatch.batch_id == batch_id).first()
                if batch:
                    query = query.filter(PredictionResult.request_id == batch.request_id)
            if section_id:
                query = query.filter(PredictionResult.section_id == section_id)
            if start_time:
                query = query.filter(PredictionResult.prediction_timestamp >= start_time)
            if end_time:
                query = query.filter(PredictionResult.prediction_timestamp <= end_time)
            if verified_only:
                query = query.filter(PredictionResult.actual_flow.isnot(None))
            
            total = query.count()
            results = query.order_by(PredictionResult.prediction_timestamp) \
                          .offset((page - 1) * page_size) \
                          .limit(page_size) \
                          .all()
            
            return {
                'results': results,
                'total': total,
                'page': page,
                'page_size': page_size,
                'total_pages': (total + page_size - 1) // page_size
            }
            
        except Exception as e:
            print(f"[ERROR] 查询预测结果失败: {e}")
            raise
        finally:
            session.close()
    
    def verify_prediction_results(
        self,
        batch_id: Optional[int] = None,
        section_id: Optional[int] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        验证预测结果 - 将预测值与实际数据比对
        
        Args:
            batch_id: 批次ID
            section_id: 路段ID
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            验证结果统计
        """
        session = next(get_db())
        try:
            # 构建查询条件
            query = session.query(PredictionResult)
            
            if batch_id:
                batch = session.query(PredictionBatch).filter(PredictionBatch.batch_id == batch_id).first()
                if batch:
                    query = query.filter(PredictionResult.request_id == batch.request_id)
            if section_id:
                query = query.filter(PredictionResult.section_id == section_id)
            if start_time:
                query = query.filter(PredictionResult.prediction_timestamp >= start_time)
            if end_time:
                query = query.filter(PredictionResult.prediction_timestamp <= end_time)
            
            # 查询未验证的结果
            query = query.filter(PredictionResult.actual_flow.is_(None))
            predictions = query.all()
            
            if not predictions:
                return {
                    'verified_count': 0,
                    'message': '没有需要验证的预测结果'
                }
            
            # 获取相关实际数据
            timestamps = [p.prediction_timestamp for p in predictions]
            section_ids = list(set([p.section_id for p in predictions]))
            
            actual_data = session.query(TrafficFlowData) \
                               .filter(TrafficFlowData.section_id.in_(section_ids)) \
                               .filter(TrafficFlowData.timestamp.in_(timestamps)) \
                               .all()
            
            # 创建实际数据索引
            actual_dict = {}
            for data in actual_data:
                key = (data.section_id, data.timestamp)
                actual_dict[key] = data
            
            verified_count = 0
            total_accuracy = 0.0
            
            # 更新预测结果
            for pred in predictions:
                key = (pred.section_id, pred.prediction_timestamp)
                actual = actual_dict.get(key)
                
                if actual and actual.flow_volume is not None:
                    pred.actual_flow = actual.flow_volume
                    pred.actual_speed = actual.avg_speed
                    
                    # 计算误差
                    if pred.predicted_flow is not None:
                        error = abs(pred.predicted_flow - actual.flow_volume)
                        pred.prediction_error = float(error)
                        
                        if actual.flow_volume > 0:
                            pred.prediction_error_percent = float(error / actual.flow_volume * 100)
                            pred.prediction_accuracy = float(max(0, 100 - pred.prediction_error_percent))
                            total_accuracy += pred.prediction_accuracy
                    
                    pred.verified_at = datetime.utcnow()
                    verified_count += 1
            
            # 更新批次统计
            if batch_id:
                batch = session.query(PredictionBatch).filter(PredictionBatch.batch_id == batch_id).first()
                if batch:
                    batch.verified_count = verified_count
                    if verified_count > 0:
                        batch.avg_accuracy = float(total_accuracy / verified_count)
                    batch.status = 'verified' if verified_count == batch.total_predictions else 'partially_verified'
            
            session.commit()
            
            avg_acc = float(total_accuracy / verified_count) if verified_count > 0 else 0.0
            
            return {
                'verified_count': verified_count,
                'avg_accuracy': avg_acc,
                'message': f'成功验证 {verified_count} 个预测结果'
            }
            
        except Exception as e:
            session.rollback()
            print(f"[ERROR] 验证预测结果失败: {e}")
            raise
        finally:
            session.close()
    
    def get_prediction_accuracy_stats(
        self,
        section_id: Optional[int] = None,
        model_type: Optional[str] = None,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        获取预测准确率统计
        
        Args:
            section_id: 路段ID
            model_type: 模型类型
            days: 统计天数
            
        Returns:
            统计信息
        """
        session = next(get_db())
        try:
            start_time = datetime.utcnow() - timedelta(days=days)
            
            query = session.query(PredictionResult) \
                         .filter(PredictionResult.actual_flow.isnot(None)) \
                         .filter(PredictionResult.created_at >= start_time)
            
            if section_id:
                query = query.filter(PredictionResult.section_id == section_id)
            if model_type:
                query = query.filter(PredictionResult.model_type == model_type)
            
            results = query.all()
            
            if not results:
                return {
                    'total_verified': 0,
                    'avg_accuracy': 0,
                    'avg_mae': 0,
                    'avg_mape': 0,
                    'message': '没有已验证的预测数据'
                }
            
            accuracies = [r.prediction_accuracy for r in results if r.prediction_accuracy is not None]
            errors = [r.prediction_error for r in results if r.prediction_error is not None]
            error_percents = [r.prediction_error_percent for r in results if r.prediction_error_percent is not None]
            
            return {
                'total_verified': len(results),
                'avg_accuracy': float(np.mean(accuracies)) if accuracies else 0,
                'avg_mae': float(np.mean(errors)) if errors else 0,
                'avg_mape': float(np.mean(error_percents)) if error_percents else 0,
                'min_accuracy': float(np.min(accuracies)) if accuracies else 0,
                'max_accuracy': float(np.max(accuracies)) if accuracies else 0
            }
            
        except Exception as e:
            print(f"[ERROR] 获取预测准确率统计失败: {e}")
            raise
        finally:
            session.close()
