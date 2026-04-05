#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
智能文件整理助手
根据CSES课程表定时整理老师课件等文件
"""

import sys
import os
import json
import logging
import threading
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gui import FileOrganizerGUI
from config_manager import ConfigManager
from history_manager import HistoryManager
from snapshot_manager import SnapshotManager
from cses_parser import CSESParser
from monitor import FileMonitor

def setup_environment():
    """设置运行环境"""
    # 确保必要的目录存在
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 创建缓存目录
    cache_dir = os.path.join(base_dir, 'cache')
    os.makedirs(cache_dir, exist_ok=True)
    
    # 创建日志目录
    log_dir = os.path.join(base_dir, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    
    return base_dir

def main():
    """主函数"""
    try:
        # 设置环境
        base_dir = setup_environment()
        
        # 初始化各个管理器
        config_manager = ConfigManager(os.path.join(base_dir, 'config.json'))
        history_manager = HistoryManager(os.path.join(base_dir, 'history.json'))
        snapshot_manager = SnapshotManager(os.path.join(base_dir, 'snapshot.json'))
        
        # 解析CSES课程表
        cses_parser = CSESParser(config_manager.get_cses_path())
        
        # 创建并运行GUI
        app = FileOrganizerGUI(
            config_manager=config_manager,
            history_manager=history_manager,
            snapshot_manager=snapshot_manager,
            cses_parser=cses_parser
        )
        app.run()
        
    except Exception as e:
        logging.error(f"程序启动失败: {e}")
        import traceback
        traceback.print_exc()
        input("按回车键退出...")

if __name__ == "__main__":
    main()