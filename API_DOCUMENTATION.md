城市短期交通流量预测系统 - API文档


---

一、数据处理模块

1.1 获取交通数据列表接口

该接口支持分页查询、时间范围过滤交通数据记录，优先从内存读取。

方法以及路径: GET /api/traffic-data

请求参数:

查询参数:

limit: 每页数量（可选，默认为100）

offset: 偏移量（可选，默认为0）

start_time: 开始时间（可选）

end_time: 结束时间（可选）

road_name: 路段名称（可选）

vehicle_type: 车辆类型（可选）

响应格式:
json
{
    "data": [
        {
            "id": 1,
            "timestamp": "2022-06-01 00:00:00",
            "vehicle_flow": 1256,
            "avg_speed": 45.2,
            "occupancy_rate": 0.65,
            "vehicle_count": 1256,
            "is_peak_hour": 0,
            "is_weekend": 0,
            "weather": "sunny",
            "day_name": "星期三"
        }
    ],
    "total": 12431,
    "limit": 100,
    "offset": 0
}


---

1.2 上传CSV数据文件接口

该接口用于上传CSV格式的交通数据文件。

方法以及路径: POST /api/data/upload

请求参数:

form_data:

file: CSV文件（必填）

文件格式要求:
编码：UTF-8
必需字段：time(时间), flow(车流量), speed(车速)
可选字段：point(监测点), vehicle_type(车辆类型)

响应格式:
json
{
    "file_id": "550e8400-e29b-41d4-a716-446655440000",
    "file_name": "traffic_data.csv",
    "file_size": 102400,
    "upload_time": "2024-01-15T10:30:00",
    "status": "success",
    "row_count": 12431
}


---

1.3 数据预处理接口

该接口执行完整的数据处理流程，包括格式验证、缺失值处理、异常值检测、数据标准化和特征提取。

方法以及路径: POST /api/data/preprocess

请求参数:

json_body:

raw_data: 原始数据列表（必填）

响应格式:
json
{
    "processed_data": [...],
    "stats": {
        "original_count": 12500,
        "valid_count": 12431,
        "completion_rate": 99.45,
        "time_span": "518 days",
        "point_count": 3,
        "missing_values": 69,
        "filled_count": 69,
        "outliers": 12,
        "format_valid": true,
        "quality_pass": true,
        "is_sample": false,
        "filled_count_description": "所有缺失值已通过线性插值填充"
    },
    "quality_report": [
        {"item": "数据完整率", "status": "pass", "value": "99.45%", "message": "符合质量标准"},
        {"item": "缺失值比例", "status": "pass", "value": "0.55%", "message": "符合质量标准"},
        {"item": "异常值比例", "status": "pass", "value": "0.10%", "message": "符合质量标准"}
    ]
}


---

1.4 获取数据统计信息接口

该接口用于获取数据集的统计信息。

方法以及路径: GET /api/dashboard/stats

请求参数:

查询参数:

hours: 统计时间段（小时），可选，默认为24

响应格式:
json
{
    "total_sections": 3,
    "total_flow": 15584356,
    "current_flow": 1256,
    "avg_speed": 45.2,
    "congestion_index": 3.2,
    "peak_hours_count": 4,
    "period": "24小时"
}


---

二、模型管理模块

2.1 获取模型信息接口

该接口用于获取系统中可用的预测模型信息（含真实评估指标）。

方法以及路径: GET /api/model/info

请求参数: 无

响应格式:
json
{
    prediction_interval: 1小时,
    "models": [
        {
            "name": "LSTM+Attention",
            "type": "lstm",
            "architecture": "LSTM with Attention Mechanism (10-min prediction)",
            "input_features": ["vehicle_flow", "average_speed", "occupancy_rate", "time_features", "lag_features", "rolling_features"],
            "output_feature": "vehicle_flow",
            "sequence_length": 6,
            "total_parameters": 251076,
            "hidden_size": 128,
            "num_layers": 2,
            "use_attention": true,
            "performance": {
                "rmse": 207.68,
                "mae": 145.92,
                "mape": 6.44,
                "r2": 0.9840
            }
        },
        {
            "name": "GRU+Attention",
            "type": "gru",
            "architecture": "GRU with Attention Mechanism (10-min prediction)",
            "input_features": ["vehicle_flow", "average_speed", "occupancy_rate", "time_features", "lag_features", "rolling_features"],
            "output_feature": "vehicle_flow",
            "sequence_length": 6,
            "total_parameters": 198724,
            "hidden_size": 128,
            "num_layers": 2,
            "use_attention": true,
            "performance": {
                "rmse": 207.75,
                "mae": 133.10,
                "mape": 9.15,
                "r2": 0.9840
            }
        }
    ],
    "ensemble": {
        "enabled": true,
        "weights": [0.3, 0.7],
        "strategy": "weighted_average",
        "performance": {
            "rmse": 195.52,
            "mae": 127.90,
            "mape": 7.89,
            "r2": 0.9858
        }
    }
}


