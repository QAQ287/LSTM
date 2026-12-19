"""
数据存储服务
使用MySQL数据库存储数据，替代原有的内存存储方案
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

from models import TrafficFlowData, RoadSection


class MemoryDataStore:
    """数据存储服务 - 使用MySQL数据库"""

    def __init__(self):
        self._file_name = None
        self._upload_time = None
    
    def _get_db(self) -> Session:
        """获取新的数据库会话"""
        from database import get_db
        return next(get_db())

    def store_dataframe(self, df: pd.DataFrame, file_name: str = None) -> Dict[str, Any]:
        """存储DataFrame到MySQL数据库"""
        df = df.copy()
        df = df.reset_index(drop=True)

        if 'timestamp' not in df.columns:
            if 'time' in df.columns:
                df['timestamp'] = pd.to_datetime(df['time'], errors='coerce')
            else:
                raise ValueError("数据必须包含 timestamp 或 time 列")

        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df = df.dropna(subset=['timestamp']).sort_values('timestamp').reset_index(drop=True)

        if 'vehicle_flow' not in df.columns and 'flow' in df.columns:
            df['vehicle_flow'] = df['flow']
        if 'vehicle_flow' not in df.columns:
            raise ValueError("数据必须包含 vehicle_flow 或 flow 列")

        if 'avg_speed' not in df.columns and 'speed' in df.columns:
            df['avg_speed'] = df['speed']
        if 'avg_speed' not in df.columns:
            df['avg_speed'] = 80.0

        if 'occupancy_rate' not in df.columns:
            df['occupancy_rate'] = (df['vehicle_flow'] / 10000 * 80 / df['avg_speed'].clip(lower=1)).clip(0, 1)

        if 'road_name' not in df.columns:
            df['road_name'] = 'Metro_Interstate_Highway'
        if 'is_weekend' not in df.columns:
            df['is_weekend'] = (df['timestamp'].dt.dayofweek >= 5).astype(int)
        if 'is_peak_hour' not in df.columns:
            hour = df['timestamp'].dt.hour
            df['is_peak_hour'] = ((hour >= 7) & (hour <= 9) | (hour >= 17) & (hour <= 19)).astype(int)
        if 'weather_condition' not in df.columns:
            df['weather_condition'] = 'Unknown'
        if 'date' not in df.columns:
            df['date'] = df['timestamp'].dt.strftime('%Y-%m-%d')
        if 'hour' not in df.columns:
            df['hour'] = df['timestamp'].dt.hour
        if 'day_of_week' not in df.columns:
            df['day_of_week'] = df['timestamp'].dt.dayofweek
        if 'month' not in df.columns:
            df['month'] = df['timestamp'].dt.month
        if 'day_name' not in df.columns:
            df['day_name'] = df['timestamp'].dt.day_name()
        if 'vehicle_count' not in df.columns:
            df['vehicle_count'] = (df['vehicle_flow'] * 0.01).astype(int)
        if 'congestion_index' not in df.columns:
            df['congestion_index'] = 0.0

        # 批量插入到数据库
        db = self._get_db()
        inserted_count = 0
        for _, row in df.iterrows():
            # 检查是否已存在相同记录
            existing = db.query(TrafficFlowData).filter(
                TrafficFlowData.timestamp == row['timestamp'],
                TrafficFlowData.section_id == 1
            ).first()
            
            if not existing:
                traffic_data = TrafficFlowData(
                    section_id=1,
                    timestamp=row['timestamp'],
                    flow_volume=int(row['vehicle_flow']),
                    avg_speed=float(row['avg_speed']),
                    occupancy_rate=float(row['occupancy_rate']),
                    vehicle_count=int(row['vehicle_count']),
                    congestion_index=float(row['congestion_index']),
                    weather_condition=row['weather_condition'] if 'weather_condition' in row else row.get('weather', 'Unknown'),
                    is_weekend=bool(row['is_weekend']),
                    is_peak_hour=bool(row['is_peak_hour']),
                    day_of_week=int(row['day_of_week']),
                    time_period='peak' if row['is_peak_hour'] else 'normal'
                )
                db.add(traffic_data)
                inserted_count += 1

        db.commit()
        self._file_name = file_name
        self._upload_time = datetime.now()

        time_span = f"{df['timestamp'].min()} 至 {df['timestamp'].max()}"
        print(f"[MemoryDataStore] 数据已存储到MySQL: {inserted_count} 条新记录, 时间范围: {time_span}")

        return {
            'record_count': inserted_count,
            'time_span': time_span,
            'file_name': file_name,
            'upload_time': self._upload_time.isoformat() if self._upload_time else None,
            'columns': list(df.columns)
        }

    def get_dataframe(self) -> pd.DataFrame:
        """从数据库获取数据并转换为DataFrame"""
        db = self._get_db()
        results = db.query(TrafficFlowData).order_by(TrafficFlowData.timestamp).all()
        
        data = []
        for row in results:
            ts = pd.to_datetime(row.timestamp) if row.timestamp else None
            data.append({
                'timestamp': ts,
                'vehicle_flow': float(row.flow_volume) if row.flow_volume else 0.0,
                'avg_speed': float(row.avg_speed) if row.avg_speed else 0.0,
                'occupancy_rate': float(row.occupancy_rate) if row.occupancy_rate else 0.0,
                'vehicle_count': int(row.vehicle_count) if row.vehicle_count else 0,
                'is_weekend': row.is_weekend,
                'is_peak_hour': row.is_peak_hour,
                'weather': row.weather_condition if row.weather_condition else 'Unknown',
                'road_name': 'Metro_Interstate_Highway',
                'date': ts.strftime('%Y-%m-%d') if ts else '',
                'hour': ts.hour if ts else 0,
                'day_of_week': ts.dayofweek if ts else 0,
                'month': ts.month if ts else 0,
                'day_name': ts.day_name() if ts else '',
                'congestion_index': float(row.congestion_index) if row.congestion_index else 0.0
            })
        
        return pd.DataFrame(data)

    def get_info(self) -> Dict[str, Any]:
        """获取存储信息"""
        db = self._get_db()
        count = db.query(TrafficFlowData).count()
        
        if count == 0:
            return {'has_data': False, 'record_count': 0}

        min_time = db.query(func.min(TrafficFlowData.timestamp)).scalar()
        max_time = db.query(func.max(TrafficFlowData.timestamp)).scalar()

        return {
            'has_data': count > 0,
            'record_count': count,
            'file_name': self._file_name,
            'upload_time': self._upload_time.isoformat() if self._upload_time else None,
            'time_start': str(min_time),
            'time_end': str(max_time),
            'columns': ['timestamp', 'vehicle_flow', 'avg_speed', 'occupancy_rate', 
                       'vehicle_count', 'is_weekend', 'is_peak_hour', 'weather', 'road_name'],
            'roads': ['Metro_Interstate_Highway']
        }

    def query(self, start_time: str = None, end_time: str = None,
              road_name: str = None, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """查询数据"""
        db = self._get_db()
        
        # 关联查询 road_sections 表获取路段名称
        query = db.query(
            TrafficFlowData,
            RoadSection.section_name
        ).outerjoin(RoadSection, TrafficFlowData.section_id == RoadSection.section_id)

        if start_time:
            query = query.filter(TrafficFlowData.timestamp >= pd.to_datetime(start_time))
        if end_time:
            query = query.filter(TrafficFlowData.timestamp <= pd.to_datetime(end_time))

        total = query.count()
        results = query.order_by(TrafficFlowData.timestamp.asc()).offset(offset).limit(limit).all()

        records = []
        for row in results:
            traffic_data = row[0]
            section_name = row[1] if row[1] else 'Unknown'
            
            records.append({
                'timestamp': traffic_data.timestamp.isoformat() if traffic_data.timestamp else '',
                'vehicle_flow': int(traffic_data.flow_volume) if traffic_data.flow_volume else 0,
                'avg_speed': float(traffic_data.avg_speed) if traffic_data.avg_speed else 0.0,
                'occupancy_rate': float(traffic_data.occupancy_rate) if traffic_data.occupancy_rate else 0.0,
                'vehicle_count': int(traffic_data.vehicle_count) if traffic_data.vehicle_count else 0,
                'is_weekend': 1 if traffic_data.is_weekend else 0,
                'is_peak_hour': 1 if traffic_data.is_peak_hour else 0,
                'weather': traffic_data.weather_condition if traffic_data.weather_condition else 'Unknown',
                'road_name': section_name,
                'date': traffic_data.timestamp.strftime('%Y-%m-%d') if traffic_data.timestamp else '',
                'hour': traffic_data.timestamp.hour if traffic_data.timestamp else 0,
                'day_of_week': traffic_data.timestamp.weekday() if traffic_data.timestamp else 0,
                'month': traffic_data.timestamp.month if traffic_data.timestamp else 0,
                'day_name': traffic_data.timestamp.strftime('%A') if traffic_data.timestamp else ''
            })

        return {'data': records, 'total': total}

    def get_flow_trend(self, hours: int = 24) -> Dict[str, Any]:
        """获取流量趋势数据"""
        db = self._get_db()
        end_time = db.query(func.max(TrafficFlowData.timestamp)).scalar()
        
        if not end_time:
            return {'timestamps': [], 'flow_values': [], 'speed_values': []}

        start_time = end_time - pd.Timedelta(hours=hours)
        
        results = db.query(TrafficFlowData).filter(
            TrafficFlowData.timestamp >= start_time,
            TrafficFlowData.timestamp <= end_time
        ).order_by(TrafficFlowData.timestamp.asc()).all()

        timestamps = [r.timestamp.isoformat() for r in results if r.timestamp]
        flow_values = [int(r.flow_volume) if r.flow_volume else 0 for r in results]
        speed_values = [float(r.avg_speed) if r.avg_speed else 0.0 for r in results]

        return {
            'timestamps': timestamps,
            'flow_values': flow_values,
            'speed_values': speed_values,
            'period_hours': hours
        }

    def get_traffic_data_by_time_range(self, start_time: str, prediction_horizon: int) -> List[Dict[str, Any]]:
        """根据开始时间和预测时长获取真实流量数据"""
        db = self._get_db()
        start_dt = pd.to_datetime(start_time)
        end_dt = start_dt + pd.Timedelta(hours=prediction_horizon)

        results = db.query(TrafficFlowData).filter(
            TrafficFlowData.timestamp >= start_dt,
            TrafficFlowData.timestamp <= end_dt
        ).order_by(TrafficFlowData.timestamp.asc()).all()

        result = []
        for i in range(prediction_horizon):
            target_datetime = start_dt + pd.Timedelta(hours=i)
            match = next((r for r in results if r.timestamp and 
                         r.timestamp.year == target_datetime.year and
                         r.timestamp.month == target_datetime.month and
                         r.timestamp.day == target_datetime.day and
                         r.timestamp.hour == target_datetime.hour), None)

            if match:
                result.append({
                    'timestamp': target_datetime.isoformat(),
                    'vehicle_flow': int(match.flow_volume) if match.flow_volume else None,
                    'avg_speed': float(match.avg_speed) if match.avg_speed else None,
                    'occupancy_rate': float(match.occupancy_rate) if match.occupancy_rate else None
                })
            else:
                result.append({
                    'timestamp': target_datetime.isoformat(),
                    'vehicle_flow': None,
                    'avg_speed': None,
                    'occupancy_rate': None
                })

        return result

    def get_historical_data_before(self, start_time: str, history_hours: int = 12) -> List[Dict[str, Any]]:
        """获取指定时间之前的历史数据"""
        db = self._get_db()
        end_dt = pd.to_datetime(start_time)
        start_dt = end_dt - pd.Timedelta(hours=history_hours)

        # 关联查询获取路段名称
        results = db.query(
            TrafficFlowData,
            RoadSection.section_name
        ).outerjoin(RoadSection, TrafficFlowData.section_id == RoadSection.section_id).filter(
            TrafficFlowData.timestamp >= start_dt,
            TrafficFlowData.timestamp <= end_dt
        ).order_by(TrafficFlowData.timestamp.asc()).all()

        result = []
        for i in range(history_hours):
            target_datetime = start_dt + pd.Timedelta(hours=i)
            match = next((r for r in results if r[0].timestamp and 
                         r[0].timestamp.year == target_datetime.year and
                         r[0].timestamp.month == target_datetime.month and
                         r[0].timestamp.day == target_datetime.day and
                         r[0].timestamp.hour == target_datetime.hour), None)

            if match:
                traffic_data, section_name = match
                result.append({
                    'timestamp': target_datetime.isoformat(),
                    'vehicle_flow': int(traffic_data.flow_volume) if traffic_data.flow_volume else 0,
                    'avg_speed': float(traffic_data.avg_speed) if traffic_data.avg_speed else 80,
                    'occupancy_rate': float(traffic_data.occupancy_rate) if traffic_data.occupancy_rate else 0.5,
                    'road_name': section_name if section_name else 'Unknown'
                })
            else:
                last_data = result[-1] if result else {'vehicle_flow': 1000, 'avg_speed': 80, 'occupancy_rate': 0.5}
                result.append({
                    'timestamp': target_datetime.isoformat(),
                    'vehicle_flow': last_data['vehicle_flow'],
                    'avg_speed': last_data['avg_speed'],
                    'occupancy_rate': last_data['occupancy_rate'],
                    'road_name': 'Metro_Interstate_Highway'
                })

        return result

    def clear(self):
        """清空数据库中的交通流量数据"""
        self.db.query(TrafficFlowData).delete()
        self.db.commit()
        self._file_name = None
        self._upload_time = None
        print("[MemoryDataStore] 数据库数据已清空")


memory_store = MemoryDataStore()
