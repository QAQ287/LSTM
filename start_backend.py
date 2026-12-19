
"""
启动后端API服务器
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入并运行 API 服务器
from controllers.api_server import app

if __name__ == "__main__":
    import uvicorn
    print("Starting backend server...")
    uvicorn.run(app, host="0.0.0.0", port=8091)