---

三、预测服务模块

3.1 单条预测接口

该接口用于根据历史流量数据预测未来交通流量（1小时间隔）。

方法以及路径: POST /api/predict

请求参数:

json_body:

section_id: 路段ID（必填）

flow_volume: 车流量历史数据（必填）

avg_speed: 平均车速历史数据（必填）

occupancy_rate: 占有率历史数据（必填）

vehicle_count: 车辆数历史数据（可选）

prediction_horizon: 预测步长（1小时/步），可选，默认为3

model_type: 模型类型，枚举值：[lstm, gru, ensemble]，可选，默认为ensemble

start_time: 预测起始时间（可选）

响应格式:
json
{
    "predicted_flow": [1180, 1050, 980],
    "predicted_speed": [48.5, 45.2, 42.8],
    "confidence_intervals": [
        {"lower": 1062, "upper": 1298, "confidence_level": 0.95},
        {"lower": 945, "upper": 1155, "confidence_level": 0.95},
        {"lower": 882, "upper": 1078, "confidence_level": 0.95}
    ],
    "timestamps": [
        "2024-01-15 09:00:00",
        "2024-01-15 10:00:00",
        "2024-01-15 11:00:00"
    ],
    "model_info": {
        "model_type": "ensemble",
        "rmse": 195.52,
        "mae": 127.90
    }
}


---

3.2 批量导入交通数据接口

该接口用于批量导入交通数据，支持重复检测。

方法以及路径: POST /api/traffic-data/batch

请求参数:

json_body:

data: 交通数据列表（必填）

响应格式:
json
{
    "success": true,
    "saved_count": 1000,
    "duplicate_count": 431,
    "total": 1431,
    "error_count": 0,
    "errors": [],
    "message": "部分导入：成功导入 1000 条，431 条重复跳过"
}


---

四、仪表盘模块

4.1 获取流量趋势接口

该接口用于获取流量趋势数据。

方法以及路径: GET /api/dashboard/flow-trend

请求参数:

查询参数:

section_id: 路段ID（可选）

hours: 统计时间段（小时），可选，默认为24

响应格式:
json
{
    "timestamps": ["00:00", "01:00", "02:00", ...],
    "flow_values": [450, 380, 320, ...],
    "speed_values": [55.2, 58.5, 62.1, ...],
    "section_id": null,
    "period": 24
}


---

4.2 获取预测趋势接口

该接口用于获取预测趋势数据。

方法以及路径: GET /api/dashboard/prediction-trend

请求参数:

查询参数:

period: 时间周期，枚举值：[today, week, month]，可选，默认为today

响应格式:
json
{
    "period": "today",
    "hours": ["0:00", "1:00", "2:00", ...],
    "actual_flow": [450, 380, 320, ...],
    "predicted_flow": [464, 392, 329, ...]
}


---

五、健康检查模块

5.1 系统健康检查接口

该接口用于检查系统状态和模型加载情况。

方法以及路径: GET /api/health

请求参数: 无

响应格式:
json
{
    "status": "healthy",
    "lstm_model_loaded": true,
    "gru_model_loaded": true,
    "ensemble_loaded": true,
    "device": "cpu",
    "timestamp": "2024-01-15T10:30:00"
}


---

六、响应状态码说明

| 状态码 | 说明 |
|--------|------|
| 200 | 请求成功 |
| 400 | 请求参数错误 |
| 404 | 资源未找到 |
| 500 | 服务器内部错误 |
| 503 | 服务未就绪 |

---

七、数据格式说明

7.1 时间格式

所有时间字段均采用ISO 8601格式：YYYY-MM-DD HH:MM:SS

7.2 数值类型

流量数据：整数，单位为辆/小时
车速：浮点数，单位为km/h
占有率：浮点数，范围[0,1]

---

文档版本: v2.0  
生成日期: 2024-01-15  
适用系统: 城市短期交通流量预测系统  
预测间隔: 1小时