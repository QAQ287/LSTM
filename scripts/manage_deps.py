#!/usr/bin/env python
"""
依赖管理工具
功能：
1. 安装新依赖并自动更新 requirements.txt
2. 卸载依赖并自动更新 requirements.txt
3. 检查依赖是否最新
4. 导出当前依赖到 requirements.txt
"""

import os
import sys
import subprocess
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
REQUIREMENTS_FILE = PROJECT_ROOT / "requirements.txt"
VENV_PYTHON = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"


def run_command(cmd, cwd=None):
    """运行命令并返回结果"""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd or PROJECT_ROOT,
            capture_output=True,
            text=True,
            shell=True
        )
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)


def get_installed_packages():
    """获取当前安装的所有包"""
    success, stdout, stderr = run_command(f'"{VENV_PYTHON}" -m pip list --format=freeze')
    if not success:
        print(f"错误: {stderr}")
        return {}
    
    packages = {}
    for line in stdout.strip().split('\n'):
        if '==' in line:
            name, version = line.split('==', 1)
            packages[name.lower()] = version
    return packages


def read_requirements():
    """读取 requirements.txt 文件"""
    if not REQUIREMENTS_FILE.exists():
        return []
    
    with open(REQUIREMENTS_FILE, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # 保留注释和分类，提取实际的包名
    requirements = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith('#'):
            if '>=' in line:
                name = line.split('>=')[0].strip()
                requirements.append(name.lower())
            elif '==' in line:
                name = line.split('==')[0].strip()
                requirements.append(name.lower())
            else:
                requirements.append(line.lower())
    
    return requirements


def update_requirements():
    """更新 requirements.txt 文件（保持原有分类结构）"""
    print("正在更新 requirements.txt...")
    
    # 获取当前安装的包及其版本
    installed = get_installed_packages()
    
    # 读取原文件内容
    if REQUIREMENTS_FILE.exists():
        with open(REQUIREMENTS_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 替换包版本
        new_content = []
        for line in content.split('\n'):
            line_stripped = line.strip()
            
            # 如果是注释或空行，直接保留
            if not line_stripped or line_stripped.startswith('#'):
                new_content.append(line)
                continue
            
            # 尝试找到包名
            package_name = None
            if '>=' in line_stripped:
                package_name = line_stripped.split('>=')[0].strip().lower()
            elif '==' in line_stripped:
                package_name = line_stripped.split('==')[0].strip().lower()
            
            # 如果找到包名且已安装，则更新版本
            if package_name and package_name in installed:
                version = installed[package_name]
                # 保持原有的 >= 格式
                if '>=' in line:
                    new_content.append(f"{package_name}>={version}")
                else:
                    new_content.append(f"{package_name}=={version}")
            else:
                new_content.append(line)
        
        # 写回文件
        with open(REQUIREMENTS_FILE, 'w', encoding='utf-8') as f:
            f.write('\n'.join(new_content))
        
        print(f"[OK] requirements.txt 已更新！")
    else:
        print(f"错误: {REQUIREMENTS_FILE} 不存在！")


def install_package(package_name, version=None):
    """安装包并更新 requirements.txt"""
    print(f"正在安装: {package_name}" + (f" ({version})" if version else ""))
    
    install_cmd = f'"{VENV_PYTHON}" -m pip install {package_name}'
    if version:
        install_cmd += f'=={version}'
    
    success, stdout, stderr = run_command(install_cmd)
    
    if success:
        print(stdout)
        print(f"[OK] {package_name} 安装成功！")
        update_requirements()
        return True
    else:
        print(f"[ERROR] 安装失败: {stderr}")
        return False


def uninstall_package(package_name):
    """卸载包并更新 requirements.txt"""
    print(f"正在卸载: {package_name}")
    
    success, stdout, stderr = run_command(f'"{VENV_PYTHON}" -m pip uninstall -y {package_name}')
    
    if success:
        print(stdout)
        print(f"[OK] {package_name} 卸载成功！")
        update_requirements()
        return True
    else:
        print(f"[ERROR] 卸载失败: {stderr}")
        return False


def show_help():
    """显示帮助信息"""
    print("""
依赖管理工具

用法:
  python scripts/manage_deps.py install <package> [version]  # 安装包并更新 requirements.txt
  python scripts/manage_deps.py uninstall <package>         # 卸载包并更新 requirements.txt
  python scripts/manage_deps.py update                      # 仅更新 requirements.txt
  python scripts/manage_deps.py list                        # 列出已安装的包
  python scripts/manage_deps.py help                        # 显示帮助

示例:
  python scripts/manage_deps.py install requests
  python scripts/manage_deps.py install requests 2.31.0
  python scripts/manage_deps.py uninstall requests
  python scripts/manage_deps.py update
    """)


def main():
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == 'install' and len(sys.argv) >= 3:
        package = sys.argv[2]
        version = sys.argv[3] if len(sys.argv) > 3 else None
        install_package(package, version)
    
    elif command == 'uninstall' and len(sys.argv) >= 3:
        package = sys.argv[2]
        uninstall_package(package)
    
    elif command == 'update':
        update_requirements()
    
    elif command == 'list':
        installed = get_installed_packages()
        print("已安装的包:")
        for name, version in sorted(installed.items()):
            print(f"  {name}=={version}")
    
    else:
        show_help()


if __name__ == "__main__":
    main()
