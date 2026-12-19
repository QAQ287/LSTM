"""
交通数据仓储层
封装数据库访问逻辑，提供统一的数据访问接口
"""
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from models import TrafficFlowData, RoadSection, MonitorPoint, PredictionRequest, PredictionResult
from services.base_service import ITrafficRepository


class TrafficRepository(ITrafficRepository):
    """交通数据仓储类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # === 交通流量数据操作 ===
    
    def get_traffic_flow_by_section(self, section_id: int, start_time: datetime = None, 
                                    end_time: datetime = None) -> List[TrafficFlowData]:
        """获取指定路段的交通流量数据"""
        query = self.db.query(TrafficFlowData).filter(TrafficFlowData.section_id == section_id)
        
        if start_time:
            query = query.filter(TrafficFlowData.timestamp >= start_time)
        if end_time:
            query = query.filter(TrafficFlowData.timestamp <= end_time)
        
        return query.order_by(TrafficFlowData.timestamp).all()
    
    def get_latest_traffic_flow(self, section_id: Optional[int] = None) -> Optional[TrafficFlowData]:
        """获取最新的交通流量数据"""
        query = self.db.query(TrafficFlowData)
        
        if section_id:
            query = query.filter(TrafficFlowData.section_id == section_id)
        
        return query.order_by(TrafficFlowData.timestamp.desc()).first()
    
    def get_traffic_stats(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """获取交通统计数据"""
        query = self.db.query(
            func.sum(TrafficFlowData.flow_volume).label('total_flow'),
            func.avg(TrafficFlowData.avg_speed).label('avg_speed'),
            func.avg(TrafficFlowData.congestion_index).label('avg_congestion')
        ).filter(
            TrafficFlowData.timestamp >= start_time,
            TrafficFlowData.timestamp <= end_time
        )
        
        result = query.first()
        
        return {
            'total_flow': int(result.total_flow) if result.total_flow else 0,
            'avg_speed': float(result.avg_speed) if result.avg_speed else 0.0,
            'avg_congestion': float(result.avg_congestion) if result.avg_congestion else 0.0
        }
    
    def add_traffic_flow(self, data: Dict[str, Any]) -> TrafficFlowData:
        """添加交通流量数据"""
        traffic_flow = TrafficFlowData(
            section_id=data['section_id'],
            flow_volume=data['flow_volume'],
            avg_speed=data.get('avg_speed'),
            occupancy_rate=data.get('occupancy_rate'),
            vehicle_count=data.get('vehicle_count'),
            congestion_index=data.get('congestion_index'),
            timestamp=data.get('timestamp', datetime.now())
        )
        
        self.db.add(traffic_flow)
        self.db.commit()
        self.db.refresh(traffic_flow)
        
        return traffic_flow
    
    def batch_add_traffic_flow(self, data_list: List[Dict[str, Any]]) -> int:
        """批量添加交通流量数据"""
        traffic_flows = []
        
        for data in data_list:
            traffic_flow = TrafficFlowData(
                section_id=data['section_id'],
                flow_volume=data['flow_volume'],
                avg_speed=data.get('avg_speed'),
                occupancy_rate=data.get('occupancy_rate'),
                vehicle_count=data.get('vehicle_count'),
                congestion_index=data.get('congestion_index'),
                timestamp=data.get('timestamp', datetime.now())
            )
            traffic_flows.append(traffic_flow)
        
        self.db.add_all(traffic_flows)
        self.db.commit()
        
        return len(traffic_flows)
    
    # === 路段数据操作 ===
    
    def get_all_sections(self) -> List[RoadSection]:
        """获取所有路段"""
        return self.db.query(RoadSection).all()
    
    def get_section_by_id(self, section_id: int) -> Optional[RoadSection]:
        """根据ID获取路段"""
        return self.db.query(RoadSection).filter(RoadSection.id == section_id).first()
    
    def add_section(self, data: Dict[str, Any]) -> RoadSection:
        """添加路段"""
        section = RoadSection(
            name=data['name'],
            start_point=data['start_point'],
            end_point=data['end_point'],
            length=data.get('length'),
            lanes=data.get('lanes'),
            speed_limit=data.get('speed_limit')
        )
        
        self.db.add(section)
        self.db.commit()
        self.db.refresh(section)
        
        return section
    
    def update_section(self, section_id: int, data: Dict[str, Any]) -> Optional[RoadSection]:
        """更新路段信息"""
        section = self.get_section_by_id(section_id)
        
        if not section:
            return None
        
        if 'name' in data:
            section.name = data['name']
        if 'start_point' in data:
            section.start_point = data['start_point']
        if 'end_point' in data:
            section.end_point = data['end_point']
        if 'length' in data:
            section.length = data['length']
        if 'lanes' in data:
            section.lanes = data['lanes']
        if 'speed_limit' in data:
            section.speed_limit = data['speed_limit']
        
        self.db.commit()
        self.db.refresh(section)
        
        return section
    
    def delete_section(self, section_id: int) -> bool:
        """删除路段"""
        section = self.get_section_by_id(section_id)
        
        if not section:
            return False
        
        self.db.delete(section)
        self.db.commit()
        
        return True
    
    # === 监控点数据操作 ===
    
    def get_all_monitor_points(self) -> List[MonitorPoint]:
        """获取所有监控点"""
        return self.db.query(MonitorPoint).all()
    
    def get_monitor_point_by_id(self, point_id: int) -> Optional[MonitorPoint]:
        """根据ID获取监控点"""
        return self.db.query(MonitorPoint).filter(MonitorPoint.id == point_id).first()
    
    def add_monitor_point(self, data: Dict[str, Any]) -> MonitorPoint:
        """添加监控点"""
        point = MonitorPoint(
            name=data['name'],
            location=data['location'],
            section_id=data.get('section_id'),
            status=data.get('status', 'active')
        )
        
        self.db.add(point)
        self.db.commit()
        self.db.refresh(point)
        
        return point
    
    def update_monitor_point_status(self, point_id: int, status: str) -> Optional[MonitorPoint]:
        """更新监控点状态"""
        point = self.get_monitor_point_by_id(point_id)
        
        if not point:
            return None
        
        point.status = status
        point.last_update = datetime.now()
        
        self.db.commit()
        self.db.refresh(point)
        
        return point
    
    # === 预测记录操作 ===
    
    def add_prediction_request(self, data: Dict[str, Any]) -> PredictionRequest:
        """添加预测请求记录"""
        request = PredictionRequest(
            section_id=data['section_id'],
            input_data=data.get('input_data', {}),
            model_type=data.get('model_type', 'ensemble'),
            prediction_horizon=data.get('prediction_horizon', 4)
        )
        
        self.db.add(request)
        self.db.commit()
        self.db.refresh(request)
        
        return request
    
    def add_prediction_result(self, request_id: int, predictions: List[Dict[str, Any]]) -> PredictionResult:
        """添加预测结果"""
        result = PredictionResult(
            request_id=request_id,
            predicted_data=predictions,
            confidence_score=predictions[0].get('confidence', 0.0) if predictions else 0.0
        )
        
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        
        return result
