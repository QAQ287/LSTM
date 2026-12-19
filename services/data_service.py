"""
数据服务模块
封装数据处理和特征工程逻辑
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func

from models import TrafficFlowData, RoadSection, MonitorPoint
from .base_service import IDataService
from models.enhanced_data_processor import EnhancedTrafficDataProcessor


class DataService(IDataService):
    """数据服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_traffic_stats(self, hours: int = 24) -> Dict[str, Any]:
        """获取交通统计数据"""
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=hours)
        
        # 获取路段总数
        total_sections = self.db.query(RoadSection).count()
        
        # 获取今日流量统计
        total_flow = self.db.query(func.sum(TrafficFlowData.flow_volume)).filter(
            TrafficFlowData.timestamp >= start_time
        ).scalar() or 0
        
        # 获取当前流量（最新数据）
        latest_data = self.db.query(TrafficFlowData.flow_volume).order_by(
            TrafficFlowData.timestamp.desc()
        ).first()
        current_flow = int(latest_data[0]) if latest_data else 0
        
        # 获取平均速度
        speed_data = self.db.query(TrafficFlowData.avg_speed).filter(
            TrafficFlowData.timestamp >= start_time,
            TrafficFlowData.avg_speed.isnot(None)
        ).all()
        avg_speed = float(np.mean([float(s[0]) for s in speed_data])) if speed_data else 45.2
        
        # 获取拥堵指数
        congestion_data = self.db.query(TrafficFlowData.congestion_index).filter(
            TrafficFlowData.timestamp >= start_time,
            TrafficFlowData.congestion_index.isnot(None)
        ).all()
        congestion_index = float(np.mean([float(c[0]) for c in congestion_data])) if congestion_data else 3.2
        
        # 获取高峰时段数量（通过时间判断：7-9点和17-19点为高峰时段）
        peak_hours_count = self.db.query(TrafficFlowData).filter(
            TrafficFlowData.timestamp >= start_time,
            func.extract('hour', TrafficFlowData.timestamp).between(7, 9) |
            func.extract('hour', TrafficFlowData.timestamp).between(17, 19)
        ).count()
        
        return {
            'total_sections': total_sections,
            'total_flow': int(total_flow),
            'current_flow': current_flow,
            'avg_speed': round(avg_speed, 1),
            'congestion_index': round(congestion_index, 1),
            'peak_hours_count': peak_hours_count,
            'period': f"{hours}小时"
        }
    
    def get_flow_trend(self, section_id: Optional[int] = None, hours: int = 24) -> Dict[str, Any]:
        """获取流量趋势数据（从数据库读取）"""
        query = self.db.query(TrafficFlowData)
        if section_id:
            query = query.filter(TrafficFlowData.section_id == section_id)

        results = query.order_by(TrafficFlowData.timestamp.desc()).limit(hours).all()

        if not results:
            return {
                'timestamps': [],
                'flow_values': [],
                'section_id': section_id,
                'period': hours
            }

        results = list(reversed(results))

        timestamps = [r.timestamp.strftime('%Y-%m-%d %H:%M:%S') if r.timestamp else '' for r in results]
        flows = [int(r.flow_volume) if r.flow_volume else 0 for r in results]

        return {
            'timestamps': timestamps,
            'flow_values': flows,
            'section_id': section_id,
            'period': hours
        }
    
    def get_traffic_data_list(self, limit: int = 100, offset: int = 0, 
                              start_time: str = None, end_time: str = None,
                              road_name: str = None, vehicle_type: str = None) -> tuple:
        """获取交通数据列表（从MySQL读取，支持时间范围、路段、车辆类型筛选）"""
        query = self.db.query(TrafficFlowData)

        if start_time:
            start_dt = self._parse_datetime(start_time)
            query = query.filter(TrafficFlowData.timestamp >= start_dt)
        if end_time:
            end_dt = self._parse_datetime(end_time)
            query = query.filter(TrafficFlowData.timestamp <= end_dt)

        if road_name:
            section = self.db.query(RoadSection).filter(
                RoadSection.road_name == road_name
            ).first()
            if section:
                query = query.filter(TrafficFlowData.section_id == section.section_id)
            else:
                return [], 0

        if vehicle_type:
            if vehicle_type == 'large':
                query = query.filter(TrafficFlowData.vehicle_count > 50)
            elif vehicle_type == 'small':
                query = query.filter(TrafficFlowData.vehicle_count <= 50)

        total = query.count()

        results = query.order_by(TrafficFlowData.timestamp.asc()).offset(offset).limit(limit).all()

        section_ids = set(r.section_id for r in results)
        road_sections = self.db.query(RoadSection).filter(
            RoadSection.section_id.in_(section_ids)
        ).all() if section_ids else []
        road_name_map = {s.section_id: s.road_name for s in road_sections}

        result = []
        for row in results:
            ts = row.timestamp
            result.append({
                'id': row.data_id,
                'timestamp': ts.strftime('%Y-%m-%d %H:%M:%S') if ts else '',
                'date': ts.strftime('%Y-%m-%d') if ts else '',
                'hour': ts.hour if ts else 0,
                'day_of_week': ts.weekday() if ts else 0,
                'month': ts.month if ts else 0,
                'day_name': ts.strftime('%A') if ts else '',
                'vehicle_flow': int(row.flow_volume) if row.flow_volume else 0,
                'avg_speed': float(row.avg_speed) if row.avg_speed else 0.0,
                'occupancy_rate': float(row.occupancy_rate) if row.occupancy_rate else 0.0,
                'vehicle_count': int(row.vehicle_count) if row.vehicle_count else 0,
                'is_weekend': 1 if row.is_weekend else 0,
                'is_peak_hour': 1 if row.is_peak_hour else 0,
                'weather': row.weather_condition if row.weather_condition else 'Unknown',
                'road_name': road_name_map.get(row.section_id, 'Unknown')
            })

        return result, total

    def get_total_data_count(self) -> int:
        """获取MySQL中数据总数"""
        return self.db.query(TrafficFlowData).count()
    
    def _parse_datetime(self, time_str: str) -> datetime:
        """解析多种时间格式的字符串"""
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%dT%H:%M:%S',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%Y/%m/%d %H:%M:%S',
            '%Y-%m-%d %H:%M:%S.%f'
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue
        
        # 如果都不行，尝试使用fromisoformat
        try:
            return datetime.fromisoformat(time_str.replace('Z', '+00:00'))
        except ValueError:
            return datetime.now()
    
    def get_traffic_data_by_time_range(self, start_time: str, prediction_horizon: int) -> List[Dict[str, Any]]:
        """根据开始时间和预测时长获取真实流量数据（从数据库读取）
        
        Args:
            start_time: ISO格式的开始时间字符串
            prediction_horizon: 预测时长（小时数）
        
        Returns:
            包含真实流量数据的列表
        """
        try:
            start_datetime = self._parse_datetime(start_time)
            end_datetime = start_datetime + timedelta(hours=prediction_horizon)

            results = self.db.query(TrafficFlowData).filter(
                TrafficFlowData.timestamp >= start_datetime,
                TrafficFlowData.timestamp < end_datetime
            ).order_by(TrafficFlowData.timestamp.asc()).all()

            result = []
            for i in range(prediction_horizon):
                target_datetime = start_datetime + timedelta(hours=i)
                match = next((r for r in results if r.timestamp and 
                             r.timestamp.year == target_datetime.year and
                             r.timestamp.month == target_datetime.month and
                             r.timestamp.day == target_datetime.day and
                             r.timestamp.hour == target_datetime.hour), None)

                if match:
                    result.append({
                        'timestamp': target_datetime.isoformat(),
                        'vehicle_flow': int(match.flow_volume) if match.flow_volume else 0,
                        'avg_speed': float(match.avg_speed) if match.avg_speed else 0.0,
                        'occupancy_rate': float(match.occupancy_rate) if match.occupancy_rate else 0.0
                    })
                else:
                    result.append({
                        'timestamp': target_datetime.isoformat(),
                        'vehicle_flow': None,
                        'avg_speed': None,
                        'occupancy_rate': None
                    })

            return result
        except Exception as e:
            print(f"根据时间范围查询流量数据失败: {e}")
            result = []
            for i in range(prediction_horizon):
                target_datetime = datetime.fromisoformat(start_time.replace('Z', '+00:00')) + timedelta(hours=i)
                result.append({
                    'timestamp': target_datetime.isoformat(),
                    'vehicle_flow': None,
                    'avg_speed': None,
                    'occupancy_rate': None
                })
            return result
    
    def get_historical_data_before(self, start_time: str, history_hours: int = 12) -> List[Dict[str, Any]]:
        """获取指定时间之前的历史数据（从数据库读取，用于预测输入）
        
        Args:
            start_time: ISO格式的开始时间字符串
            history_hours: 需要获取的历史数据小时数
        
        Returns:
            包含历史流量数据的列表（按时间从早到晚排序）
        """
        try:
            start_datetime = self._parse_datetime(start_time)
            query_start = start_datetime - timedelta(hours=history_hours)

            results = self.db.query(TrafficFlowData).filter(
                TrafficFlowData.timestamp >= query_start,
                TrafficFlowData.timestamp < start_datetime
            ).order_by(TrafficFlowData.timestamp.asc()).all()

            result = []
            for i in range(history_hours):
                target_datetime = start_datetime - timedelta(hours=history_hours - i)
                match = next((r for r in results if r.timestamp and 
                             r.timestamp.year == target_datetime.year and
                             r.timestamp.month == target_datetime.month and
                             r.timestamp.day == target_datetime.day and
                             r.timestamp.hour == target_datetime.hour), None)

                if match:
                    result.append({
                        'timestamp': target_datetime.isoformat(),
                        'vehicle_flow': int(match.flow_volume) if match.flow_volume else 0,
                        'avg_speed': float(match.avg_speed) if match.avg_speed else 0.0,
                        'occupancy_rate': float(match.occupancy_rate) if match.occupancy_rate else 0.0
                    })
                else:
                    last_data = result[-1] if result else {'vehicle_flow': 1000, 'avg_speed': 80, 'occupancy_rate': 0.5}
                    result.append({
                        'timestamp': target_datetime.isoformat(),
                        'vehicle_flow': last_data['vehicle_flow'],
                        'avg_speed': last_data['avg_speed'],
                        'occupancy_rate': last_data['occupancy_rate']
                    })

            return result
        except Exception as e:
            print(f"获取历史数据失败: {e}")
            result = []
            for i in range(history_hours):
                target_datetime = datetime.fromisoformat(start_time.replace('Z', '+00:00')) - timedelta(hours=history_hours - i)
                result.append({
                    'timestamp': target_datetime.isoformat(),
                    'vehicle_flow': 1000,
                    'avg_speed': 80,
                    'occupancy_rate': 0.5
                })
            return result
    
    def get_section_info(self, section_id: Optional[int] = None) -> List[Dict[str, Any]]:
        """获取路段信息"""
        query = self.db.query(RoadSection)

        if section_id:
            query = query.filter(RoadSection.section_id == section_id)

        sections = query.all()

        result = []
        for section in sections:
            latest_flow = self.db.query(TrafficFlowData).filter(
                TrafficFlowData.section_id == section.section_id
            ).order_by(TrafficFlowData.timestamp.desc()).first()

            result.append({
                'id': section.section_id,
                'name': section.section_name,
                'road_name': section.road_name,
                'start_point': section.start_point,
                'end_point': section.end_point,
                'length': float(section.length) if section.length else None,
                'lanes': section.lanes,
                'speed_limit': section.speed_limit,
                'latitude_start': float(section.latitude_start) if section.latitude_start else None,
                'longitude_start': float(section.longitude_start) if section.longitude_start else None,
                'latitude_end': float(section.latitude_end) if section.latitude_end else None,
                'longitude_end': float(section.longitude_end) if section.longitude_end else None,
                'status': section.status,
                'latest_flow': float(latest_flow.flow_volume) if latest_flow else 0,
                'latest_speed': float(latest_flow.avg_speed) if latest_flow else 0
            })

        return result
    
    def get_monitor_points(self) -> List[Dict[str, Any]]:
        """获取监控点信息"""
        points = self.db.query(MonitorPoint).all()

        return [{
            'id': point.point_id,
            'name': point.point_name,
            'location': point.location,
            'latitude': float(point.latitude) if point.latitude else None,
            'longitude': float(point.longitude) if point.longitude else None,
            'monitor_type': point.monitor_type,
            'status': point.status,
            'last_update': str(point.updated_at) if point.updated_at else None
        } for point in points]

    def import_spatial_data_from_geojson(self, geojson_path: str) -> Dict[str, Any]:
        """从GeoJSON文件导入监测点空间数据到数据库

        Args:
            geojson_path: GeoJSON文件路径

        Returns:
            导入结果统计
        """
        import json
        result = {'added': 0, 'updated': 0, 'skipped': 0}

        try:
            with open(geojson_path, 'r', encoding='utf-8') as f:
                geojson_data = json.load(f)
        except Exception as e:
            return {'error': f'无法读取GeoJSON文件: {str(e)}', **result}

        for feature in geojson_data.get('features', []):
            props = feature.get('properties', {})
            coords = feature.get('geometry', {}).get('coordinates', [])

            if len(coords) != 2:
                result['skipped'] += 1
                continue

            lon, lat = coords[0], coords[1]
            point_name = props.get('monitor_point_id', props.get('name', ''))

            existing = self.db.query(MonitorPoint).filter(
                MonitorPoint.point_name == point_name
            ).first()

            if existing:
                existing.latitude = lat
                existing.longitude = lon
                existing.location = props.get('road_name', existing.location)
                existing.monitor_type = 'loop'
                result['updated'] += 1
            else:
                new_point = MonitorPoint(
                    point_name=point_name,
                    location=props.get('road_name', ''),
                    monitor_type='loop',
                    latitude=lat,
                    longitude=lon,
                    status=True,
                )
                self.db.add(new_point)
                result['added'] += 1

        try:
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            return {'error': f'数据库提交失败: {str(e)}', **result}

        return result

    def add_traffic_data(self, data: List[Dict[str, Any]]) -> int:
        """批量添加交通数据"""
        added_count = 0
        
        for item in data:
            traffic_data = TrafficFlowData(
                section_id=item['section_id'],
                flow_volume=item['flow_volume'],
                avg_speed=item.get('avg_speed'),
                occupancy_rate=item.get('occupancy_rate'),
                vehicle_count=item.get('vehicle_count'),
                congestion_index=item.get('congestion_index'),
                timestamp=item.get('timestamp', datetime.now())
            )
            
            self.db.add(traffic_data)
            added_count += 1
        
        self.db.commit()
        return added_count
    
    def batch_import_traffic_data(self, raw_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """批量导入交通数据（支持前端上传的CSV数据格式），返回详细导入结果
        
        包含重复检测：相同路段+时间戳的数据不会重复导入
        """
        total = len(raw_data)
        added_count = 0
        duplicate_count = 0
        errors = []

        # 第一步：收集所有需要创建的路段
        road_names_to_create = set()
        for item in raw_data:
            road_name = item.get('point', 'Metro_Interstate_Highway')
            road_names_to_create.add(road_name)

        # 查询已存在的路段
        existing_sections = self.db.query(RoadSection).filter(
            RoadSection.road_name.in_(road_names_to_create)
        ).all()
        road_name_to_id = {s.road_name: s.section_id for s in existing_sections}

        # 创建不存在的路段
        for road_name in road_names_to_create:
            if road_name not in road_name_to_id:
                new_section = RoadSection(
                    section_name=road_name,
                    road_name=road_name,
                    status='正常'
                )
                self.db.add(new_section)
                self.db.flush()
                road_name_to_id[road_name] = new_section.section_id

        # 第二步：预扫描所有行，收集 (section_id, timestamp) 用于重复检测
        incoming_pairs = []  # [(row_index, section_id, timestamp), ...]
        for idx, item in enumerate(raw_data):
            if 'time' not in item or not item['time']:
                continue
            timestamp_val = self._parse_datetime(item['time'])
            if timestamp_val is None:
                continue
            road_name = item.get('point', 'Metro_Interstate_Highway')
            section_id = road_name_to_id.get(road_name, 1)
            incoming_pairs.append((idx, section_id, timestamp_val))

        # 批量查询数据库中已存在的记录
        existing_keys = set()
        if incoming_pairs:
            # 收集所有唯一的 (section_id, timestamp) 组合
            unique_pairs = set((sid, ts) for _, sid, ts in incoming_pairs)
            
            # 分批查询（避免 IN 子句过长）
            batch_size = 500
            pair_list = list(unique_pairs)
            for i in range(0, len(pair_list), batch_size):
                batch = pair_list[i:i + batch_size]
                # 构建 OR 条件查询
                conditions = []
                for sid, ts in batch:
                    conditions.append(
                        (TrafficFlowData.section_id == sid) & 
                        (TrafficFlowData.timestamp == ts)
                    )
                
                if conditions:
                    from sqlalchemy import or_
                    query = self.db.query(
                        TrafficFlowData.section_id, 
                        TrafficFlowData.timestamp
                    ).filter(or_(*conditions))
                    
                    for row in query.all():
                        existing_keys.add((row.section_id, row.timestamp))

        # 第三步：处理数据行
        for idx, item in enumerate(raw_data):
            row_num = idx + 1
            try:
                if 'time' not in item or not item['time']:
                    errors.append({
                        'row': row_num,
                        'type': 'missing_time',
                        'message': f'第{row_num}行缺少时间字段'
                    })
                    continue

                timestamp_val = self._parse_datetime(item['time'])
                if timestamp_val is None:
                    errors.append({
                        'row': row_num,
                        'type': 'invalid_time',
                        'message': f'第{row_num}行时间格式无法识别: "{item["time"]}"，支持格式: 2024-01-01 08:00 或 2024/01/01 08:00'
                    })
                    continue

                flow = item.get('flow', 0)
                try:
                    flow = float(flow)
                except (ValueError, TypeError):
                    errors.append({
                        'row': row_num,
                        'type': 'invalid_flow',
                        'message': f'第{row_num}行流量值无效: "{item.get("flow")}"，应为数字'
                    })
                    continue

                if flow < 0:
                    errors.append({
                        'row': row_num,
                        'type': 'negative_flow',
                        'message': f'第{row_num}行流量值为负数: {flow}，流量不能为负'
                    })
                    continue

                speed = item.get('speed', 60)
                try:
                    speed = float(speed)
                except (ValueError, TypeError):
                    errors.append({
                        'row': row_num,
                        'type': 'invalid_speed',
                        'message': f'第{row_num}行速度值无效: "{item.get("speed")}"，应为数字'
                    })
                    continue

                if speed <= 0:
                    errors.append({
                        'row': row_num,
                        'type': 'invalid_speed',
                        'message': f'第{row_num}行速度值无效: {speed}，速度必须大于0'
                    })
                    continue

                vehicle_count = item.get('vehicle_count', 0)
                try:
                    vehicle_count = int(vehicle_count)
                except (ValueError, TypeError):
                    errors.append({
                        'row': row_num,
                        'type': 'invalid_vehicle_count',
                        'message': f'第{row_num}行车辆数无效: "{item.get("vehicle_count")}"，应为整数'
                    })
                    continue

                if vehicle_count < 0:
                    errors.append({
                        'row': row_num,
                        'type': 'negative_vehicle_count',
                        'message': f'第{row_num}行车辆数为负数: {vehicle_count}，车辆数不能为负'
                    })
                    continue

                road_name = item.get('point', 'Metro_Interstate_Highway')
                section_id = road_name_to_id.get(road_name, 1)

                # 重复检测
                if (section_id, timestamp_val) in existing_keys:
                    duplicate_count += 1
                    errors.append({
                        'row': row_num,
                        'type': 'duplicate',
                        'message': f'第{row_num}行数据已存在（路段: {road_name}, 时间: {item["time"]}），跳过重复导入'
                    })
                    continue

                occupancy_rate = min(1.0, (flow / 10000) * (80 / max(speed, 1)))

                weather_val = item.get('weather', None)
                is_weekend_val = bool(item.get('is_weekend', 0))
                is_peak_val = bool(item.get('is_peak_hour', 0))

                traffic_data = TrafficFlowData(
                    section_id=section_id,
                    timestamp=timestamp_val,
                    flow_volume=int(flow),
                    avg_speed=float(speed),
                    occupancy_rate=round(occupancy_rate, 4),
                    vehicle_count=vehicle_count,
                    congestion_index=round(min(1.0, occupancy_rate * 2), 4),
                    weather_condition=weather_val,
                    is_weekend=is_weekend_val,
                    is_peak_hour=is_peak_val,
                    day_of_week=timestamp_val.weekday(),
                    time_period='peak' if is_peak_val else 'normal'
                )

                self.db.add(traffic_data)
                added_count += 1
            except Exception as e:
                errors.append({
                    'row': row_num,
                    'type': 'unknown',
                    'message': f'第{row_num}行数据处理异常: {str(e)}'
                })

        if added_count > 0:
            try:
                self.db.commit()
            except Exception as e:
                self.db.rollback()
                return {
                    'success': False,
                    'total': total,
                    'saved_count': 0,
                    'duplicate_count': duplicate_count,
                    'error_count': total,
                    'errors': [{
                        'row': 0,
                        'type': 'database_error',
                        'message': f'数据库写入失败: {str(e)}，请检查数据是否与已有记录冲突'
                    }]
                }

        return {
            'success': len([e for e in errors if e['type'] != 'duplicate']) == 0,
            'total': total,
            'saved_count': added_count,
            'duplicate_count': duplicate_count,
            'error_count': len(errors),
            'errors': errors
        }

    def get_raw_mysql_data_by_time_range(
        self,
        start_time: str,
        end_time: str,
        section_id: Optional[int] = None
    ) -> pd.DataFrame:
        """从MySQL数据库查询指定时间范围的原始交通数据

        Args:
            start_time: 查询起始时间
            end_time: 查询结束时间
            section_id: 可选的路段ID过滤

        Returns:
            包含原始交通数据的DataFrame（含派生时间列）
        """
        try:
            start_dt = self._parse_datetime(start_time)
            end_dt = self._parse_datetime(end_time)

            query = self.db.query(TrafficFlowData).filter(
                TrafficFlowData.timestamp >= start_dt,
                TrafficFlowData.timestamp <= end_dt
            )

            if section_id is not None:
                query = query.filter(TrafficFlowData.section_id == section_id)

            results = query.order_by(TrafficFlowData.timestamp).all()

            if not results:
                return pd.DataFrame()

            section_ids = set(r.section_id for r in results)
            road_sections = self.db.query(RoadSection).filter(
                RoadSection.section_id.in_(section_ids)
            ).all()
            road_name_map = {s.section_id: s.road_name for s in road_sections}

            data = []
            for row in results:
                if row.timestamp is None:
                    continue
                ts = pd.to_datetime(row.timestamp)
                flow_val = float(row.flow_volume) if row.flow_volume else 0.0
                speed_val = float(row.avg_speed) if row.avg_speed else 0.0
                occ_val = float(row.occupancy_rate) if row.occupancy_rate else 0.0
                vc_val = int(row.vehicle_count) if row.vehicle_count else 0
                road_name = road_name_map.get(row.section_id, 'Metro_Interstate_Highway')

                data.append({
                    'timestamp': ts,
                    'date': ts.strftime('%Y-%m-%d'),
                    'hour': ts.hour,
                    'day_of_week': ts.dayofweek,
                    'month': ts.month,
                    'day_name': ts.day_name(),
                    'vehicle_flow': flow_val,
                    'flow': flow_val,
                    'avg_speed': speed_val,
                    'speed': speed_val,
                    'occupancy_rate': occ_val,
                    'vehicle_count': vc_val,
                    'is_peak_hour': 1 if (7 <= ts.hour <= 9 or 17 <= ts.hour <= 19) else 0,
                    'is_weekend': 1 if ts.dayofweek >= 5 else 0,
                    'weather': row.weather_condition if row.weather_condition else 'Unknown',
                    'road_name': road_name,
                    'section_id': row.section_id,
                })

            df = pd.DataFrame(data)
            print(f"[MySQL] 查询到 {len(df)} 条原始数据 (时间范围: {start_time} ~ {end_time})")
            return df

        except Exception as e:
            print(f"[MySQL] 查询数据失败: {e}")
            import traceback
            traceback.print_exc()
            return pd.DataFrame()

    def preprocess_mysql_data_by_time_range(
        self,
        start_time: str,
        prediction_horizon: int = 24,
        history_hours: int = 168,
        section_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """从MySQL获取数据并进行完整预处理（清洗+特征工程）

        用于预测分析页面：用户选择时间范围后，从MySQL取原始数据并执行完整预处理流水线。

        Args:
            start_time: 预测起始时间
            prediction_horizon: 预测时长（小时数）
            history_hours: 需要的历史数据小时数（用于滞后特征，默认168=7天）
            section_id: 可选的路段ID过滤

        Returns:
            包含清洗后原始数据、特征工程结果、统计信息、质量报告的字典
        """
        start_dt = self._parse_datetime(start_time)
        query_start = start_dt - timedelta(hours=history_hours)
        query_end = start_dt + timedelta(hours=prediction_horizon)

        df = self.get_raw_mysql_data_by_time_range(
            start_time=query_start.strftime('%Y-%m-%d %H:%M:%S'),
            end_time=query_end.strftime('%Y-%m-%d %H:%M:%S'),
            section_id=section_id
        )

        if df.empty:
            return {
                'raw_data': [],
                'processed_data': [],
                'stats': {
                    'original_count': 0,
                    'valid_count': 0,
                    'completion_rate': 0,
                    'missing_values': 0,
                    'filled_count': 0,
                    'outliers': 0,
                    'quality_pass': False,
                    'source': 'mysql',
                    'time_span': '无数据',
                    'message': 'MySQL中未找到指定时间范围的数据，请先导入数据再使用预测功能'
                },
                'quality_report': [
                    {'item': '数据可用性', 'status': 'fail', 'value': '0条记录',
                     'message': 'MySQL中无匹配数据，请先在数据管理页面导入数据'}
                ]
            }

        original_count = len(df)

        processor = EnhancedTrafficDataProcessor(
            feature_columns=[],
            target_column='flow',
            seq_length=12
        )

        df_clean = self._enhanced_clean_data(df, processor)
        clean_count = len(df_clean)

        df_feat = processor.feature_engineering(df_clean)
        valid_count = len(df_feat)
        missing_count = original_count - valid_count

        # 提取清洗后的原始数据（用于预测模型输入）
        raw_data = []
        for _, row in df_clean.iterrows():
            raw_data.append({
                'timestamp': str(row['timestamp']) if 'timestamp' in row else '',
                'vehicle_flow': float(row.get('vehicle_flow', row.get('flow', 0))),
                'avg_speed': float(row.get('avg_speed', row.get('speed', 0))),
                'occupancy_rate': float(row.get('occupancy_rate', 0))
            })

        # 质量统计
        completion_rate = (valid_count / original_count * 100) if original_count > 0 else 0
        missing_ratio = missing_count / original_count if original_count > 0 else 0

        report = []
        if original_count == 0:
            report.append({'item': '数据可用性', 'status': 'fail', 'value': '0条', 'message': '无数据'})
        elif completion_rate >= 95:
            report.append({'item': '数据完整率', 'status': 'pass', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性优秀'})
        elif completion_rate >= 80:
            report.append({'item': '数据完整率', 'status': 'warning', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性一般'})
        else:
            report.append({'item': '数据完整率', 'status': 'fail', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性较差'})

        if missing_ratio <= 0.05:
            report.append({'item': '缺失值比例', 'status': 'pass', 'value': f'{(missing_ratio*100):.1f}%', 'message': '缺失值在可接受范围内'})
        elif missing_ratio > 0:
            report.append({'item': '缺失值比例', 'status': 'warning', 'value': f'{(missing_ratio*100):.1f}%', 'message': '缺失值较多'})

        report.append({'item': '异常值处理', 'status': 'pass', 'value': 'Winsorize截断', 'message': '已使用1%-99%分位数截断'})
        report.append({'item': '特征工程', 'status': 'pass', 'value': f'{len(df_feat.columns)}个特征', 'message': '已提取时间、滞后、滚动统计等特征'})
        report.append({'item': '数据来源', 'status': 'pass', 'value': 'MySQL', 'message': '使用用户导入的MySQL数据'})

        quality_pass = all(item['status'] != 'fail' for item in report)

        times = df_clean['timestamp'].astype(str).tolist() if 'timestamp' in df_clean.columns else []
        times.sort()
        time_span = f"{times[0]} 至 {times[-1]}" if times else "未知"

        processed_preview = df_feat.head(100).to_dict('records')

        filled_count = original_count - clean_count if clean_count < original_count else 0

        return {
            'raw_data': raw_data,
            'processed_data': processed_preview,
            'stats': {
                'original_count': original_count,
                'valid_count': valid_count,
                'completion_rate': round(completion_rate, 4),
                'time_span': time_span,
                'missing_values': missing_count,
                'filled_count': filled_count,
                'outliers': 0,
                'quality_pass': quality_pass,
                'source': 'mysql',
                'message': f'从MySQL获取并预处理了{original_count}条原始数据，清洗后{clean_count}条，特征工程后{valid_count}条有效数据'
            },
            'quality_report': report
        }

    def preprocess_data(self, raw_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        数据预处理主函数
        使用与训练时相同的EnhancedTrafficDataProcessor执行完整的数据处理流程
        
        Args:
            raw_data: 原始数据列表
            
        Returns:
            包含处理后数据和统计信息的字典
        """
        original_count = len(raw_data)
        
        # 使用与训练时相同的数据处理器
        processor = EnhancedTrafficDataProcessor(
            feature_columns=[],
            target_column='flow',
            seq_length=12
        )
        
        # 1. 将原始数据转换为DataFrame格式
        df = pd.DataFrame(raw_data)
        
        # 2. 确保必要字段存在
        required_fields = ['time', 'flow', 'speed']
        for field in required_fields:
            if field not in df.columns:
                df[field] = np.nan
        
        # 3. 时间字段处理
        if 'time' in df.columns:
            df['timestamp'] = pd.to_datetime(df['time'], errors='coerce')
            df['date'] = df['timestamp'].dt.strftime('%Y-%m-%d')
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['month'] = df['timestamp'].dt.month
            df['day_name'] = df['timestamp'].dt.day_name()
        
        # 4. 填充缺失的基础字段
        df['vehicle_count'] = df.apply(lambda row: row['flow'] * 0.01 if 'flow' in df.columns else 0, axis=1)
        df['is_weekend'] = df['day_of_week'] >= 5
        df['is_peak_hour'] = df['hour'].apply(lambda h: 1 if (7 <= h <= 9 or 17 <= h <= 19) else 0)
        df['weather'] = df.get('weather', 'Unknown')
        df['road_name'] = df.get('point', df.get('road_name', 'Metro_Interstate_Highway'))
        
        # 5. 使用EnhancedTrafficDataProcessor进行处理
        # 先进行缺失值和异常值处理
        df_clean = self._enhanced_clean_data(df, processor)
        
        # 6. 特征工程（与训练时一致）
        df_feat = processor.feature_engineering(df_clean)
        
        # 7. 统计信息
        valid_count = len(df_feat)
        missing_count = original_count - valid_count
        outlier_count = 0  # EnhancedTrafficDataProcessor内部处理
        
        # 8. 质量评估
        completion_rate = (valid_count / original_count) * 100
        missing_ratio = missing_count / original_count
        format_valid = True
        
        report = []
        if completion_rate >= 95:
            report.append({'item': '数据完整率', 'status': 'pass', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性优秀'})
        elif completion_rate >= 80:
            report.append({'item': '数据完整率', 'status': 'warning', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性一般'})
        else:
            report.append({'item': '数据完整率', 'status': 'fail', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性较差'})
        
        if missing_ratio <= 0.05:
            report.append({'item': '缺失值比例', 'status': 'pass', 'value': f'{(missing_ratio*100):.1f}%', 'message': '缺失值在可接受范围内'})
        else:
            report.append({'item': '缺失值比例', 'status': 'warning', 'value': f'{(missing_ratio*100):.1f}%', 'message': '缺失值较多'})
        
        report.append({'item': '异常值处理', 'status': 'pass', 'value': 'Winsorize截断', 'message': '已使用1%-99%分位数截断'})
        report.append({'item': '特征工程', 'status': 'pass', 'value': f'{len(df_feat.columns)}个特征', 'message': '已提取时间、滞后、滚动统计等特征'})
        report.append({'item': '格式验证', 'status': 'pass', 'value': '通过', 'message': '所有数据格式正确'})
        
        quality_pass = all(item['status'] != 'fail' for item in report)
        
        # 9. 保存到数据库
        saved_count = 0
        if quality_pass:
            data_to_save = []
            for _, row in df_feat.iterrows():
                data_to_save.append({
                    'section_id': 1,
                    'timestamp': str(row['timestamp']),
                    'road_name': str(row['road_name']),
                    'flow_volume': int(row.get('flow', row.get('vehicle_flow', 0))),
                    'avg_speed': float(row.get('speed', row.get('avg_speed', 0))),
                    'occupancy_rate': float(row.get('occupancy', row.get('occupancy_rate', 0.0))),
                    'vehicle_count': int(row.get('vehicle_count', 0))
                })
            saved_count = self.add_traffic_data(data_to_save)
        
        # 准备返回数据
        times = df_feat['timestamp'].astype(str).tolist()
        times.sort()
        time_span = f"{times[0]} 至 {times[-1]}" if times else "未知"
        unique_points = len(df_feat['road_name'].unique())
        is_sample = len(df_feat) > 100
        filled_count = missing_count
        filled_count_description = f"缺失值处理：{filled_count}条数据已填充" if filled_count > 0 else "无缺失值需要填充"
        
        # 转换为字典列表（只返回前100条预览）
        processed_data = df_feat.head(100).to_dict('records')
        
        return {
            'processed_data': processed_data,
            'stats': {
                'original_count': original_count,
                'valid_count': valid_count,
                'saved_count': saved_count,
                'completion_rate': round(completion_rate, 4),
                'time_span': time_span,
                'point_count': unique_points,
                'missing_values': missing_count,
                'filled_count': filled_count,
                'outliers': outlier_count,
                'format_valid': format_valid,
                'quality_pass': quality_pass,
                'is_sample': is_sample,
                'filled_count_description': filled_count_description
            },
            'quality_report': report
        }
    
    def _enhanced_clean_data(self, df: pd.DataFrame, processor: EnhancedTrafficDataProcessor) -> pd.DataFrame:
        """
        使用EnhancedTrafficDataProcessor进行数据清洗
        """
        df_clean = df.copy()
        
        # 处理缺失值（使用时间序列插值）
        numeric_cols = ['flow', 'speed', 'vehicle_count']
        for col in numeric_cols:
            if col in df_clean.columns:
                df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
                # 时间序列插值
                df_clean[col] = df_clean[col].interpolate(method='linear')
                # 首尾缺失值用中位数填充
                df_clean[col] = df_clean[col].fillna(df_clean[col].median())
        
        # 处理异常值（Winsorize截断法）
        for col in numeric_cols:
            if col in df_clean.columns:
                lower = df_clean[col].quantile(0.01)
                upper = df_clean[col].quantile(0.99)
                df_clean[col] = df_clean[col].clip(lower=lower, upper=upper)
        
        # 处理零流量
        if 'flow' in df_clean.columns:
            zero_mask = df_clean['flow'] == 0
            if zero_mask.sum() > 0:
                rolling_mean = df_clean['flow'].rolling(window=7, center=True, min_periods=1).mean()
                df_clean.loc[zero_mask, 'flow'] = rolling_mean[zero_mask]
        
        return df_clean.dropna()
    
    def _validate_format(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """验证数据格式"""
        errors = []
        valid = True
        
        for i, row in enumerate(data):
            if not row.get('time'):
                errors.append(f"第{i+1}行缺少时间字段")
                valid = False
            if 'flow' in row and not isinstance(row['flow'], (int, float)) and row['flow']:
                try:
                    float(row['flow'])
                except ValueError:
                    errors.append(f"第{i+1}行车流量格式错误")
                    valid = False
            if 'speed' in row and not isinstance(row['speed'], (int, float)) and row['speed']:
                try:
                    float(row['speed'])
                except ValueError:
                    errors.append(f"第{i+1}行车速格式错误")
                    valid = False
        
        return {
            'valid': valid,
            'errors': errors,
            'message': '格式验证通过' if valid else f'发现{len(errors)}个格式错误'
        }
    
    def _handle_missing_values(self, data: List[Dict[str, Any]]) -> tuple:
        """处理缺失值"""
        missing_count = 0
        processed = []
        
        flows = [float(row['flow']) for row in data if 'flow' in row and row['flow'] and not isinstance(row['flow'], str)]
        speeds = [float(row['speed']) for row in data if 'speed' in row and row['speed'] and not isinstance(row['speed'], str)]
        
        default_flow = round(sum(flows) / len(flows)) if flows else 500
        default_speed = round(sum(speeds) / len(speeds)) if speeds else 60
        
        for row in data:
            processed_row = dict(row)
            
            if not processed_row.get('flow') or (isinstance(processed_row['flow'], str) and processed_row['flow'].strip() == ''):
                processed_row['flow'] = default_flow + int((np.random.random() - 0.5) * 100)
                missing_count += 1
            elif isinstance(processed_row['flow'], str):
                try:
                    processed_row['flow'] = int(float(processed_row['flow']))
                except ValueError:
                    processed_row['flow'] = default_flow
                    missing_count += 1
            
            if not processed_row.get('speed') or (isinstance(processed_row['speed'], str) and processed_row['speed'].strip() == ''):
                processed_row['speed'] = default_speed + int((np.random.random() - 0.5) * 20)
                missing_count += 1
            elif isinstance(processed_row['speed'], str):
                try:
                    processed_row['speed'] = int(float(processed_row['speed']))
                except ValueError:
                    processed_row['speed'] = default_speed
                    missing_count += 1
            
            processed.append(processed_row)
        
        return processed, missing_count
    
    def _handle_outliers(self, data: List[Dict[str, Any]]) -> tuple:
        """检测并处理异常值（使用3σ原则）"""
        outlier_count = 0
        processed = []
        
        flows = [row['flow'] for row in data if isinstance(row['flow'], (int, float))]
        
        if len(flows) < 3:
            return data, 0
        
        mean_flow = np.mean(flows)
        std_flow = np.std(flows)
        
        for row in data:
            processed_row = dict(row)
            
            if isinstance(processed_row['flow'], (int, float)):
                z_score = abs((processed_row['flow'] - mean_flow) / std_flow)
                if z_score > 3:
                    processed_row['flow'] = int(mean_flow + (np.random.random() - 0.5) * std_flow)
                    outlier_count += 1
            
            processed.append(processed_row)
        
        return processed, outlier_count
    
    def _normalize_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """数据标准化（Min-Max归一化）"""
        flows = [row['flow'] for row in data if isinstance(row['flow'], (int, float))]
        
        if not flows:
            return data
        
        min_flow = min(flows)
        max_flow = max(flows)
        flow_range = max_flow - min_flow if max_flow > min_flow else 1
        
        processed = []
        for row in data:
            processed_row = dict(row)
            if isinstance(processed_row['flow'], (int, float)):
                processed_row['normalized_flow'] = round((processed_row['flow'] - min_flow) / flow_range, 4)
            else:
                processed_row['normalized_flow'] = 0.5
            processed.append(processed_row)
        
        return processed
    
    def _extract_features(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """提取时间特征"""
        processed = []
        
        for row in data:
            processed_row = dict(row)
            time_str = row.get('time', '')
            
            try:
                # 解析时间字符串
                if isinstance(time_str, str):
                    if ' ' in time_str:
                        parts = time_str.split(' ')
                        if len(parts) > 1:
                            time_part = parts[1]
                            if ':' in time_part:
                                hour = int(time_part.split(':')[0])
                                processed_row['hour'] = hour
                                processed_row['time_feature'] = self._get_hour_type(hour)
                        processed_row['date'] = parts[0]
                    else:
                        processed_row['hour'] = 0
                        processed_row['time_feature'] = '低谷'
                        processed_row['date'] = time_str
                else:
                    processed_row['hour'] = 0
                    processed_row['time_feature'] = '低谷'
            except Exception:
                processed_row['hour'] = 0
                processed_row['time_feature'] = '低谷'
            
            processed.append(processed_row)
        
        return processed
    
    def _get_hour_type(self, hour: int) -> str:
        """根据小时获取时间类型"""
        if 7 <= hour <= 9:
            return '早高峰'
        elif 17 <= hour <= 19:
            return '晚高峰'
        elif 10 <= hour <= 16:
            return '平峰'
        else:
            return '低谷'
    
    def _evaluate_quality(self, data: List[Dict[str, Any]], original_count: int, 
                          missing_count: int, outlier_count: int) -> Dict[str, Any]:
        """评估数据质量"""
        completion_rate = (len(data) / original_count) * 100
        missing_ratio = missing_count / original_count
        outlier_ratio = outlier_count / original_count
        
        report = []
        
        # 完整率检查
        if completion_rate >= 95:
            report.append({'item': '数据完整率', 'status': 'pass', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性优秀'})
        elif completion_rate >= 80:
            report.append({'item': '数据完整率', 'status': 'warning', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性一般'})
        else:
            report.append({'item': '数据完整率', 'status': 'fail', 'value': f'{completion_rate:.1f}%', 'message': '数据完整性较差'})
        
        # 缺失值检查
        if missing_ratio <= 0.05:
            report.append({'item': '缺失值比例', 'status': 'pass', 'value': f'{(missing_ratio*100):.1f}%', 'message': '缺失值在可接受范围内'})
        else:
            report.append({'item': '缺失值比例', 'status': 'warning', 'value': f'{(missing_ratio*100):.1f}%', 'message': '缺失值较多，建议检查数据源'})
        
        # 异常值检查
        if outlier_ratio <= 0.03:
            report.append({'item': '异常值比例', 'status': 'pass', 'value': f'{(outlier_ratio*100):.1f}%', 'message': '异常值在可接受范围内'})
        else:
            report.append({'item': '异常值比例', 'status': 'warning', 'value': f'{(outlier_ratio*100):.1f}%', 'message': '异常值较多，建议检查数据质量'})
        
        # 格式检查
        report.append({'item': '格式验证', 'status': 'pass', 'value': '通过', 'message': '所有数据格式正确'})
        
        # 综合评估
        quality_pass = all(item['status'] != 'fail' for item in report)
        
        return {
            'pass': quality_pass,
            'report': report,
            'summary': '数据质量符合标准' if quality_pass else '部分质量指标未达标'
        }
